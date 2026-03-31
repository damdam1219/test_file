import type {
  AnalysisStats, EnvironmentData, FatigueTrendPoint,
  JointUsageItem, DangerTypeItem, PosturePattern,
  WorkerRankItem, AnalysisAlert, InsightsData,
} from "./types";

const genFatigue = (base: number): FatigueTrendPoint[] =>
  Array.from({ length: 24 }, (_, i) => ({
    time: `${String(i).padStart(2, "0")}:00`,
    fatigue: Math.max(0, Math.min(100, base + Math.random() * 30 - 15)),
  }));

export const MOCK_STATS: AnalysisStats = {
  danger_count: 45,
  avg_fatigue:  62.5,
  avg_reba:     7.2,
  alert_count:  23,
};

export const MOCK_ENVIRONMENT: EnvironmentData = {
  avg_temperature: 24.5,
  avg_humidity:    55.3,
  avg_gas:         12.7,
};

export const MOCK_FATIGUE_TREND: Record<string, FatigueTrendPoint[]> = {
  "전체": genFatigue(55),
  "A":    genFatigue(60),
  "B":    genFatigue(50),
  "C":    genFatigue(45),
};

export const MOCK_JOINT_USAGE: JointUsageItem[] = [
  { label: "목",       usage_ratio: 65, avg_fatigue: 58, joint: "neck" },
  { label: "허리/몸통", usage_ratio: 78, avg_fatigue: 72, joint: "trunk" },
  { label: "다리",     usage_ratio: 45, avg_fatigue: 38, joint: "legs" },
  { label: "어깨/상완", usage_ratio: 82, avg_fatigue: 68, joint: "upper_arms" },
  { label: "팔꿈치/하완", usage_ratio: 52, avg_fatigue: 45, joint: "lower_arms" },
  { label: "손목",     usage_ratio: 70, avg_fatigue: 62, joint: "wrist" },
];

export const MOCK_DANGER_DISTRIBUTION: Record<string, DangerTypeItem[]> = {
  "전체": [
    { type: "낙상", count: 45, color: "#F4A8B0" },
    { type: "끼임", count: 32, color: "#F9C89A" },
    { type: "충돌", count: 28, color: "#A8C8F0" },
    { type: "화상", count: 15, color: "#B8E0C8" },
    { type: "기타", count: 10, color: "#C8B8E0" },
  ],
  "A": [
    { type: "낙상", count: 18, color: "#F4A8B0" },
    { type: "끼임", count: 12, color: "#F9C89A" },
    { type: "충돌", count: 8,  color: "#A8C8F0" },
    { type: "화상", count: 5,  color: "#B8E0C8" },
    { type: "기타", count: 3,  color: "#C8B8E0" },
  ],
  "B": [
    { type: "낙상", count: 15, color: "#F4A8B0" },
    { type: "끼임", count: 10, color: "#F9C89A" },
    { type: "충돌", count: 12, color: "#A8C8F0" },
    { type: "화상", count: 6,  color: "#B8E0C8" },
    { type: "기타", count: 4,  color: "#C8B8E0" },
  ],
  "C": [
    { type: "낙상", count: 12, color: "#F4A8B0" },
    { type: "끼임", count: 10, color: "#F9C89A" },
    { type: "충돌", count: 8,  color: "#A8C8F0" },
    { type: "화상", count: 4,  color: "#B8E0C8" },
    { type: "기타", count: 3,  color: "#C8B8E0" },
  ],
};

export const MOCK_POSTURE_PATTERNS: PosturePattern[] = [
  { joints: ["허리/몸통", "목"],        joints_keys: ["trunk", "neck"],              count: 145, ratio: 32.4, avg_reba: 9.2 },
  { joints: ["어깨/상완", "손목"],       joints_keys: ["upper_arms", "wrist"],        count: 98,  ratio: 21.9, avg_reba: 8.5 },
  { joints: ["허리/몸통", "다리"],       joints_keys: ["trunk", "legs"],              count: 76,  ratio: 17.0, avg_reba: 7.8 },
  { joints: ["목", "어깨/상완", "손목"], joints_keys: ["neck", "upper_arms", "wrist"], count: 64, ratio: 14.3, avg_reba: 10.1 },
  { joints: ["허리/몸통"],              joints_keys: ["trunk"],                       count: 52,  ratio: 11.6, avg_reba: 6.5 },
];

export const MOCK_WORKER_RANKING: WorkerRankItem[] = Array.from({ length: 10 }, (_, i) => ({
  worker_id:     i + 1,
  avg_reba:      11 - i * 0.8,
  danger_count:  25 - i * 2,
  avg_fatigue:   75 - i * 5,
  weak_joint:    ["목", "허리/몸통", "어깨/상완", "손목"][i % 4],
  weak_joint_key: ["neck", "trunk", "upper_arms", "wrist"][i % 4],
}));

export const MOCK_ALERTS: AnalysisAlert[] = Array.from({ length: 15 }, (_, i) => {
  const rebaScore = 8 + Math.floor(Math.random() * 4);
  const type = (["danger", "warning", "info"] as const)[i % 3];
  return {
    id:          i + 1,
    type,
    message:
      type === "danger"  ? `작업자 #${Math.floor(Math.random() * 10) + 1}의 위험 자세 감지 (REBA ${rebaScore}점)` :
      type === "warning" ? `구역 ${String.fromCharCode(65 + (i % 3))}에서 중간 위험도 감지` :
                           `작업자 피로도 높음 (${60 + Math.floor(Math.random() * 30)}%)`,
    timestamp:   new Date(Date.now() - Math.random() * 24 * 60 * 60 * 1000).toISOString(),
    camera_id:   `camera_${(i % 3) + 1}`,
    zone:        String.fromCharCode(65 + (i % 3)),
    worker_id:   Math.floor(Math.random() * 10) + 1,
    reba_score:  type === "danger" ? rebaScore : null,
    risk_level:  type === "danger" ? (rebaScore >= 11 ? "very_high" : rebaScore >= 8 ? "high" : "medium") : null,
    snapshot:    null,
  };
});

export const MOCK_INSIGHTS: InsightsData = {
  insights: [
    "최근 24시간 동안 총 10명의 작업자가 감지되었습니다. 평균 REBA 점수는 7.2점이며, 최대 11점이 기록되었습니다.",
    "구역 A의 평균 피로도가 62.5%로 가장 높습니다.",
    "관절 부하가 가장 높은 부위는 어깨/상완입니다 (평균 REBA 2.8점).",
    "위험/주의 알림이 총 23건 발생했습니다.",
  ],
  recommendations: [
    "어깨/상완 부위의 부담을 줄이기 위한 작업대 높이 조정 또는 보조 도구 사용을 권장합니다.",
    "구역 A 작업자의 교대 주기를 단축하거나 휴식 시간을 늘리세요.",
    "위험 자세가 빈번한 작업에 대해 작업 방법을 재검토하세요.",
  ],
};

export const MOCK_ZONES = ["전체", "A", "B", "C"];
