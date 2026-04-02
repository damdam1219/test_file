import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status, Response, Request, Cookie
from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt, JWTError

from app.config import settings
from app.database import get_db
from app.schemas.auth import RegisterRequest, LoginRequest, LoginResponse, UserResponse
from app.crud.user import get_user_by_userid, get_user_by_email, create_user, verify_password
from app.redis_client import (
    store_refresh_token, get_refresh_user_id, delete_refresh_token,
    blocklist_access_token, is_access_token_blocked, refresh_token_ttl,
)
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])

_COOKIE = settings.JWT_REFRESH_COOKIE_NAME
_ACCESS_EXP  = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
_REFRESH_DAYS = settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS


# ── 토큰 생성 헬퍼 ────────────────────────────────────────────────────

def _make_access_token(user: User) -> tuple[str, str, datetime]:
    """(token, jti, expires_at) 반환"""
    jti     = str(uuid.uuid4())
    exp     = datetime.now(timezone.utc) + timedelta(minutes=_ACCESS_EXP)
    payload = {
        "sub":    str(user.id),
        "userid": user.userid,
        "role":   user.role.value,
        "jti":    jti,
        "exp":    exp,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, jti, exp


def _make_refresh_token() -> str:
    return str(uuid.uuid4())


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=_COOKIE,
        value=token,
        httponly=True,
        secure=False,        # 개발환경 HTTP — 운영 시 True로 변경
        samesite="strict",
        max_age=_REFRESH_DAYS * 86400,
        path="/auth",        # /auth/* 경로에서만 쿠키 전송
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=_COOKIE, path="/auth")


# ── 현재 사용자 검증 의존성 ───────────────────────────────────────────

async def get_current_user(request: Request, db: AsyncSession = Depends(get_db)) -> User:
    """
    Authorization: Bearer <access_token> 헤더 검증.
    블랙리스트 포함 확인. 실패 시 401.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="인증이 필요합니다",
        headers={"WWW-Authenticate": "Bearer"},
    )
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise credentials_exception

    token = auth_header[7:]
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        jti: str     = payload.get("jti")
        if not user_id or not jti:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # 블랙리스트 확인
    if await is_access_token_blocked(jti):
        raise credentials_exception

    from sqlalchemy import select
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


# ── 엔드포인트 ────────────────────────────────────────────────────────

@router.post("/register", response_model=UserResponse, status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    if await get_user_by_userid(db, body.userid):
        raise HTTPException(status_code=400, detail="이미 사용 중인 ID입니다")
    if await get_user_by_email(db, body.email):
        raise HTTPException(status_code=400, detail="이미 사용 중인 이메일입니다")
    if len(body.password) < 4:
        raise HTTPException(status_code=400, detail="비밀번호는 4자 이상이어야 합니다")
    if len(body.password.encode("utf-8")) > 72:
        raise HTTPException(status_code=400, detail="비밀번호는 72바이트를 초과할 수 없습니다")
    user = await create_user(db, body.userid, body.email, body.password, body.username)
    return user


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)):
    user = await get_user_by_userid(db, body.userid)
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="ID 또는 비밀번호가 올바르지 않습니다")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="비활성화된 계정입니다")

    access_token, _, _ = _make_access_token(user)
    refresh_token = _make_refresh_token()

    # Redis 저장 실패해도 로그인 자체는 성공 (Access Token은 정상 발급)
    # 단, Refresh Token 쿠키는 Redis 저장 성공 시에만 설정
    stored = await store_refresh_token(refresh_token, user.id, _REFRESH_DAYS)
    if stored:
        _set_refresh_cookie(response, refresh_token)

    return LoginResponse(
        access_token=access_token,
        expires_in=_ACCESS_EXP * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=dict)
async def refresh(
    response: Response,
    db: AsyncSession = Depends(get_db),
    refresh_token: str | None = Cookie(default=None, alias=_COOKIE),
):
    """
    Refresh Token(httpOnly Cookie)으로 새 Access Token 발급.
    Rolling refresh: Redis TTL 갱신 (접속 중 인증 연장).
    """
    invalid = HTTPException(status_code=401, detail="Refresh Token이 유효하지 않습니다")

    if not refresh_token:
        raise invalid

    user_id = await get_refresh_user_id(refresh_token)
    if user_id is None:
        _clear_refresh_cookie(response)
        raise invalid

    from sqlalchemy import select
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        await delete_refresh_token(refresh_token)
        _clear_refresh_cookie(response)
        raise invalid

    # Rolling: 기존 토큰 삭제 후 새 토큰 발급 (TTL 초기화)
    await delete_refresh_token(refresh_token)
    new_refresh = _make_refresh_token()
    await store_refresh_token(new_refresh, user.id, _REFRESH_DAYS)
    _set_refresh_cookie(response, new_refresh)

    access_token, _, _ = _make_access_token(user)
    return {"access_token": access_token, "expires_in": _ACCESS_EXP * 60}


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=_COOKIE),
):
    """
    로그아웃:
    1. Refresh Token Redis에서 즉시 삭제
    2. Access Token 블랙리스트 등록 (남은 만료시간 동안)
    3. 쿠키 삭제
    """
    # Refresh Token 삭제
    if refresh_token:
        await delete_refresh_token(refresh_token)
    _clear_refresh_cookie(response)

    # Access Token 블랙리스트 등록
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        try:
            payload = jwt.decode(
                token, settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
                options={"verify_exp": False},  # 만료돼도 jti 추출
            )
            jti = payload.get("jti")
            exp = payload.get("exp")
            if jti and exp:
                remaining = int(exp) - int(datetime.now(timezone.utc).timestamp())
                if remaining > 0:
                    await blocklist_access_token(jti, remaining)
        except JWTError:
            pass

    return {"message": "로그아웃 되었습니다"}


@router.get("/check-username")
async def check_username(username: str, db: AsyncSession = Depends(get_db)):
    existing = await get_user_by_userid(db, username)
    return {"available": existing is None}


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    """현재 로그인 사용자 정보 반환 (Access Token 유효성 확인용)"""
    return current_user
