# Inboundagent backend

Inboundagent is an async FastAPI backend for ingesting inbound email, parsing each message into structured business metadata, generating a suggested reply, and storing the results in Postgres for downstream UI and workflow automation.

## Architecture

```text
                +----------------------+
                | Gmail API / Mock INBOX |
                +-----------+----------+
                            |
                            v
                   +----------------+
                   | IngestionAgent |
                   +----------------+
                            |
                            v
                   +----------------+
                   |  ParserAgent   |
                   | LLM / heuristics |
                   +----------------+
                            |
                            v
                   +----------------+
                   | ResponderAgent |
                   | LLM / templates |
                   +----------------+
                            |
                            v
                   +----------------+
                   | StorageAgent   |
                   | Postgres       |
                   +----------------+
                            |
                            v
                   +----------------+
                   | FastAPI /api   |
                   +----------------+
```

## Features

- Async end-to-end email processing pipeline
- Mock-first local development with no API keys required
- Optional Gmail ingestion via OAuth credentials
- Optional OpenAI parsing and response generation using `gpt-4o-mini`
- Postgres-backed storage with deduplication by `message_id`
- Search, filter, and reply regeneration API endpoints
- Seed script to populate realistic sample inbox data

## Project structure

```text
Inboundagent/
├── backend/
│   ├── agents/
│   ├── api/
│   ├── db/
│   ├── config.py
│   ├── main.py
│   ├── pipeline.py
│   ├── seed.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Optional: an OpenAI API key
- Optional: Gmail OAuth credentials JSON for inbox access

## Quick start with Docker Compose

1. Copy environment defaults:

   ```bash
   cp .env.example .env
   ```

2. Build and start Postgres + backend:

   ```bash
   docker compose up --build -d
   ```

3. Verify the API is healthy:

   ```bash
   curl http://localhost:8000/api/health
   ```

4. Process mock inbox email:

   ```bash
   curl -X POST http://localhost:8000/api/emails/process
   ```

5. Browse processed email:

   ```bash
   curl "http://localhost:8000/api/emails?limit=5"
   ```

6. Seed the database explicitly if desired:

   ```bash
   docker compose run --rm backend python -m backend.seed
   ```

## Local development setup

1. Start Postgres only:

   ```bash
   cp .env.example .env
   docker compose up -d db
   ```

2. Create a virtual environment and install dependencies:

   ```bash
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt
   ```

3. Run the API from the repository root:

   ```bash
   uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. Populate sample data:

   ```bash
   python -m backend.seed
   ```

## API reference

All routes are served under `/api`.

### Health

```bash
curl http://localhost:8000/api/health
```

### Process new emails

```bash
curl -X POST http://localhost:8000/api/emails/process
```

### List emails

```bash
curl "http://localhost:8000/api/emails?priority=high&intent=lead&search=pricing&limit=10&offset=0"
```

Response shape:

```json
{
  "emails": [
    {
      "id": 1,
      "message_id": "<mock-1-abc123@acme.com>",
      "from_email": "john@acme.com",
      "sender_name": "John Smith",
      "company": "Acme",
      "subject": "Partnership Opportunity",
      "body": "Hi, I wanted to discuss...",
      "intent": "inquiry",
      "key_information": "Interested in partnership for Q3 product launch",
      "priority": "high",
      "suggested_reply": "Hi John, thanks for reaching out...",
      "processed_at": "2026-04-21T10:30:00Z",
      "created_at": "2026-04-21T10:30:00Z"
    }
  ],
  "total": 42,
  "limit": 10,
  "offset": 0
}
```

### Get a single email

```bash
curl http://localhost:8000/api/emails/1
```

### Re-generate a suggested reply

```bash
curl -X POST http://localhost:8000/api/emails/1/generate-reply
```

## Configuration

Environment variables are loaded from `.env` via `pydantic-settings`.

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@localhost:5432/inbound_agent` | Async SQLAlchemy DSN |
| `OPENAI_API_KEY` | empty | If empty, parser and responder run in mock mode |
| `GMAIL_CREDENTIALS_JSON` | empty | If empty, ingestion uses the mock inbox |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model used for parsing and replies |
| `API_HOST` | `0.0.0.0` | Uvicorn bind host |
| `API_PORT` | `8000` | Uvicorn bind port |

Mock behavior is automatic:

- Empty `OPENAI_API_KEY` => `ParserAgent` and `ResponderAgent` use deterministic fallback logic
- Empty `GMAIL_CREDENTIALS_JSON` => `IngestionAgent` returns realistic mock emails

## Switching from mock mode to real Gmail/OpenAI

### OpenAI

Set `OPENAI_API_KEY` in `.env`:

```env
OPENAI_API_KEY=sk-...
```

The parser will call OpenAI with a structured JSON schema, and the responder will generate a professional reply body using the detected intent and summary.

### Gmail

Set `GMAIL_CREDENTIALS_JSON` to either:

- a JSON string containing an authorized Gmail OAuth credential payload, or
- an absolute file path to a JSON file with the same content.

Example:

```env
GMAIL_CREDENTIALS_JSON={"token":"...","refresh_token":"...","client_id":"...","client_secret":"...","token_uri":"https://oauth2.googleapis.com/token"}
```

The Gmail integration uses `google-auth` plus `google-api-python-client` and reads from the authenticated user's inbox.

## Four-agent architecture

### 1. IngestionAgent

- Fetches email from Gmail or a mock source
- Normalizes headers, sender identity, body text, and timestamps
- Provides realistic mock data covering lead, inquiry, recruiting, spam, and other categories

### 2. ParserAgent

- Parses each email into structured business metadata
- Uses OpenAI structured JSON output when configured
- Falls back to rule-based intent classification, company inference, and priority assignment on errors or when keys are missing

### 3. ResponderAgent

- Generates a suggested professional reply based on parsed intent
- Uses OpenAI when available
- Falls back to deterministic reply templates in mock mode

### 4. StorageAgent

- Persists processed email records in Postgres
- Upserts by `message_id` to avoid duplicates
- Supports filtering by priority and intent plus keyword search across subject, body, summary, sender, and company

## Data model

The backend creates the `processed_emails` table automatically on startup with indexes on `priority`, `intent`, and descending `processed_at`.

Stored fields include:

- raw sender metadata
- inferred company and intent
- key information summary
- priority level
- suggested reply
- original raw headers JSON

## Notes

- Logging is configured at `INFO` level
- All agents and DB operations are async
- The pipeline processes multiple emails concurrently with `asyncio.gather`
- The reply generator intentionally depends on the parser output, so each email is parsed before reply generation
