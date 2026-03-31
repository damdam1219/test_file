import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, close_db
import app.models  # noqa: F401 — 모든 모델을 Base에 등록
from app.api import health, cameras, websocket, ptz, auth

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ─── 서버 시작 ───────────────────────────────────────────
    try:
        await init_db()
    except Exception as e:
        logger.warning(f"DB 연결 실패 (무시하고 계속): {e}")
    yield
    # ─── 서버 종료 ───────────────────────────────────────────
    try:
        await close_db()
    except Exception:
        pass


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(cameras.router)
app.include_router(websocket.router)
app.include_router(ptz.router)


@app.get("/")
async def root():
    return {"status": "ok", "version": settings.APP_VERSION}
