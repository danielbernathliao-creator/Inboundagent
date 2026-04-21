import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.agents.ingestion import IngestionAgent
from backend.agents.parser import ParserAgent
from backend.agents.responder import ResponderAgent
from backend.agents.storage import StorageAgent
from backend.api.routes import router
from backend.config import get_settings
from backend.db.database import AsyncSessionLocal, init_db
from backend.pipeline import EmailPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    await init_db()
    ingestion = IngestionAgent(settings=settings)
    parser = ParserAgent(settings=settings)
    responder = ResponderAgent(settings=settings)
    storage = StorageAgent(AsyncSessionLocal)
    app.state.settings = settings
    app.state.ingestion_agent = ingestion
    app.state.parser_agent = parser
    app.state.responder_agent = responder
    app.state.storage_agent = storage
    app.state.email_pipeline = EmailPipeline(ingestion=ingestion, parser=parser, storage=storage, responder=responder)
    logger.info("Inboundagent backend started")
    yield
    logger.info("Inboundagent backend stopped")


app = FastAPI(title="Inboundagent API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
