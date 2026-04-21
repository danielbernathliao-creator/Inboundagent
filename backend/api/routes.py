from fastapi import APIRouter, Depends, HTTPException, Query, Request

from backend.agents.ingestion import EmailMessage
from backend.agents.parser import ParsedEmail
from backend.agents.responder import ResponderAgent
from backend.agents.storage import StorageAgent
from backend.api.schemas import EmailListResponse, EmailOut, GenerateReplyResponse, HealthResponse, ProcessEmailsResponse
from backend.pipeline import EmailPipeline

router = APIRouter(prefix="/api", tags=["emails"])


def get_storage_agent(request: Request) -> StorageAgent:
    return request.app.state.storage_agent


def get_pipeline(request: Request) -> EmailPipeline:
    return request.app.state.email_pipeline


def get_responder_agent(request: Request) -> ResponderAgent:
    return request.app.state.responder_agent


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/emails", response_model=EmailListResponse)
async def list_emails(
    request: Request,
    storage: StorageAgent = Depends(get_storage_agent),
    priority: str | None = Query(default=None, pattern="^(high|medium|low)$"),
    intent: str | None = Query(default=None, pattern="^(inquiry|lead|recruiting|spam|other)$"),
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> EmailListResponse:
    emails = await storage.get_emails(priority=priority, search=search, intent=intent, limit=limit, offset=offset)
    total = await storage.count_emails(priority=priority, search=search, intent=intent)
    return EmailListResponse(emails=[EmailOut.model_validate(email) for email in emails], total=total, limit=limit, offset=offset)


@router.get("/emails/{email_id}", response_model=EmailOut)
async def get_email(email_id: int, storage: StorageAgent = Depends(get_storage_agent)) -> EmailOut:
    email = await storage.get_email_by_id(email_id)
    if email is None:
        raise HTTPException(status_code=404, detail="Email not found")
    return EmailOut.model_validate(email)


@router.post("/emails/process", response_model=ProcessEmailsResponse)
async def process_emails(pipeline: EmailPipeline = Depends(get_pipeline)) -> ProcessEmailsResponse:
    emails = await pipeline.process_new_emails()
    return ProcessEmailsResponse(processed=len(emails), emails=[EmailOut.model_validate(email) for email in emails])


@router.post("/emails/{email_id}/generate-reply", response_model=GenerateReplyResponse)
async def generate_reply(
    email_id: int,
    storage: StorageAgent = Depends(get_storage_agent),
    responder: ResponderAgent = Depends(get_responder_agent),
) -> GenerateReplyResponse:
    stored = await storage.get_email_by_id(email_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Email not found")

    email_message = EmailMessage(
        message_id=stored.message_id,
        from_email=stored.from_email,
        sender_name=stored.sender_name or stored.from_email.split("@", 1)[0],
        subject=stored.subject,
        body=stored.body,
        headers=stored.raw_headers or {},
        received_at=stored.processed_at,
    )
    parsed = ParsedEmail(
        sender_name=stored.sender_name or email_message.sender_name,
        company=stored.company,
        intent=stored.intent,
        key_information=stored.key_information or "",
        priority=stored.priority,
    )
    reply = await responder.generate_reply(email_message, parsed)
    updated = await storage.update_reply(email_id, reply)
    return GenerateReplyResponse.model_validate(updated)
