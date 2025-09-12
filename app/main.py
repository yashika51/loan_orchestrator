from __future__ import annotations
import logging
from logging.config import dictConfig
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import settings
from .repositories.sql import SqlRepo
from .db import init_db
from .routers import applications, pipelines, runs
from .schemas.pipeline import PipelineCreate, StepDefinition
from .schemas.rule import TerminalRule
from app.schemas.enums import FinalStatus
from .services.validation import PipelineValidator

# -------- Logging --------
dictConfig(
    {
        "version": 1,
        "formatters": {"default": {"format": "%(levelname)s %(name)s - %(message)s"}},
        "handlers": {"default": {"class": "logging.StreamHandler", "formatter": "default"}},
        "root": {"level": "INFO", "handlers": ["default"]},
    }
)
logger = logging.getLogger("app")

app = FastAPI(title=settings.app_name)
repo = SqlRepo()
# -------- CORS --------
allow_origins = getattr(settings, "cors_allow_origins", None) or [
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------- Error handlers --------
def _error_payload(type_: str, message: str, status_code: int, details=None):
    out = {"error": {"type": type_, "message": message, "status": status_code}}
    if details is not None:
        out["error"]["details"] = details
    return out


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    detail = exc.detail or "HTTP error"
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload("HTTPException", detail, exc.status_code),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=_error_payload("ValidationError", "Invalid request", 422, details=exc.errors()),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_error_payload("InternalServerError", "Unexpected server error", 500),
    )


# -------- Seed default pipeline --------
def seed_default_pipeline_if_missing():
    """
    Default:
    1) any_failed(DTI, Amount) -> REJECTED
    2) sentiment flagged -> REJECTED
    3) risk <= threshold -> APPROVED
    4) else -> NEEDS_REVIEW
    """
    if repo.get_pipeline_by_name("default"):
        return

    steps = [
        StepDefinition(name="dti_rule", params={"max_dti": 0.40}),
        StepDefinition(
            name="amount_policy",
            params={"caps": {"ES": 30000, "FR": 25000, "DE": 35000, "OTHER": 20000}},
        ),
        StepDefinition(name="sentiment_check", params={}),
        StepDefinition(name="risk_scoring", params={"approve_threshold": 45}),
    ]
    rules = [
        TerminalRule(
            kind="any_failed",
            config={"steps": ["dti_rule", "amount_policy"]},
            status=FinalStatus.REJECTED,
        ),
        TerminalRule(
            kind="flag_equals",
            config={"step": "sentiment_check", "key": "flagged", "equals": True},
            status=FinalStatus.REJECTED,
        ),
        TerminalRule(
            kind="score_le",
            config={"step": "risk_scoring", "field": "risk", "threshold": 45},
            status=FinalStatus.APPROVED,
        ),
    ]
    payload = PipelineCreate(name="default", steps=steps, terminal_rules=rules)

    # validate then create; ignore race if another worker seeded first
    PipelineValidator.validate_pipeline(payload)
    try:
        repo.create_pipeline(payload)
        logger.info("Seeded default pipeline")
    except ValueError:
        logger.info("Default pipeline already exists (race)")


# -------- Startup --------
@app.on_event("startup")
def bootstrap():
    init_db()
    seed_default_pipeline_if_missing()


# -------- Routers --------
app.include_router(applications.router)
app.include_router(pipelines.router)
app.include_router(runs.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}
