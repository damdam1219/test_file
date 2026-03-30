import { useEffect, useRef, useState, useCallback } from "react";
import { WS_BASE } from "../api";

interface FrameMessage {
  type: "frame";
  frame: string;
  person_count: number;
  fps: number;
}

const RECONNECT_INTERVAL = 3000;
const RECONNECT_MAX = 10;

export function useWebSocket(cameraId: string, enabled: boolean = true) {
  const wsRef        = useRef<WebSocket | null>(null);
  const retryCount   = useRef(0);
  const retryTimer   = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [frame,       setFrame]       = useState<string | null>(null);
  const [personCount, setPersonCount] = useState(0);
  const [fps,         setFps]         = useState(0);
  const [connected,   setConnected]   = useState(false);

  const connect = useCallback(() => {
    if (!enabled) return;
    if (wsRef.current) wsRef.current.close();

    const ws = new WebSocket(`${WS_BASE}/ws/${cameraId}`);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      retryCount.current = 0;
    };

    ws.onmessage = (e) => {
      const msg: FrameMessage = JSON.parse(e.data);
      if (msg.type === "frame") {
        setFrame(msg.frame);
        setPersonCount(msg.person_count);
        setFps(msg.fps);
      }
    };

    ws.onclose = () => {
      setConnected(false);
      if (retryCount.current < RECONNECT_MAX) {
        retryCount.current += 1;
        retryTimer.current = setTimeout(connect, RECONNECT_INTERVAL);
      }
    };

    ws.onerror = () => ws.close();
  }, [cameraId]);

  useEffect(() => {
    connect();
    return () => {
      if (retryTimer.current) clearTimeout(retryTimer.current);
      wsRef.current?.close();
    };
  }, [connect]);

  return { frame, personCount, fps, connected };
}
