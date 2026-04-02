import { useState, useEffect, useCallback } from "react";
import DateRangePicker       from "../components/analysis/DateRangePicker";
import "../components/analysis/DateRangePicker.css";
import AnalysisStatCards    from "../components/analysis/AnalysisStatCards";
import AnalysisInsights     from "../components/analysis/AnalysisInsights";
import AnalysisAlertList    from "../components/analysis/AnalysisAlertList";
import AnalysisWorkerRanking from "../components/analysis/AnalysisWorkerRanking";
import AnalysisFatigueTrend from "../components/analysis/AnalysisFatigueTrend";
import AnalysisJointRadar   from "../components/analysis/AnalysisJointRadar";
import AnalysisDangerChart  from "../components/analysis/AnalysisDangerChart";
import AnalysisPosturePatterns from "../components/analysis/AnalysisPosturePatterns";
import type {
  AnalysisStats, FatigueTrendPoint,
  JointUsageItem, WorkerRankItem, AnalysisAlert, InsightsData,
  DangerTypeItem, PosturePattern,
} from "../components/analysis/types";
import { authFetch } from "../api";
import "./AnalysisPage.css";

type PeriodType = "1d" | "7d" | "30d" | "";

function getKSTToday(): string {
  const kst = new Date(Date.now() + 9 * 60 * 60 * 1000);
  return kst.toISOString().split("T")[0];
}

const EMPTY_STATS: AnalysisStats   = { danger_count: 0, avg_fatigue: 0, avg_reba: 0, alert_count: 0 };
const EMPTY_INSIGHTS: InsightsData = { insights: [], recommendations: [] };

