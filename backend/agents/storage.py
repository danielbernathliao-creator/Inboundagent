import logging
from datetime import datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend.agents.ingestion import EmailMessage
from backend.agents.parser import ParsedEmail
from backend.db.models import ProcessedEmail

logger = logging.getLogger(__name__)


class StorageAgent:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self.session_factory = session_factory

    async def store_email(self, email: EmailMessage, parsed: ParsedEmail, reply: str | None = None) -> ProcessedEmail:
        payload = {
            "message_id": email.message_id,
            "from_email": email.from_email,
            "sender_name": parsed.sender_name or email.sender_name,
            "company": parsed.company,
            "subject": email.subject,
            "body": email.body,
            "intent": parsed.intent,
            "key_information": parsed.key_information,
            "priority": parsed.priority,
            "suggested_reply": reply,
            "raw_headers": email.headers,
            "processed_at": datetime.now(timezone.utc),
        }

        async with self.session_factory() as session:
            logger.info("Persisting processed email", extra={"message_id": email.message_id})
            stmt = (
                insert(ProcessedEmail)
                .values(**payload)
                .on_conflict_do_update(
                    index_elements=[ProcessedEmail.message_id],
                    set_={
                        "from_email": payload["from_email"],
                        "sender_name": payload["sender_name"],
                        "company": payload["company"],
                        "subject": payload["subject"],
                        "body": payload["body"],
                        "intent": payload["intent"],
                        "key_information": payload["key_information"],
                        "priority": payload["priority"],
                        "suggested_reply": payload["suggested_reply"],
                        "raw_headers": payload["raw_headers"],
                        "processed_at": payload["processed_at"],
                    },
                )
                .returning(ProcessedEmail.id)
            )
            result = await session.execute(stmt)
            email_id = result.scalar_one()
            await session.commit()

        stored = await self.get_email_by_id(email_id)
        if stored is None:
            raise RuntimeError(f"Stored email {email_id} could not be reloaded")
        return stored

    async def get_emails(
        self,
        priority: str | None,
        search: str | None,
        intent: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ProcessedEmail]:
        async with self.session_factory() as session:
            stmt = self._build_filtered_query(priority=priority, search=search, intent=intent).order_by(ProcessedEmail.processed_at.desc()).limit(limit).offset(offset)
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def count_emails(self, priority: str | None, search: str | None, intent: str | None = None) -> int:
        async with self.session_factory() as session:
            stmt = self._build_filtered_query(priority=priority, search=search, intent=intent, count_only=True)
            result = await session.execute(stmt)
            return int(result.scalar_one())

    async def get_email_by_id(self, email_id: int) -> ProcessedEmail | None:
        async with self.session_factory() as session:
            result = await session.execute(select(ProcessedEmail).where(ProcessedEmail.id == email_id))
            return result.scalar_one_or_none()

    async def update_reply(self, email_id: int, reply: str) -> ProcessedEmail:
        async with self.session_factory() as session:
            result = await session.execute(select(ProcessedEmail).where(ProcessedEmail.id == email_id))
            email = result.scalar_one_or_none()
            if email is None:
                raise ValueError(f"Email with id {email_id} was not found")
            email.suggested_reply = reply
            await session.commit()
            await session.refresh(email)
            return email

    def _build_filtered_query(self, priority: str | None, search: str | None, intent: str | None, count_only: bool = False):
        stmt = select(func.count(ProcessedEmail.id)) if count_only else select(ProcessedEmail)
        if priority:
            stmt = stmt.where(ProcessedEmail.priority == priority)
        if intent:
            stmt = stmt.where(ProcessedEmail.intent == intent)
        if search:
            term = f"%{search}%"
            stmt = stmt.where(
                or_(
                    ProcessedEmail.subject.ilike(term),
                    ProcessedEmail.body.ilike(term),
                    ProcessedEmail.key_information.ilike(term),
                    ProcessedEmail.sender_name.ilike(term),
                    ProcessedEmail.company.ilike(term),
                )
            )
        return stmt
