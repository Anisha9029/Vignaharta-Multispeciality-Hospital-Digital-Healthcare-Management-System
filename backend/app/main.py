"""FastAPI application entrypoint: middleware, error format, routes, health."""
import logging
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from jose import JWTError
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.routers import (
    admin,
    appointments,
    analytics,
    auth,
    chatbot,
    consultation,
    doctors,
    ml,
    nurse,
    notifications,
    patients,
    pharmacy,
    reports,
    scheduling,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    # Baseline hardening headers (CSP is tuned per response for PDFs/downloads).
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    detail = exc.detail
    if isinstance(detail, dict):
        if "code" in detail:
            payload = dict(detail)
        elif "error" in detail and isinstance(detail["error"], dict) and "code" in detail["error"]:
            payload = dict(detail["error"])
        else:
            payload = {"code": "HTTP_ERROR", "message": str(detail)}
    else:
        payload = {"code": "HTTP_ERROR", "message": str(detail)}
    payload.setdefault("request_id", getattr(request.state, "request_id", ""))
    return JSONResponse(status_code=exc.status_code, content={"error": payload})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Please check the highlighted fields.",
                "request_id": getattr(request.state, "request_id", ""),
                "details": exc.errors()[:5],
            }
        },
    )


@app.exception_handler(JWTError)
async def jwt_error_handler(request: Request, exc: JWTError):
    return JSONResponse(
        status_code=401,
        content={"error": {"code": "INVALID_TOKEN", "message": "Your session expired. Please sign in again.", "request_id": request.state.request_id}},
    )


@app.exception_handler(SQLAlchemyError)
async def db_error_handler(request: Request, exc: SQLAlchemyError):
    logging.getLogger("app").error("database error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "DATABASE_ERROR", "message": "Something went wrong. Please try again.", "request_id": request.state.request_id}},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    logging.getLogger("app").exception("unhandled error")
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "Something went wrong. Please try again.", "request_id": request.state.request_id}},
    )


API_PREFIX = "/api/v1"
for router_module in (
    auth, doctors, appointments, consultation, nurse, pharmacy, patients,
    reports, notifications, admin, analytics, ml, chatbot, scheduling,
):
    app.include_router(router_module.router, prefix=API_PREFIX)

app.include_router(scheduling.nurse_router, prefix=API_PREFIX)
app.include_router(scheduling.staff_router, prefix=API_PREFIX)


@app.get("/health")
def health():
    return {"status": "ok", "service": "vmh-hms-backend", "version": "1.0.0"}


@app.get("/api/v1/health/llm")
def llm_health():
    # Chatbot now uses rule-based responses, no LLM required
    return {
        "available": True,
        "driver": "rule_based",
        "model": "hospital-assistant",
        "message": "Chatbot uses rule-based responses without LLM",
    }
