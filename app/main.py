from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api import notifications, users, templates, webhooks, analytics
from app.database import engine, Base
from app.utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("startup", message="Notification Service starting up")
    yield
    await engine.dispose()
    logger.info("shutdown", message="Notification Service shut down")


app = FastAPI(
    title="Notification Service",
    description="A multi-channel notification service supporting Email, SMS, and Push notifications",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(notifications.router)
app.include_router(users.router)
app.include_router(templates.router)
app.include_router(webhooks.router)
app.include_router(analytics.router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "service": "notification-service"}