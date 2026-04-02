import { useState } from "react";
import {
  ChevronUp, ChevronDown, ChevronLeft, ChevronRight,
  ZoomIn, ZoomOut, Home, X,
} from "lucide-react";
import { usePTZControl, PTZActions, type PTZAction } from "../../hooks/usePTZControl";
import "./PTZModal.css";

interface Props {
  cameraId: number | string | null;
  cameraName: string;
  onClose: () => void;
}

export default function PTZModal({ cameraId, cameraName, onClose }: Props) {
  const {
    isMoving,
    currentAction,
    speed,
    startMove,
    stopMove,
    zoomIn,
    zoomOut,
    goToPreset,
    setSpeed,
  } = usePTZControl(cameraId);

  const [localSpeed, setLocalSpeed] = useState(speed.pan);

  const handleMouseDown = (action: PTZAction) => () => startMove(action);
  const handleMouseUp = () => stopMove();
  const handleMouseLeave = () => { if (isMoving) stopMove(); };

  const handleSpeedChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = parseInt(e.target.value);
    setLocalSpeed(value);
    setSpeed(value, value, value);
  };

  return (
    <div className="ptz-overlay" onClick={onClose}>
      <div className="ptz-modal" onClick={e => e.stopPropagation()}>

        <div className="ptz-modal__body">
          {/* 방향 + 줌 */}
          <div className="ptz-modal__controls">

            {/* 방향 제어 */}
            <div className="ptz-section">
              <div className="ptz-section__title">방향 제어</div>
              <div className="ptz-direction-grid">
                {/* 좌상 */}
                <button
                  className={`ptz-dir-btn${currentAction === PTZActions.LEFTUP ? " ptz-dir-btn--active" : ""}`}
                  onMouseDown={handleMouseDown(PTZActions.LEFTUP)}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseLeave}
                  title="좌상"
                />
                {/* 상 */}
                <button
                  className={`ptz-dir-btn${currentAction === PTZActions.UP ? " ptz-dir-btn--active" : ""}`}
                  onMouseDown={handleMouseDown(PTZActions.UP)}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseLeave}
                  title="위 (↑)"
                >
                  <ChevronUp size={18} />
                </button>
                {/* 우상 */}
                <button
                  className={`ptz-dir-btn${currentAction === PTZActions.RIGHTUP ? " ptz-dir-btn--active" : ""}`}
                  onMouseDown={handleMouseDown(PTZActions.RIGHTUP)}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseLeave}
                  title="우상"
                />
                {/* 좌 */}
                <button
                  className={`ptz-dir-btn${currentAction === PTZActions.LEFT ? " ptz-dir-btn--active" : ""}`}
                  onMouseDown={handleMouseDown(PTZActions.LEFT)}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseLeave}
                  title="좌 (←)"
                >
                  <ChevronLeft size={18} />
                </button>
                {/* 홈 */}
                <button
                  className="ptz-home-btn"
                  onClick={() => goToPreset(1)}
                  title="홈 위치"
                >
                  <Home size={14} />
                </button>
                {/* 우 */}
                <button
                  className={`ptz-dir-btn${currentAction === PTZActions.RIGHT ? " ptz-dir-btn--active" : ""}`}
                  onMouseDown={handleMouseDown(PTZActions.RIGHT)}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseLeave}
                  title="우 (→)"
                >
                  <ChevronRight size={18} />
                </button>
                {/* 좌하 */}
                <button
                  className={`ptz-dir-btn${currentAction === PTZActions.LEFTDOWN ? " ptz-dir-btn--active" : ""}`}
                  onMouseDown={handleMouseDown(PTZActions.LEFTDOWN)}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseLeave}
                  title="좌하"
                />
                {/* 하 */}
                <button
                  className={`ptz-dir-btn${currentAction === PTZActions.DOWN ? " ptz-dir-btn--active" : ""}`}
                  onMouseDown={handleMouseDown(PTZActions.DOWN)}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseLeave}
                  title="아래 (↓)"
                >
                  <ChevronDown size={18} />
                </button>
                {/* 우하 */}
                <button
                  className={`ptz-dir-btn${currentAction === PTZActions.RIGHTDOWN ? " ptz-dir-btn--active" : ""}`}
                  onMouseDown={handleMouseDown(PTZActions.RIGHTDOWN)}
                  onMouseUp={handleMouseUp}
                  onMouseLeave={handleMouseLeave}
                  title="우하"
                />
              </div>
            </div>

            {/* 줌 제어 */}
            <div className="ptz-section">
              <div className="ptz-section__title">줌</div>
              <div className="ptz-zoom-control">
                <button className="ptz-zoom-btn" onMouseDown={zoomOut} onMouseUp={handleMouseUp} title="줌 아웃 (-)">
                  <ZoomOut size={18} />
                </button>
                <span className="ptz-zoom-label">ZOOM</span>
                <button className="ptz-zoom-btn" onMouseDown={zoomIn} onMouseUp={handleMouseUp} title="줌 인 (+)">
                  <ZoomIn size={18} />
                </button>
              </div>
            </div>
          </div>

          {/* 프리셋 */}
          <div className="ptz-section">
            <div className="ptz-section__title">프리셋</div>
            <div className="ptz-preset-row">
              {[1, 2, 3, 4, 5].map(n => (
                <button
                  key={n}
                  className="ptz-preset-btn"
                  onClick={() => goToPreset(n)}
                  title={`프리셋 ${n}`}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>

          {/* 속도 */}
          <div className="ptz-section">
            <div className="ptz-section__title">속도</div>
            <div className="ptz-speed-control">
              <span className="ptz-speed-label">{localSpeed}%</span>
              <input
                type="range"
                min="10"
                max="100"
                value={localSpeed}
                onChange={handleSpeedChange}
                className="ptz-speed-slider"
              />
            </div>
          </div>

          <div className="ptz-footer">
            <span className="ptz-hint">방향키: 이동 &nbsp;|&nbsp; +/-: 줌</span>
          </div>
        </div>
      </div>
    </div>
  );
}
