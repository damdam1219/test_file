export const API_BASE = "http://localhost:7001";
export const WS_BASE  = "ws://localhost:7001";

export const TEST_CAMERAS = [
  { id: "test-camera-1", name: "테스트 카메라", location: "조립라인 - A동", active: true },
  { id: "test-camera-2", name: "조립라인",      location: "조립라인 - B동", active: false },
];

// ── 인메모리 Access Token 저장소 ───────────────────────────────────
let _accessToken: string | null = null;
let _tokenExpiresAt: number     = 0;   // ms timestamp
let _refreshing: Promise<boolean> | null = null;

export function setAccessToken(token: string, expiresInSeconds: number): void {
  _accessToken    = token;
  // 만료 2분(120s) 전을 "만료 기준"으로 설정 → silent refresh 트리거 시점
  _tokenExpiresAt = Date.now() + (expiresInSeconds - 120) * 1000;
}

export function clearAccessToken(): void {
  _accessToken    = null;
  _tokenExpiresAt = 0;
}

export function getAccessToken(): string | null {
  return _accessToken;
}

export function isTokenExpiringSoon(): boolean {
  return _accessToken !== null && Date.now() >= _tokenExpiresAt;
}

// ── Silent Refresh ────────────────────────────────────────────────
export async function silentRefresh(): Promise<boolean> {
  // 동시 다중 refresh 방지 — 진행 중이면 같은 Promise 재사용
  if (_refreshing) return _refreshing;

  _refreshing = (async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method:      "POST",
        credentials: "include",   // httpOnly 쿠키 자동 전송
      });
      if (!res.ok) {
        clearAccessToken();
        return false;
      }
      const data: { access_token: string; expires_in: number } = await res.json();
      setAccessToken(data.access_token, data.expires_in);
      return true;
    } catch {
      clearAccessToken();
      return false;
    } finally {
      _refreshing = null;
    }
  })();

  return _refreshing;
}

// ── 인증 fetch 래퍼 ───────────────────────────────────────────────
/**
 * 모든 인증 필요 API 요청에 사용.
 * - Access Token 만료 임박 시 자동 silent refresh
 * - 401 응답 시 refresh 1회 재시도
 * - refresh도 실패하면 window.dispatchEvent("auth:logout") 발행
 */
export async function authFetch(
  input: RequestInfo,
  init: RequestInit = {},
): Promise<Response> {
  // 만료 임박이면 미리 갱신
  if (isTokenExpiringSoon()) {
    await silentRefresh();
  }

  const doFetch = () =>
    fetch(input, {
      ...init,
      credentials: "include",
      headers: {
        ...(init.headers ?? {}),
        ...(  _accessToken ? { Authorization: `Bearer ${_accessToken}` } : {}),
      },
    });

  let res = await doFetch();

  // 401 → refresh 1회 후 재시도
  if (res.status === 401) {
    const ok = await silentRefresh();
    if (!ok) {
      window.dispatchEvent(new Event("auth:logout"));
      return res;
    }
    res = await doFetch();
  }

  return res;
}
