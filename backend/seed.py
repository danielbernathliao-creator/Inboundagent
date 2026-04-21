import asyncio
import logging

from backend.agents.ingestion import IngestionAgent
from backend.agents.parser import ParserAgent
from backend.agents.responder import ResponderAgent
from backend.agents.storage import StorageAgent
from backend.db.database import AsyncSessionLocal, init_db
from backend.pipeline import EmailPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


async def run_seed() -> None:
    await init_db()
    pipeline = EmailPipeline(
        ingestion=IngestionAgent(use_mock=True),
        parser=ParserAgent(use_mock=True),
        storage=StorageAgent(AsyncSessionLocal),
        responder=ResponderAgent(use_mock=True),
    )
    processed = await pipeline.process_new_emails()
    logger.info("Seeded processed emails", extra={"count": len(processed)})
    print(f"Seed complete. Processed {len(processed)} emails.")


if __name__ == "__main__":
    asyncio.run(run_seed())
