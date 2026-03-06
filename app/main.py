import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.logging import setup_logging
from app.db.session import async_session_maker
from app.services.parser import parse_and_store
from app.services.scheduler import create_scheduler

logger = logging.getLogger(__name__)

async def _run_parse_job() -> None:
    try:
        async with async_session_maker() as session:
            await parse_and_store(session)
    except Exception as exc:
        logger.exception("Ошибка фонового парсинга: %s", exc)

@asynccontextmanager
async def app_lifespan(application: FastAPI):
    await _run_parse_job()

    scheduler = create_scheduler(_run_parse_job)
    scheduler.start()

    application.state.scheduler = scheduler
    yield
    scheduler = getattr(application.state, "scheduler", None)
    if scheduler:
        scheduler.shutdown(wait=False)

setup_logging()
app = FastAPI(
    title="Selectel Vacancies API",
    lifespan=app_lifespan
)
app.include_router(api_router)
