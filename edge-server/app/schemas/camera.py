from datetime import datetime
from pydantic import BaseModel


class CameraCreate(BaseModel):
    name: str
    zone: str
    description: str | None = None
    rtsp_url: str
    enabled: bool = True


class CameraUpdate(BaseModel):
    name: str | None = None
    zone: str | None = None
    description: str | None = None
    rtsp_url: str | None = None
    enabled: bool | None = None


class CameraResponse(BaseModel):
    id: int
    cloud_camera_id: int | None
    name: str
    zone: str
    description: str | None
    rtsp_url: str
    enabled: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
