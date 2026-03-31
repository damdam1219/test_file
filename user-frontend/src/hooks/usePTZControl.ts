import { useState, useCallback } from "react";
import {
  ptzMove,
  ptzStop,
  ptzZoom,
  ptzGoToPreset,
  ptzSetSpeed,
  type PTZDirection,
} from "../api/ptz";

interface PTZSpeed {
  pan: number;
  tilt: number;
  zoom: number;
}

export const PTZActions = {
  UP:        "up",
  DOWN:      "down",
  LEFT:      "left",
  RIGHT:     "right",
  LEFTUP:    "leftup",
  RIGHTUP:   "rightup",
  LEFTDOWN:  "leftdown",
  RIGHTDOWN: "rightdown",
} as const;

export type PTZAction = typeof PTZActions[keyof typeof PTZActions];

export function usePTZControl(cameraId: string) {
  const [isMoving,      setIsMoving]      = useState(false);
  const [currentAction, setCurrentAction] = useState<PTZAction | null>(null);
  const [speed,         setSpeedState]    = useState<PTZSpeed>({ pan: 50, tilt: 50, zoom: 50 });

  const startMove = useCallback((action: PTZAction) => {
    setIsMoving(true);
    setCurrentAction(action);
    ptzMove(cameraId, {
      action:     action as PTZDirection,
      pan_speed:  speed.pan,
      tilt_speed: speed.tilt,
    });
  }, [cameraId, speed]);

  const stopMove = useCallback(() => {
    if (!isMoving) return;
    setIsMoving(false);
    setCurrentAction(null);
    ptzStop(cameraId);
  }, [cameraId, isMoving]);

  const zoomIn = useCallback(() => {
    ptzZoom(cameraId, { direction: "in", speed: speed.zoom });
  }, [cameraId, speed.zoom]);

  const zoomOut = useCallback(() => {
    ptzZoom(cameraId, { direction: "out", speed: speed.zoom });
  }, [cameraId, speed.zoom]);

  const goToPreset = useCallback((presetId: number) => {
    ptzGoToPreset(cameraId, { preset_id: presetId });
  }, [cameraId]);

  const setSpeed = useCallback((pan: number, tilt: number, zoom: number) => {
    setSpeedState({ pan, tilt, zoom });
    ptzSetSpeed(cameraId, { pan_speed: pan, tilt_speed: tilt, zoom_speed: zoom });
  }, [cameraId]);

  return {
    isMoving,
    currentAction,
    speed,
    startMove,
    stopMove,
    zoomIn,
    zoomOut,
    goToPreset,
    setSpeed,
  };
}
