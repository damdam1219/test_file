export interface Camera {
  id: string;
  name: string;
  location: string;
  status: "connected" | "disconnected" | "error";
  fps: number;
  person_count: number;
}

export interface RebaResult {
  score: number;
  risk_level: "LOW" | "MEDIUM" | "HIGH" | "VERY_HIGH";
  joint_angles: {
    neck: number;
    trunk: number;
    legs: number;
    upper_arm: number;
    lower_arm: number;
    wrist: number;
  };
}

export interface Worker {
  track_id: number;
  bbox: [number, number, number, number];
  confidence: number;
  reba: RebaResult | null;
}

export interface FrameMessage {
  type: "frame";
  frame: string;       // base64 JPEG
  person_count: number;
  fps: number;
}