export default function AnalysisPage() {
  const today = getKSTToday();

  const [periodType, setPeriodType] = useState<PeriodType>("1d");
  const [startDate,  setStartDate]  = useState(today);
  const [endDate,    setEndDate]    = useState(today);
  const [loading,    setLoading]    = useState(false);

  const [stats,        setStats]        = useState<AnalysisStats>(EMPTY_STATS);
  const [fatigueTrend, setFatigueTrend] = useState<FatigueTrendPoint[]>([]);
  const [alerts,       setAlerts]       = useState<AnalysisAlert[]>([]);
  const [workers,      setWorkers]      = useState<WorkerRankItem[]>([]);
  const [joints,       setJoints]       = useState<JointUsageItem[]>([]);
  const [insights,     setInsights]     = useState<InsightsData>(EMPTY_INSIGHTS);
  const [dangerDist,   setDangerDist]   = useState<Record<string, DangerTypeItem[]>>({});
  const [patterns,     setPatterns]     = useState<PosturePattern[]>([]);
  const [zones,        setZones]        = useState<string[]>(["전체"]);
  const [selectedZone, setSelectedZone] = useState("전체");

  const fetchAll = useCallback(async (start: string, end: string) => {
    setLoading(true);
    const q = `?start=${start}&end=${end}`;
    try {
      const [sRes, tRes, aRes, wRes, jRes, dRes, pRes, cRes] = await Promise.all([
        authFetch(`/analysis/summary${q}`),
        authFetch(`/analysis/fatigue-trend${q}`),
        authFetch(`/analysis/alerts${q}`),
        authFetch(`/analysis/worker-ranking${q}`),
        authFetch(`/analysis/joint-usage${q}`),
        authFetch(`/analysis/danger-distribution${q}`),
        authFetch(`/analysis/posture-patterns${q}`),
        authFetch(`/cameras`),
      ]);
      if (sRes.ok) setStats(await sRes.json());
      if (tRes.ok) setFatigueTrend(await tRes.json());
      if (aRes.ok) setAlerts(await aRes.json());
      if (wRes.ok) setWorkers(await wRes.json());
      if (jRes.ok) setJoints(await jRes.json());
      if (dRes.ok) setDangerDist(await dRes.json());
      if (pRes.ok) setPatterns(await pRes.json());
      if (cRes.ok) {
        const cameras: { zone: string }[] = await cRes.json();
        const uniqueZones = ["전체", ...Array.from(new Set(cameras.map(c => c.zone).filter(Boolean)))];
        setZones(uniqueZones);
      }
    } catch (_) {
      // API 실패 시 빈 상태 유지
    }
    setLoading(false);
  }, []);

  useEffect(() => { fetchAll(startDate, endDate); }, [startDate, endDate, fetchAll]);

  // dangerDist가 갱신됐을 때 selectedZone이 없으면 "전체"로 리셋
  useEffect(() => {
    if (Object.keys(dangerDist).length > 0 && !(selectedZone in dangerDist)) {
      setSelectedZone("전체");
    }
  }, [dangerDist]);

  // stats 기반 인사이트 자동 생성
  useEffect(() => {
    if (stats.danger_count > 0 || stats.alert_count > 0) {
      setInsights({
        insights: [
          `선택 기간 동안 총 위험 자세 ${stats.danger_count}건이 감지되었습니다. 평균 REBA 점수는 ${stats.avg_reba.toFixed(1)}점입니다.`,
          `평균 피로도는 ${stats.avg_fatigue.toFixed(1)}%입니다.`,
          `위험/주의 알림이 총 ${stats.alert_count}건 발생했습니다.`,
        ],
        recommendations: [
          "피로도가 높은 부위에 대한 스트레칭 및 휴식 시간을 늘리세요.",
          "위험 자세가 빈번한 작업에 대해 작업 방법을 재검토하세요.",
          "고위험 작업자의 교대 주기 단축을 고려하세요.",
        ],
      });
    } else {
      setInsights(EMPTY_INSIGHTS);
    }
  }, [stats]);

  const handlePeriodChange = (type: PeriodType) => {
    setPeriodType(type);
    const kst = new Date(Date.now() + 9 * 60 * 60 * 1000);
    if (type === "1d") {
      const d = kst.toISOString().split("T")[0];
      setStartDate(d); setEndDate(d);
    } else if (type === "7d") {
      const day  = kst.getUTCDay();
      const diff = day === 0 ? -6 : 1 - day;
      const mon  = new Date(kst); mon.setUTCDate(kst.getUTCDate() + diff);
      const sun  = new Date(mon); sun.setUTCDate(mon.getUTCDate() + 6);
      setStartDate(mon.toISOString().split("T")[0]);
      setEndDate(sun.toISOString().split("T")[0]);
    } else if (type === "30d") {
      const y = kst.getUTCFullYear(), m = kst.getUTCMonth();
      const last = new Date(Date.UTC(y, m + 1, 0));
      setStartDate(`${y}-${String(m + 1).padStart(2, "0")}-01`);
      setEndDate(last.toISOString().split("T")[0]);
    }
  };

  return (
    <div className="analysis-page">
      <div className="analysis-page__inner">

        {/* ── 헤더 (중앙 정렬) ── */}
        <div className="analysis-page__header">
          <h1 className="analysis-page__title">분석 대시보드</h1>
          <div className="analysis-page__controls">
            <div className="analysis-tab-group">
              {(["1d", "7d", "30d"] as PeriodType[]).map(t => (
                <button
                  key={t}
                  className={`analysis-tab${periodType === t ? " analysis-tab--active" : ""}`}
                  onClick={() => handlePeriodChange(t)}
                >
                  {t === "1d" ? "오늘" : t === "7d" ? "주간" : "월간"}
                </button>
              ))}
            </div>
            <DateRangePicker
              startDate={startDate}
              endDate={endDate}
              onChange={(s, e) => { setStartDate(s); setEndDate(e); setPeriodType(""); }}
            />
            {loading && <span style={{ color: "#888", fontSize: "0.75rem" }}>로딩 중...</span>}
          </div>
        </div>

        {/* ── 1행: 통계 카드 6개 가로 ── */}
        <AnalysisStatCards stats={stats} />

        {/* ── 2행: 인사이트 전체 폭 ── */}
        <AnalysisInsights insights={insights} />

        {/* ── 3행: 구역별 위험 분포 + 위험 행동 알림 ── */}
        <div className="analysis-grid">
          <AnalysisDangerChart
            data={dangerDist}
            zones={zones}
            selectedZone={selectedZone}
            onZoneChange={setSelectedZone}
          />
          <AnalysisAlertList alerts={alerts} />
        </div>

        {/* ── 4행: 위험 자세 패턴 TOP5 + 작업자 랭킹 TOP10 ── */}
        <div className="analysis-grid">
          <AnalysisPosturePatterns patterns={patterns} />
          <AnalysisWorkerRanking workers={workers} />
        </div>

        {/* ── 5행: 시간대별 피로도 + 관절 레이더 ── */}
        <div className="analysis-grid">
          <AnalysisFatigueTrend data={fatigueTrend} />
          <AnalysisJointRadar joints={joints} />
        </div>

      </div>
    </div>
  );
}
