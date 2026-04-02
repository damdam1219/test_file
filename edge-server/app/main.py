import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, close_db
from app.redis_client import get_redis, close_redis
import app.models  # noqa: F401 — 모든 모델을 Base에 등록
from app.api import health, cameras, websocket, ptz, auth, analysis

logger = logging.getLogger(__name__)

# ─── 필수 설정 검증 ───────────────────────────────────────────
if not settings.JWT_SECRET_KEY:
    raise RuntimeError(
        "JWT_SECRET_KEY가 설정되지 않았습니다. "
        "edge-server/.env 파일에 JWT_SECRET_KEY=<random-hex-32> 를 추가하세요.\n"
        "  생성 명령: python3 -c \"import secrets; print(secrets.token_hex(32))\""
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ─── 서버 시작 ───────────────────────────────────────────
    try:
        await init_db()
    except Exception as e:
        logger.warning(f"DB 연결 실패 (무시하고 계속): {e}")
    try:
        await get_redis().ping()
        logger.info("Redis 연결 성공")
    except Exception as e:
        logger.warning(f"Redis 연결 실패 (무시하고 계속): {e}")
    yield
    # ─── 서버 종료 ───────────────────────────────────────────
    try:
        await close_db()
    except Exception:
        pass
    try:
        await close_redis()
    except Exception:
        pass


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:7001"],
    allow_credentials=True,   # httpOnly Cookie 전송을 위해 True 필요
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(cameras.router)
app.include_router(websocket.router)
app.include_router(ptz.router)
app.include_router(analysis.router)



@app.get("/")
async def root():
    return {"status": "ok", "version": settings.APP_VERSION}
