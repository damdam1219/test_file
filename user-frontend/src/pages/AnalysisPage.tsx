import { useState } from "react";
import DateRangePicker         from "../components/analysis/DateRangePicker";
import "../components/analysis/DateRangePicker.css";
import AnalysisStatCards      from "../components/analysis/AnalysisStatCards";
import AnalysisInsights        from "../components/analysis/AnalysisInsights";
import AnalysisDangerChart     from "../components/analysis/AnalysisDangerChart";
import AnalysisAlertList       from "../components/analysis/AnalysisAlertList";
import AnalysisPosturePatterns from "../components/analysis/AnalysisPosturePatterns";
import AnalysisWorkerRanking   from "../components/analysis/AnalysisWorkerRanking";
import AnalysisFatigueTrend    from "../components/analysis/AnalysisFatigueTrend";
import AnalysisJointRadar      from "../components/analysis/AnalysisJointRadar";
import {
  MOCK_STATS, MOCK_ENVIRONMENT, MOCK_FATIGUE_TREND,
  MOCK_JOINT_USAGE, MOCK_DANGER_DISTRIBUTION, MOCK_POSTURE_PATTERNS,
  MOCK_WORKER_RANKING, MOCK_ALERTS, MOCK_INSIGHTS, MOCK_ZONES,
} from "../components/analysis/mockData";
import "./AnalysisPage.css";

type PeriodType = "1d" | "7d" | "30d" | "";

function getKSTToday(): string {
  const kst = new Date(Date.now() + 9 * 60 * 60 * 1000);
  return kst.toISOString().split("T")[0];
}

export default function AnalysisPage() {
  const today = getKSTToday();

  const [periodType,        setPeriodType]        = useState<PeriodType>("1d");
  const [startDate,         setStartDate]         = useState(today);
  const [endDate,           setEndDate]           = useState(today);
  const [selectedDangerZone,  setSelectedDangerZone]  = useState("전체");
  const [selectedFatigueZone, setSelectedFatigueZone] = useState("전체");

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

        {/* 헤더 */}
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
          </div>
        </div>

        {/* 1. 통계 카드 + 인사이트 */}
        <div className="analysis-top-section">
          <AnalysisStatCards stats={MOCK_STATS} environment={MOCK_ENVIRONMENT} />
          <AnalysisInsights insights={MOCK_INSIGHTS} />
        </div>

        {/* 2. 위험 행동 분포 + 알림 조회 */}
        <div className="analysis-grid">
          <AnalysisDangerChart
            data={MOCK_DANGER_DISTRIBUTION}
            zones={MOCK_ZONES}
            selectedZone={selectedDangerZone}
            onZoneChange={setSelectedDangerZone}
          />
          <AnalysisAlertList alerts={MOCK_ALERTS} />
        </div>

        {/* 3. 위험 자세 패턴 + 작업자 랭킹 */}
        <div className="analysis-grid">
          <AnalysisPosturePatterns patterns={MOCK_POSTURE_PATTERNS} />
          <AnalysisWorkerRanking   workers={MOCK_WORKER_RANKING} />
        </div>

        {/* 4. 피로도 추이 + 관절 레이더 */}
        <div className="analysis-grid">
          <AnalysisFatigueTrend
            data={MOCK_FATIGUE_TREND}
            zones={MOCK_ZONES}
            selectedZone={selectedFatigueZone}
            onZoneChange={setSelectedFatigueZone}
          />
          <AnalysisJointRadar joints={MOCK_JOINT_USAGE} />
        </div>

      </div>
    </div>
  );
}
