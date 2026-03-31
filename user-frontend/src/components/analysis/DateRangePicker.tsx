import { useState, useRef, useEffect } from "react";
import { ChevronUp, ChevronDown, CalendarDays, X } from "lucide-react";

interface Props {
  startDate: string; // "YYYY-MM-DD"
  endDate: string;
  onChange: (start: string, end: string) => void;
}

const WEEK_DAYS = ["일", "월", "화", "수", "목", "금", "토"];

function toStr(y: number, m: number, d: number): string {
  return `${y}-${String(m + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}

function parseDate(str: string): [number, number, number] {
  const [y, m, d] = str.split("-").map(Number);
  return [y, m - 1, d];
}

function formatDisplay(str: string): string {
  const [y, m, d] = str.split("-");
  return `${y}-${m}-${d}`;
}

export default function DateRangePicker({ startDate, endDate, onChange }: Props) {
  const [open, setOpen] = useState(false);
  // 달력에 표시중인 연/월 (startDate 기준으로 초기화)
  const [viewYear, setViewYear]   = useState(() => parseDate(startDate)[0]);
  const [viewMonth, setViewMonth] = useState(() => parseDate(startDate)[1]);
  // 선택 단계: "start" → 시작일 선택 중, "end" → 종료일 선택 중
  const [step, setStep] = useState<"start" | "end">("start");
  // hover 중인 날짜 (범위 프리뷰용)
  const [hoverDate, setHoverDate] = useState<string | null>(null);

  const ref = useRef<HTMLDivElement>(null);

  // 외부 클릭 시 닫기
  useEffect(() => {
    if (!open) return;
    const handler = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
        setStep("start");
        setHoverDate(null);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [open]);

  // 달력 오픈 시 현재 startDate 기준으로 뷰 초기화
  const handleOpen = () => {
    const [y, m] = parseDate(startDate);
    setViewYear(y);
    setViewMonth(m);
    setStep("start");
    setHoverDate(null);
    setOpen(true);
  };

  const prevMonth = () => {
    if (viewMonth === 0) { setViewYear(y => y - 1); setViewMonth(11); }
    else setViewMonth(m => m - 1);
  };

  const nextMonth = () => {
    if (viewMonth === 11) { setViewYear(y => y + 1); setViewMonth(0); }
    else setViewMonth(m => m + 1);
  };

  const handleDayClick = (dateStr: string) => {
    if (step === "start") {
      onChange(dateStr, dateStr);
      setStep("end");
    } else {
      // 종료일이 시작일보다 이전이면 swap
      if (dateStr < startDate) {
        onChange(dateStr, startDate);
      } else {
        onChange(startDate, dateStr);
      }
      setOpen(false);
      setStep("start");
      setHoverDate(null);
    }
  };

  const handleToday = () => {
    const kst = new Date(Date.now() + 9 * 60 * 60 * 1000);
    const today = kst.toISOString().split("T")[0];
    onChange(today, today);
    setOpen(false);
    setStep("start");
    setHoverDate(null);
  };

  const handleClear = () => {
    const kst = new Date(Date.now() + 9 * 60 * 60 * 1000);
    const today = kst.toISOString().split("T")[0];
    onChange(today, today);
    setStep("start");
    setHoverDate(null);
  };

  // 달력 날짜 배열 생성
  const getDays = () => {
    const firstDay = new Date(viewYear, viewMonth, 1).getDay(); // 0=일
    const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
    const prevDays = new Date(viewYear, viewMonth, 0).getDate();

    const days: { dateStr: string | null; day: number; current: boolean }[] = [];

    // 이전 달 빈 칸
    for (let i = firstDay - 1; i >= 0; i--) {
      days.push({ dateStr: null, day: prevDays - i, current: false });
    }
    // 이번 달
    for (let d = 1; d <= daysInMonth; d++) {
      days.push({ dateStr: toStr(viewYear, viewMonth, d), day: d, current: true });
    }
    // 다음 달 빈 칸
    const remaining = 42 - days.length;
    for (let d = 1; d <= remaining; d++) {
      days.push({ dateStr: null, day: d, current: false });
    }
    return days;
  };

  const getPreviewEnd = () => {
    if (step === "end" && hoverDate) {
      return hoverDate < startDate ? startDate : hoverDate;
    }
    return endDate;
  };

  const getPreviewStart = () => {
    if (step === "end" && hoverDate && hoverDate < startDate) {
      return hoverDate;
    }
    return startDate;
  };

  const isInRange = (dateStr: string) => {
    const s = getPreviewStart();
    const e = getPreviewEnd();
    return dateStr > s && dateStr < e;
  };

  const isStart = (dateStr: string) => dateStr === getPreviewStart();
  const isEnd   = (dateStr: string) => dateStr === getPreviewEnd();

  const days = getDays();
  const monthNames = ["1월", "2월", "3월", "4월", "5월", "6월",
                      "7월", "8월", "9월", "10월", "11월", "12월"];

  return (
    <div className="drp" ref={ref}>
      {/* 트리거 버튼 */}
      <button className="drp__trigger" onClick={handleOpen}>
        <CalendarDays size={14} />
        <span>{formatDisplay(startDate)}</span>
        <span className="drp__trigger-sep">~</span>
        <span>{formatDisplay(endDate)}</span>
      </button>

      {/* 달력 드롭다운 */}
      {open && (
        <div className="drp__dropdown">
          {/* 달력 헤더 */}
          <div className="drp__cal-header">
            <span className="drp__cal-title">
              {viewYear}년 {monthNames[viewMonth]}
              <span className="drp__step-hint">
                {step === "start" ? " — 시작일 선택" : " — 종료일 선택"}
              </span>
            </span>
            <div className="drp__cal-nav">
              <button onClick={prevMonth}><ChevronUp size={14} /></button>
              <button onClick={nextMonth}><ChevronDown size={14} /></button>
            </div>
          </div>

          {/* 요일 헤더 */}
          <div className="drp__week-row">
            {WEEK_DAYS.map((w, i) => (
              <span key={i} className={`drp__week-day${i === 0 ? " drp__week-day--sun" : i === 6 ? " drp__week-day--sat" : ""}`}>
                {w}
              </span>
            ))}
          </div>

          {/* 날짜 그리드 */}
          <div className="drp__day-grid">
            {days.map((d, i) => {
              if (!d.dateStr || !d.current) {
                return <span key={i} className="drp__day drp__day--other">{d.day}</span>;
              }
              const start  = isStart(d.dateStr);
              const end    = isEnd(d.dateStr);
              const inRange = isInRange(d.dateStr);
              const isSun  = i % 7 === 0;
              const isSat  = i % 7 === 6;

              return (
                <button
                  key={i}
                  className={[
                    "drp__day",
                    start    ? "drp__day--start"    : "",
                    end      ? "drp__day--end"      : "",
                    inRange  ? "drp__day--in-range" : "",
                    isSun    ? "drp__day--sun"      : "",
                    isSat    ? "drp__day--sat"      : "",
                  ].filter(Boolean).join(" ")}
                  onClick={() => handleDayClick(d.dateStr!)}
                  onMouseEnter={() => step === "end" && setHoverDate(d.dateStr)}
                  onMouseLeave={() => step === "end" && setHoverDate(null)}
                >
                  {d.day}
                </button>
              );
            })}
          </div>

          {/* 푸터 */}
          <div className="drp__footer">
            <button className="drp__footer-btn" onClick={handleClear}>
              <X size={12} /> 삭제
            </button>
            <button className="drp__footer-btn drp__footer-btn--today" onClick={handleToday}>
              오늘
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
