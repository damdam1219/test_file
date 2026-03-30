from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.camera import Camera
from app.schemas.camera import CameraCreate, CameraUpdate


async def get_camera(db: AsyncSession, camera_id: int) -> Camera | None:
    result = await db.execute(select(Camera).where(Camera.id == camera_id))
    return result.scalar_one_or_none()


async def get_cameras(db: AsyncSession) -> list[Camera]:
    result = await db.execute(select(Camera).order_by(Camera.id))
    return list(result.scalars().all())


async def create_camera(db: AsyncSession, data: CameraCreate) -> Camera:
    camera = Camera(**data.model_dump())
    db.add(camera)
    await db.flush()
    await db.refresh(camera)
    return camera


async def update_camera(db: AsyncSession, camera_id: int, data: CameraUpdate) -> Camera | None:
    camera = await get_camera(db, camera_id)
    if not camera:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(camera, field, value)
    await db.flush()
    await db.refresh(camera)
    return camera


async def delete_camera(db: AsyncSession, camera_id: int) -> bool:
    camera = await get_camera(db, camera_id)
    if not camera:
        return False
    await db.delete(camera)
    await db.flush()
    return True
