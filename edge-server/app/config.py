from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # ─── 앱 기본 ───────────────────────────────────────────
    APP_NAME: str = "Smart Safety Monitor - Edge Server"
    APP_VERSION: str = "0.1.0"
    EDGE_PORT: int = 7001
    DEBUG: bool = False

    # ─── 카메라 (테스트용 하드코딩 - 추후 DB 입력으로 변경) ──
    # TODO: 운영 시 카메라 정보는 DB에서 로드하도록 변경
    TEST_CAMERA_IP: str = "192.168.1.65"
    TEST_CAMERA_USER: str = "admin"
    TEST_CAMERA_PASSWORD: str = "Line2026@"

    @property
    def TEST_CAMERA_RTSP_URL(self) -> str:
        from urllib.parse import quote
        password = quote(self.TEST_CAMERA_PASSWORD, safe="")
        return f"rtsp://{self.TEST_CAMERA_USER}:{password}@{self.TEST_CAMERA_IP}:554/Streaming/Channels/101"

    # ─── WebSocket ─────────────────────────────────────────
    MAX_WS_CONNECTIONS: int = 10  # 전체 합산 기준

    # ─── PostgreSQL ────────────────────────────────────────
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "edge_database"
    POSTGRES_USER: str = "edge_user"
    POSTGRES_PASSWORD: str = "edge_password"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def DATABASE_URL_SYNC(self) -> str:
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # ─── Redis ─────────────────────────────────────────────
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    @property
    def REDIS_URL(self) -> str:
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # ─── 클라우드 ───────────────────────────────────────────
    CLOUD_INTERNAL_URL: str = "http://cloud-backend:8000"
    CLOUD_EXTERNAL_URL: str = "http://lineworldap.iptime.org:8000"
    CLOUD_API_KEY: str = ""

    # ─── AI 모델 ────────────────────────────────────────────
    YOLO_MODEL_PATH: str = "weights/yolov8n-pose.pt"
    YOLO_CONFIDENCE: float = 0.5
    YOLO_DEVICE: str = "cpu"

    # ─── 프레임 스트리밍 ────────────────────────────────────
    STREAM_JPEG_QUALITY: int = 75
    STREAM_FPS: int = 30
    YOLO_INTERVAL: int = 3      # N프레임마다 YOLO 1회 실행 (15fps 기준 실제 추론 ~5fps)
    STREAM_WIDTH: int = 640     # 송출 해상도 너비
    STREAM_HEIGHT: int = 360    # 송출 해상도 높이

    # ─── REBA 임계값 ────────────────────────────────────────
    # REBA 점수 기준 (1~15): 이 점수 이상이면 해당 등급으로 알람 발생
    REBA_WARNING_SCORE: int = 5   # 주의: REBA 5점 이상 (MEDIUM 구간)
    REBA_DANGER_SCORE:  int = 8   # 위험: REBA 8점 이상 (HIGH 구간)

    # ─── 피로도 임계값 ──────────────────────────────────────
    # 피로도 % 기준 (0~100): 이 값 이상이면 알람 발생
    FATIGUE_WARNING_PCT:  float = 60.0  # 주의: 피로도 60% 이상
    FATIGUE_DANGER_PCT:   float = 80.0  # 위험: 피로도 80% 이상
    FATIGUE_ALERT_COOLDOWN_SEC: float = 30.0  # 동일 알람 재발송 최소 간격 (초)

    # ─── 반복동작 임계값 ────────────────────────────────────
    # 감지된 반복 횟수 기준
    REPETITION_WARNING_COUNT: int = 20  # 주의: 반복 20회 이상 (5분 이내)
    REPETITION_DANGER_COUNT:  int = 40  # 위험: 반복 40회 이상 (5분 경과 후 계속 반복)

    # ─── JWT ───────────────────────────────────────────────
    JWT_SECRET_KEY: str = "change-this-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24시간

    # ─── ByteTrack 추적기 설정 ──────────────────────────────
    TRACK_HIGH_THRESH:   float = 0.6   # 1차 매칭 감지 신뢰도 임계값
    TRACK_LOW_THRESH:    float = 0.1   # 2차 매칭 감지 신뢰도 임계값
    TRACK_MATCH_THRESH:  float = 0.8   # IoU 매칭 임계값 (높을수록 엄격)
    TRACK_MAX_LOST:      int   = 30    # 이 프레임 수 이상 미감지 시 트랙 삭제

    # ─── person_validation_filter 설정 ──────────────────────
    # 노이즈 감지 제거 기준
    PERSON_MIN_CONFIDENCE:  float = 0.4   # 최소 감지 신뢰도 (이하 제거)
    PERSON_MIN_BBOX_AREA:   int   = 1500  # 최소 bbox 면적 px² (이하 제거, 너무 작은 감지)
    PERSON_MIN_KEYPOINTS:   int   = 5     # 최소 유효 키포인트 수 (이하 제거, 자세 계산 불가)
    PERSON_BORDER_MARGIN:   int   = 5     # 화면 가장자리 마진 px (bbox 중심 기준으로 완화)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
