from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from sqlalchemy import text

from app.api.v1 import router as api_v1_router
from app.config import settings
from app.core.rate_limit import limiter
from app.core.rate_limit_handlers import rate_limit_exceeded_handler
from app.database import engine
from app.services.firebase import init_firebase
from app.core.logging import setup_logging
from app.services.llm.gigachat import close_gigachat_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    init_firebase()
    yield
    await close_gigachat_service()
    await engine.dispose()


_docs_url = "/docs" if settings.enable_api_docs else None
_redoc_url = "/redoc" if settings.enable_api_docs else None

app = FastAPI(
    title="Kis-Kis Backend",
    description="ИИ чат для школьников с анимированным аватаром, который помогает с домашними заданиями",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=_docs_url,
    redoc_url=_redoc_url,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

_cors_kwargs: dict = {
    "allow_origins": settings.cors_origins_list,
    "allow_methods": ["*"],
    "allow_headers": ["*"],
}
if "*" not in settings.cors_origins_list:
    _cors_kwargs["allow_credentials"] = True

app.add_middleware(CORSMiddleware, **_cors_kwargs)


@app.get("/health")
async def health_check():
    return {"status": "ok", "env": settings.app_env}


@app.get("/health/ready")
async def readiness_check():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unavailable", "database": "down"},
        )
    return {"status": "ok", "database": "up"}


@app.get("/")
async def root():
    return {"message": "Kis-Kis API is running", "env": settings.app_env}


app.include_router(api_v1_router)
