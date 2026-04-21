from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EmailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    message_id: str
    from_email: str
    sender_name: str | None = None
    company: str | None = None
    subject: str
    body: str
    intent: Literal["inquiry", "lead", "recruiting", "spam", "other"]
    key_information: str | None = None
    priority: Literal["high", "medium", "low"]
    suggested_reply: str | None = None
    processed_at: datetime
    created_at: datetime


class EmailListResponse(BaseModel):
    emails: list[EmailOut]
    total: int
    limit: int
    offset: int


class ProcessEmailsResponse(BaseModel):
    processed: int
    emails: list[EmailOut]


class GenerateReplyResponse(EmailOut):
    pass


class HealthResponse(BaseModel):
    status: str = Field(default="ok")
