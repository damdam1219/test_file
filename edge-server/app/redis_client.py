import logging
import time
from collections import defaultdict
import redis.asyncio as aioredis
from redis.exceptions import ConnectionError as RedisConnectionError, RedisError
from app.config import settings

logger = logging.getLogger(__name__)

_redis: aioredis.Redis | None = None
_redis_available: bool = True   # 한 번 실패하면 짧은 시간 재시도 억제용 플래그


def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=2,   # 연결 대기 최대 2초
            socket_timeout=2,
        )
    return _redis


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        try:
            await _redis.aclose()
        except Exception:
            pass
        _redis = None


# ── Refresh Token ─────────────────────────────────────────────────────
REFRESH_PREFIX   = "refresh:"    # refresh:{token} → user_id
BLOCKLIST_PREFIX = "blocklist:"  # blocklist:{jti} → "1"


async def store_refresh_token(token: str, user_id: int, expire_days: int) -> bool:
    """Redis에 Refresh Token 저장. 실패 시 False 반환 (로그인 자체는 유지)."""
    try:
        r = get_redis()
        await r.setex(f"{REFRESH_PREFIX}{token}", expire_days * 86400, str(user_id))
        return True
    except (RedisConnectionError, RedisError, OSError) as e:
        logger.warning(f"[Redis] store_refresh_token 실패 — Refresh Token 저장 불가: {e}")
        return False


async def get_refresh_user_id(token: str) -> int | None:
    """Refresh Token → user_id. Redis 불가 시 None 반환 (→ 재로그인 필요)."""
    try:
        r = get_redis()
        val = await r.get(f"{REFRESH_PREFIX}{token}")
        return int(val) if val else None
    except (RedisConnectionError, RedisError, OSError) as e:
        logger.warning(f"[Redis] get_refresh_user_id 실패: {e}")
        return None


async def delete_refresh_token(token: str) -> None:
    try:
        r = get_redis()
        await r.delete(f"{REFRESH_PREFIX}{token}")
    except (RedisConnectionError, RedisError, OSError) as e:
        logger.warning(f"[Redis] delete_refresh_token 실패 (무시): {e}")


async def refresh_token_ttl(token: str) -> int:
    """남은 TTL(초). Redis 불가 시 -2."""
    try:
        r = get_redis()
        return await r.ttl(f"{REFRESH_PREFIX}{token}")
    except (RedisConnectionError, RedisError, OSError):
        return -2


# ── 로컬 블랙리스트 (Redis 장애 시 fallback) ─────────────────────────
# {jti: expires_at(unix timestamp)} — Access Token 만료 시각까지만 유지
_local_blocklist: dict[str, float] = {}


def _local_blocklist_add(jti: str, ttl_seconds: int) -> None:
    _local_blocklist[jti] = time.time() + ttl_seconds


def _local_blocklist_check(jti: str) -> bool:
    exp = _local_blocklist.get(jti)
    if exp is None:
        return False
    if time.time() > exp:
        # 만료된 항목 정리
        _local_blocklist.pop(jti, None)
        return False
    return True


# ── Access Token 블랙리스트 ───────────────────────────────────────────
async def blocklist_access_token(jti: str, ttl_seconds: int) -> None:
    """
    로그아웃 시 Access Token 블랙리스트 등록.
    Redis 저장 실패해도 로컬 메모리에 fallback 등록 → 동일 프로세스 내에서는 차단 유지.
    """
    # 로컬에 항상 등록 (Redis 성공 여부 무관)
    _local_blocklist_add(jti, ttl_seconds)
    try:
        r = get_redis()
        await r.setex(f"{BLOCKLIST_PREFIX}{jti}", ttl_seconds, "1")
    except (RedisConnectionError, RedisError, OSError) as e:
        logger.warning(f"[Redis] blocklist_access_token 실패 — 로컬 블랙리스트만 적용: {e}")


async def is_access_token_blocked(jti: str) -> bool:
    """
    Redis 확인 우선, 실패 시 로컬 메모리 블랙리스트로 fallback.
    로컬에도 없으면 False (통과).
    """
    # 로컬 캐시 먼저 확인 (Redis 왕복 없이 빠름 + Redis 장애 시 보호)
    if _local_blocklist_check(jti):
        return True
    try:
        r = get_redis()
        return await r.exists(f"{BLOCKLIST_PREFIX}{jti}") == 1
    except (RedisConnectionError, RedisError, OSError) as e:
        logger.warning(f"[Redis] is_access_token_blocked 실패 — 로컬 블랙리스트 기준으로 판단: {e}")
        return False  # 로컬에 없으면 통과 (이미 위에서 로컬 확인 완료)
