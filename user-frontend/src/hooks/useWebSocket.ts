import { useEffect, useRef, useState, useCallback } from "react";
import { WS_BASE } from "../api";

// workers가 마지막으로 비어있지 않은 frame 수신 후 이 시간(ms) 동안 새 frame이 없으면 자동 비움
const WORKER_STALE_MS = 800;

export interface WorkerSummary {
  track_id: number;
  reba_score: number | null;
  risk_level: "LOW" | "MEDIUM" | "HIGH" | "VERY_HIGH" | null;
  bbox: [number, number, number, number] | null; // [x1,y1,x2,y2] normalized 0~1
}

export interface BodyPartFatigue {
  name: string;
  fatigue: number;
  peak: number;
  sustained_time: number;
}

export interface WorkerFatigue {
  track_id: number;
  overall_fatigue: number;
  body_parts: Record<string, BodyPartFatigue>;
}

export interface WorkerRepetition {
  track_id: number;
  repetition_count: number;
  pattern_duration: number;
  similarity: number;
  alert_level: "warning" | "danger" | null;
  repetition_type: string | null;
  repetition_type_name: string | null;
}

interface FrameMessage {
  type: "frame";
  frame: string;
  person_count: number;
  fps: number;
  workers?: WorkerSummary[];
}

interface FatigueMessage {
  type: "fatigue";
  workers: WorkerFatigue[];
}

interface RepetitionMessage {
  type: "repetition";
  workers: WorkerRepetition[];
}

export interface BackendAlert {
  track_id:    number;
  level:       "warning" | "danger";
  type:        "fatigue" | "repetition";
  timestamp:   string | Date;
  message:     string;
  body_part?:  string;
  fatigue?:    number;
  camera_id?:  number;
  camera_name?: string;
  camera_zone?: string;
}

interface AlertsMessage {
  type: "alerts";
  alerts: BackendAlert[];
}

type WsMessage = FrameMessage | FatigueMessage | RepetitionMessage | AlertsMessage;

const RECONNECT_INTERVAL = 3000;
const RECONNECT_MAX = 10;

export function useWebSocket(cameraId: number | string, enabled: boolean = true) {
  const wsRef        = useRef<WebSocket | null>(null);
  const retryCount   = useRef(0);
  const retryTimer   = useRef<ReturnType<typeof setTimeout> | null>(null);
  const staleTimer   = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [frame,          setFrame]          = useState<string | null>(null);
  const [personCount,    setPersonCount]    = useState(0);
  const [fps,            setFps]            = useState(0);
  const [connected,      setConnected]      = useState(false);
  const [connecting,     setConnecting]     = useState(false);
  const [workers,        setWorkers]        = useState<WorkerSummary[]>([]);
  const [fatigueMap,     setFatigueMap]     = useState<Record<number, WorkerFatigue>>({});
  const [repetitionMap,  setRepetitionMap]  = useState<Record<number, WorkerRepetition>>({});
  const [backendAlerts,  setBackendAlerts]  = useState<BackendAlert[]>([]);

  const connect = useCallback(() => {
    if (!enabled) return;
    if (wsRef.current) wsRef.current.close();

    setConnecting(true);
    const ws = new WebSocket(`${WS_BASE}/ws/${cameraId}`);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      setConnecting(false);
      retryCount.current = 0;
    };

    ws.onmessage = (e) => {
      let msg: WsMessage;
      try {
        msg = JSON.parse(e.data);
      } catch {
        return;
      }

      if (msg.type === "frame") {
        setFrame(msg.frame);
        setPersonCount(msg.person_count);
        setFps(msg.fps);
        // workers 항상 갱신 (undefined면 빈 배열 → 사라진 작업자 bbox 제거)
        const currentWorkers = msg.workers ?? [];
        setWorkers(currentWorkers);

        // stale 타이머: 마지막으로 workers가 있었던 프레임 이후 WORKER_STALE_MS 초과 시 강제 비움
        // workers가 없는 프레임이 오면 타이머 없이 즉시 비움
        if (staleTimer.current) clearTimeout(staleTimer.current);
        if (currentWorkers.length > 0) {
          staleTimer.current = setTimeout(() => {
            setWorkers([]);
            setFatigueMap({});
            setRepetitionMap({});
          }, WORKER_STALE_MS);
        } else {
          // workers 없는 프레임 → 즉시 비움 (백엔드가 명시적으로 빈 배열을 보낸 것)
          setWorkers([]);
        }

        // 현재 프레임에 없는 작업자를 fatigueMap / repetitionMap 에서 제거
        if (currentWorkers.length === 0) {
          setFatigueMap({});
          setRepetitionMap({});
        } else {
          const liveIds = new Set(currentWorkers.map(w => w.track_id));
          setFatigueMap(prev => {
            const pruned: Record<number, WorkerFatigue> = {};
            for (const id in prev) {
              if (liveIds.has(Number(id))) pruned[Number(id)] = prev[Number(id)];
            }
            return pruned;
          });
          setRepetitionMap(prev => {
            const pruned: Record<number, WorkerRepetition> = {};
            for (const id in prev) {
              if (liveIds.has(Number(id))) pruned[Number(id)] = prev[Number(id)];
            }
            return pruned;
          });
        }
      } else if (msg.type === "fatigue") {
        setFatigueMap(prev => {
          const next = { ...prev };
          msg.workers.forEach(w => {
            next[w.track_id] = w;
          });
          return next;
        });
      } else if (msg.type === "repetition") {
        setRepetitionMap(prev => {
          const next = { ...prev };
          msg.workers.forEach(w => {
            next[w.track_id] = w;
          });
          return next;
        });
      } else if (msg.type === "alerts") {
        // 백엔드에서 생성된 알림 수신
        setBackendAlerts(prev => [...msg.alerts, ...prev].slice(0, 100));
      }
    };

    ws.onclose = () => {
      setConnected(false);
      if (retryCount.current < RECONNECT_MAX) {
        retryCount.current += 1;
        setConnecting(true);
        retryTimer.current = setTimeout(connect, RECONNECT_INTERVAL);
      } else {
        setConnecting(false);
      }
    };

    ws.onerror = () => ws.close();
  }, [cameraId]);

  useEffect(() => {
    connect();
    return () => {
      if (retryTimer.current) clearTimeout(retryTimer.current);
      if (staleTimer.current) clearTimeout(staleTimer.current);
      wsRef.current?.close();
    };
  }, [connect]);

  return {
    frame,
    personCount,
    fps,
    connected,
    connecting,
    workers,
    fatigueMap,
    repetitionMap,
    backendAlerts,
  };
}
