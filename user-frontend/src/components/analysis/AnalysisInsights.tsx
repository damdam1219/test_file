import { Lightbulb } from "lucide-react";
import type { InsightsData } from "./types";

interface Props {
  insights: InsightsData;
}

export default function AnalysisInsights({ insights }: Props) {
  const hasData = insights.insights.length > 0 || insights.recommendations.length > 0;

  return (
    <div className="analysis-insights">
      <div className="analysis-insights__title">
        <Lightbulb size={16} />
        오늘의 인사이트
      </div>
      {hasData ? (
        <ul className="analysis-insights__list">
          {insights.insights.map((text, i) => (
            <li key={`i-${i}`} className="analysis-insights__item">{text}</li>
          ))}
          {insights.recommendations.map((text, i) => (
            <li key={`r-${i}`} className="analysis-insights__item analysis-insights__item--rec">
              💡 {text}
            </li>
          ))}
        </ul>
      ) : (
        <p className="analysis-empty">인사이트를 생성할 데이터가 부족합니다</p>
      )}
    </div>
  );
}
