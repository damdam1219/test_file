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

export function usePTZControl(cameraId: number | string | null) {
  const camIdStr = String(cameraId ?? "");
  const [isMoving,      setIsMoving]      = useState(false);
  const [currentAction, setCurrentAction] = useState<PTZAction | null>(null);
  const [speed,         setSpeedState]    = useState<PTZSpeed>({ pan: 50, tilt: 50, zoom: 50 });

  const startMove = useCallback((action: PTZAction) => {
    setIsMoving(true);
    setCurrentAction(action);
    ptzMove(camIdStr, {
      action:     action as PTZDirection,
      pan_speed:  speed.pan,
      tilt_speed: speed.tilt,
    });
  }, [camIdStr, speed]);

  const stopMove = useCallback(() => {
    if (!isMoving) return;
    setIsMoving(false);
    setCurrentAction(null);
    ptzStop(camIdStr);
  }, [camIdStr, isMoving]);

  const zoomIn = useCallback(() => {
    ptzZoom(camIdStr, { direction: "in", speed: speed.zoom });
  }, [camIdStr, speed.zoom]);

  const zoomOut = useCallback(() => {
    ptzZoom(camIdStr, { direction: "out", speed: speed.zoom });
  }, [camIdStr, speed.zoom]);

  const goToPreset = useCallback((presetId: number) => {
    ptzGoToPreset(camIdStr, { preset_id: presetId });
  }, [camIdStr]);

  const setSpeed = useCallback((pan: number, tilt: number, zoom: number) => {
    setSpeedState({ pan, tilt, zoom });
    ptzSetSpeed(camIdStr, { pan_speed: pan, tilt_speed: tilt, zoom_speed: zoom });
  }, [camIdStr]);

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
