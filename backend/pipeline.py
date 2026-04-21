import asyncio
import logging

from backend.agents.ingestion import EmailMessage, IngestionAgent
from backend.agents.parser import ParserAgent
from backend.agents.responder import ResponderAgent
from backend.agents.storage import StorageAgent
from backend.db.models import ProcessedEmail

logger = logging.getLogger(__name__)


class EmailPipeline:
    def __init__(
        self,
        ingestion: IngestionAgent,
        parser: ParserAgent,
        storage: StorageAgent,
        responder: ResponderAgent,
    ) -> None:
        self.ingestion = ingestion
        self.parser = parser
        self.storage = storage
        self.responder = responder

    async def process_new_emails(self) -> list[ProcessedEmail]:
        emails = await self.ingestion.fetch_emails()
        logger.info("Processing emails in pipeline", extra={"count": len(emails)})
        processed = await asyncio.gather(*(self.process_single_email(email) for email in emails))
        return list(processed)

    async def process_single_email(self, email: EmailMessage) -> ProcessedEmail:
        parsed = await self.parser.parse(email)
        reply = await self.responder.generate_reply(email, parsed)
        stored = await self.storage.store_email(email, parsed, reply)
        return stored
