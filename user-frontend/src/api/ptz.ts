import { API_BASE, authFetch } from "./index";

export type PTZDirection =
  | "up" | "down" | "left" | "right"
  | "leftup" | "rightup" | "leftdown" | "rightdown";

export interface PTZMovePayload {
  action: PTZDirection;
  pan_speed: number;
  tilt_speed: number;
}

export interface PTZZoomPayload {
  direction: "in" | "out";
  speed: number;
}

export interface PTZPresetPayload {
  preset_id: number;
}

export interface PTZSpeedPayload {
  pan_speed: number;
  tilt_speed: number;
  zoom_speed: number;
}

export async function ptzMove(cameraId: string, payload: PTZMovePayload): Promise<void> {
  await authFetch(`${API_BASE}/api/cameras/${cameraId}/ptz/move`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function ptzStop(cameraId: string): Promise<void> {
  await authFetch(`${API_BASE}/api/cameras/${cameraId}/ptz/stop`, {
    method: "POST",
  });
}

export async function ptzZoom(cameraId: string, payload: PTZZoomPayload): Promise<void> {
  await authFetch(`${API_BASE}/api/cameras/${cameraId}/ptz/zoom`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function ptzGoToPreset(cameraId: string, payload: PTZPresetPayload): Promise<void> {
  await authFetch(`${API_BASE}/api/cameras/${cameraId}/ptz/preset/goto`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function ptzSetSpeed(cameraId: string, payload: PTZSpeedPayload): Promise<void> {
  await authFetch(`${API_BASE}/api/cameras/${cameraId}/ptz/speed`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
