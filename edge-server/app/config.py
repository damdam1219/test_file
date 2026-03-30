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
    YOLO_CONFIDENCE: float = 0.7
    YOLO_DEVICE: str = "cpu"

    # ─── 프레임 스트리밍 ────────────────────────────────────
    STREAM_JPEG_QUALITY: int = 75
    STREAM_FPS: int = 30        # 목표 스트림 프레임 속도
    YOLO_INTERVAL: int = 3      # N프레임마다 YOLO 1회 실행 (30fps 기준 실제 추론 10fps)
    STREAM_WIDTH: int = 640     # 송출 해상도 너비
    STREAM_HEIGHT: int = 360    # 송출 해상도 높이

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
