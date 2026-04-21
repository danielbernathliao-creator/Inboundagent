import json
import logging
import re
from typing import Literal

from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from backend.agents.ingestion import EmailMessage
from backend.config import Settings, get_settings

logger = logging.getLogger(__name__)
IntentType = Literal["inquiry", "lead", "recruiting", "spam", "other"]
PriorityType = Literal["high", "medium", "low"]


class ParsedEmail(BaseModel):
    sender_name: str = Field(default="")
    company: str | None = None
    intent: IntentType
    key_information: str
    priority: PriorityType


class ParserAgent:
    def __init__(self, settings: Settings | None = None, use_mock: bool | None = None) -> None:
        self.settings = settings or get_settings()
        self.use_mock = self.settings.use_mock_llm if use_mock is None else use_mock
        self.client = AsyncOpenAI(api_key=self.settings.openai_api_key) if self.settings.openai_api_key else None

    async def parse(self, email: EmailMessage) -> ParsedEmail:
        logger.info("Parsing email", extra={"message_id": email.message_id, "use_mock": self.use_mock})
        if self.use_mock:
            return self._mock_parse(email)
        try:
            return await self._llm_parse(email)
        except Exception:
            logger.exception("LLM parsing failed; using mock parser", extra={"message_id": email.message_id})
            return self._mock_parse(email)

    async def _llm_parse(self, email: EmailMessage) -> ParsedEmail:
        if self.client is None:
            return self._mock_parse(email)

        schema = {
            "name": "parsed_email",
            "schema": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "sender_name": {"type": "string"},
                    "company": {"type": ["string", "null"]},
                    "intent": {"type": "string", "enum": ["inquiry", "lead", "recruiting", "spam", "other"]},
                    "key_information": {"type": "string"},
                    "priority": {"type": "string", "enum": ["high", "medium", "low"]},
                },
                "required": ["sender_name", "company", "intent", "key_information", "priority"],
            },
            "strict": True,
        }

        response = await self.client.chat.completions.create(
            model=self.settings.openai_model,
            temperature=0.1,
            response_format={"type": "json_schema", "json_schema": schema},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You extract structured data from inbound business emails. "
                        "Determine the sender name from headers and signature, infer the company from the domain or body, "
                        "classify the intent into inquiry, lead, recruiting, spam, or other, summarize the most important details "
                        "in 1-3 sentences, and assign priority as high, medium, or low based on urgency and business value. "
                        "Use only the provided email. Prefer null for unknown company. Treat obvious newsletters and unsolicited mass outreach as spam."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "message_id": email.message_id,
                            "from_email": email.from_email,
                            "sender_name": email.sender_name,
                            "subject": email.subject,
                            "body": email.body,
                            "headers": email.headers,
                        }
                    ),
                },
            ],
        )
        content = response.choices[0].message.content or "{}"
        parsed = ParsedEmail.model_validate(json.loads(content))
        if not parsed.sender_name:
            parsed.sender_name = email.sender_name
        return parsed

    def _mock_parse(self, email: EmailMessage) -> ParsedEmail:
        body_lower = f"{email.subject}\n{email.body}".lower()
        company = self._extract_company(email)
        intent: IntentType = "other"

        recruiting_keywords = ["recruit", "role", "position", "hiring", "compensation", "equity"]
        lead_keywords = ["pricing", "price", "cost", "quote", "demo", "pilot", "discount", "case stud", "fundraising", "invest"]
        spam_keywords = ["unsubscribe", "buy now", "limited time", "guaranteed leads", "crypto", "webinar invite", "automated notification", "newsletter", "no-reply"]
        inquiry_keywords = ["partnership", "support", "help", "question", "integration", "conference", "invite", "vendor", "proposal"]

        if any(keyword in body_lower for keyword in spam_keywords):
            intent = "spam"
        elif any(keyword in body_lower for keyword in recruiting_keywords):
            intent = "recruiting"
        elif any(keyword in body_lower for keyword in lead_keywords):
            intent = "lead"
        elif any(keyword in body_lower for keyword in inquiry_keywords):
            intent = "inquiry"

        priority: PriorityType = "medium"
        if intent in {"lead", "recruiting"}:
            priority = "high"
        elif intent == "spam":
            priority = "low"
        if any(keyword in body_lower for keyword in ["urgent", "today", "asap", "affecting live orders", "by may"]):
            priority = "high"

        summary_sentences = []
        if company:
            summary_sentences.append(f"Sender appears to represent {company}.")
        summary_sentences.append(self._summarize_content(email.body))
        summary_sentences.append(f"The message was classified as {intent} with {priority} priority.")
        key_information = " ".join(sentence.strip() for sentence in summary_sentences if sentence).strip()

        return ParsedEmail(
            sender_name=email.sender_name,
            company=company,
            intent=intent,
            key_information=key_information,
            priority=priority,
        )

    def _extract_company(self, email: EmailMessage) -> str | None:
        domain = email.from_email.split("@")[-1].lower()
        domain_root = domain.split(".")[0]
        if domain_root in {"gmail", "yahoo", "outlook", "hotmail"}:
            return None

        body = f"{email.subject}\n{email.body}"
        company_match = re.search(r"(?:I(?:'m| am) with|I lead .*? at|from|at)\s+([A-Z][A-Za-z0-9& .-]{2,})", body)
        if company_match:
            cleaned = company_match.group(1).strip().rstrip(".,")
            cleaned = re.split(r"\s+(?:and|we|to|for)\b", cleaned)[0].strip()
            if cleaned:
                return cleaned
        return domain_root.replace("-", " ").replace("_", " ").title()

    def _summarize_content(self, body: str) -> str:
        normalized = " ".join(body.split())
        if len(normalized) <= 220:
            return normalized
        excerpt = normalized[:217].rsplit(" ", 1)[0]
        return f"{excerpt}..."
