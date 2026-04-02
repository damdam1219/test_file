import { useState, useEffect } from "react";
import { authFetch } from "../api";
import { Video, PlusCircle } from "lucide-react";
import CameraCard from "../components/settings/device-settings/CameraCard";
import CameraModal from "../components/settings/device-settings/CameraModal";
import { EMPTY_FORM, buildRtspUrl } from "../components/settings/device-settings/types";
import type { Camera, Form, InputMode } from "../components/settings/device-settings/types";
import "../components/settings/device-settings/DeviceSettings.css";

export default function DeviceSettingsPage() {
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [cameraLoading, setCameraLoading] = useState(false);

  const [showAddModal, setShowAddModal] = useState(false);
  const [addForm, setAddForm] = useState<Form>({ ...EMPTY_FORM });
  const [addInputMode, setAddInputMode] = useState<InputMode>("simple");
  const [addLoading, setAddLoading] = useState(false);
  const [addMsg, setAddMsg] = useState("");

  const [editTarget, setEditTarget] = useState<Camera | null>(null);
  const [editForm, setEditForm] = useState<Form>({ ...EMPTY_FORM });
  const [editInputMode, setEditInputMode] = useState<InputMode>("simple");
  const [editLoading, setEditLoading] = useState(false);
  const [editMsg, setEditMsg] = useState("");

  const fetchCameras = async () => {
    setCameraLoading(true);
    try {
      const res = await authFetch("/cameras");
      if (res.ok) setCameras(await res.json());
    } catch (_) {}
    setCameraLoading(false);
  };

  useEffect(() => { fetchCameras(); }, []);

  // ── 활성/비활성 토글 ──
  const handleToggle = async (camera: Camera, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      const res = await authFetch(`/cameras/${camera.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: !camera.enabled }),
      });
      if (res.ok) await fetchCameras();
    } catch (_) {}
  };

  // ── 삭제 ──
  const handleDelete = async (camera: Camera, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!window.confirm(`'${camera.name}' 카메라를 삭제하시겠습니까?`)) return;
    try {
      const res = await authFetch(`/cameras/${camera.id}`, { method: "DELETE" });
      if (res.ok) await fetchCameras();
      else alert("카메라 삭제에 실패했습니다.");
    } catch (_) {}
  };

  // ── 추가 ──
  const openAddModal = () => {
    setAddForm({ ...EMPTY_FORM });
    setAddInputMode("simple");
    setAddMsg("");
    setShowAddModal(true);
  };

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!addForm.name.trim()) { setAddMsg("카메라 이름을 입력하세요."); return; }
    if (addInputMode === "simple" && !addForm.camera_ip.trim()) { setAddMsg("카메라 IP를 입력하세요."); return; }
    if (addInputMode === "rtsp" && !addForm.rtsp_url.trim()) { setAddMsg("RTSP URL을 입력하세요."); return; }

    setAddLoading(true);
    setAddMsg("");
    const rtsp = addInputMode === "simple" ? buildRtspUrl(addForm) : addForm.rtsp_url.trim();
    try {
      const res = await authFetch("/cameras", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: addForm.name.trim(),
          zone: addForm.zone.trim() || "",
          rtsp_url: rtsp,
          description: addForm.description.trim() || null,
        }),
      });
      if (res.ok) { await fetchCameras(); setShowAddModal(false); }
      else { const err = await res.json().catch(() => ({})); setAddMsg(`등록 실패: ${err.detail ?? res.status}`); }
    } catch (err: unknown) {
      setAddMsg(`오류: ${err instanceof Error ? err.message : "알 수 없는 오류"}`);
    }
    setAddLoading(false);
  };

  // ── 수정 ──
  const openEditModal = (camera: Camera, e: React.MouseEvent) => {
    e.stopPropagation();
    setEditTarget(camera);

    // 저장된 RTSP URL에서 IP/포트/사용자명 파싱
    // rtsp://username:password@ip:port/path 또는 rtsp://username@ip:port/path
    let parsedIp = "";
    let parsedPort = 554;
    let parsedUsername = "";
    try {
      const url = new URL(camera.rtsp_url);
      parsedIp = url.hostname;
      parsedPort = url.port ? Number(url.port) : 554;
      parsedUsername = url.username ? decodeURIComponent(url.username) : "";
    } catch (_) {}

    setEditForm({
      name: camera.name,
      zone: camera.zone,
      camera_ip: parsedIp,
      camera_port: parsedPort,
      camera_username: parsedUsername,
      camera_password: "",
      rtsp_url: camera.rtsp_url,
      description: camera.description ?? "",
    });
    setEditInputMode("simple");
    setEditMsg("");
  };

  const handleEditSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editTarget) return;
    if (!editForm.name.trim()) { setEditMsg("카메라 이름을 입력하세요."); return; }

    setEditLoading(true);
    setEditMsg("");
    const rtsp = editInputMode === "simple" ? buildRtspUrl(editForm) : editForm.rtsp_url.trim();
    try {
      const res = await authFetch(`/cameras/${editTarget.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: editForm.name.trim(),
          zone: editForm.zone.trim() || "",
          rtsp_url: rtsp || undefined,
          description: editForm.description.trim() || null,
        }),
      });
      if (res.ok) { await fetchCameras(); setEditTarget(null); }
      else { const err = await res.json().catch(() => ({})); setEditMsg(`수정 실패: ${err.detail ?? res.status}`); }
    } catch (err: unknown) {
      setEditMsg(`오류: ${err instanceof Error ? err.message : "알 수 없는 오류"}`);
    }
    setEditLoading(false);
  };

  return (
    <div className="device-page">
      <div className="device-page__header">
        <h1 className="device-page__title">장치 설정</h1>
      </div>

      <div className="device-section">
        <div className="device-section__header">
          <h2 className="device-section__label">카메라 목록</h2>
          <button className="device-btn device-btn--outline" onClick={openAddModal}>
            <PlusCircle size={15} /> 카메라 추가
          </button>
        </div>

        {cameraLoading ? (
          <p className="device-empty__text">불러오는 중...</p>
        ) : cameras.length === 0 ? (
          <div className="device-empty">
            <Video size={48} color="#333" />
            <p className="device-empty__text">등록된 카메라가 없습니다</p>
            <p className="device-empty__sub">카메라 추가 버튼으로 RTSP 카메라를 등록하세요</p>
          </div>
        ) : (
          <div className="device-camera-list">
            {cameras.map((camera) => (
              <CameraCard
                key={camera.id}
                camera={camera}
                onEdit={openEditModal}
                onToggle={handleToggle}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </div>

      {showAddModal && (
        <CameraModal
          mode="add"
          form={addForm}
          setForm={setAddForm}
          inputMode={addInputMode}
          setInputMode={setAddInputMode}
          loading={addLoading}
          msg={addMsg}
          onSubmit={handleAddSubmit}
          onClose={() => setShowAddModal(false)}
        />
      )}

      {editTarget && (
        <CameraModal
          mode="edit"
          form={editForm}
          setForm={setEditForm}
          inputMode={editInputMode}
          setInputMode={setEditInputMode}
          loading={editLoading}
          msg={editMsg}
          onSubmit={handleEditSubmit}
          onClose={() => setEditTarget(null)}
        />
      )}
    </div>
  );
}
