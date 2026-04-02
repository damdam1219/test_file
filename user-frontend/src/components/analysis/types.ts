export interface AnalysisStats {
  danger_count: number;
  avg_fatigue:  number;
  avg_reba:     number;
  alert_count:  number;
}

export interface FatigueTrendPoint {
  time:    string;
  fatigue: number;
}

export interface JointUsageItem {
  label:       string;
  usage_ratio: number;
  avg_fatigue: number;
  joint:       string;
}

export interface WorkerRankItem {
  rank:          number;
  worker_id:     number;
  avg_reba:      number;
  danger_count:  number;
  avg_fatigue:   number;
  weak_joint:    string;
  weak_joint_key: string;
}

export interface AnalysisAlert {
  id:           number;
  type:         "danger" | "warning" | "info";
  alert_type?:  string;
  message:      string;
  timestamp:    string;
  camera_id:    number | string;
  camera_name?: string;
  camera_zone?: string;
  track_id?:    number;
  worker_id?:   number;
  zone?:        string;
  reba_score?:  number | null;
  risk_level?:  string | null;
  snapshot?:    string | null;
  has_snapshot?: boolean;
}

export interface InsightsData {
  insights:        string[];
  recommendations: string[];
}

export interface DangerTypeItem {
  type:  string;
  count: number;
  color: string;
}

export interface PosturePattern {
  joints:      string[];
  joints_keys: string[];
  count:       number;
  ratio:       number;
  avg_reba:    number;
}

export const COLORS = {
  primary: "#8CABD4",
  danger:  "#D96B78",
  warning: "#D4885A",
  safe:    "#5BB89A",
  purple:  "#8B5CF6",
  cyan:    "#06B6D4",
};

export const BODY_PART_COLORS: Record<string, string> = {
  neck:       "#3B82F6",
  trunk:      "#D96B78",
  legs:       "#5BB89A",
  upper_arms: "#8B5CF6",
  lower_arms: "#06B6D4",
  wrist:      "#D4885A",
};

export const RISK_COLORS = {
  negligible: "#5BB89A",
  low:        "#6BC5A8",
  medium:     "#D4885A",
  high:       "#D96B78",
  very_high:  "#C74B5A",
};

export function getRebaColor(score: number): string {
  if (score >= 11) return RISK_COLORS.very_high;
  if (score >= 8)  return RISK_COLORS.high;
  if (score >= 4)  return RISK_COLORS.medium;
  if (score >= 2)  return RISK_COLORS.low;
  return RISK_COLORS.negligible;
}
