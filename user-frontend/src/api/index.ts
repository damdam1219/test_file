export const API_BASE = "http://localhost:7001";
export const WS_BASE  = "ws://localhost:7001";

// 하드코딩된 테스트 카메라 (추후 DB 연동으로 교체)
export const TEST_CAMERAS = [
  { id: "test-camera-1", name: "테스트 카메라", location: "조립라인 - A동", active: true },
  { id: "test-camera-2", name: "조립라인",      location: "조립라인 - B동", active: false },
];
