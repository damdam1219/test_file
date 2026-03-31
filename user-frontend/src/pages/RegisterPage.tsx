import { useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Eye, EyeOff, CheckCircle, XCircle, Loader } from "lucide-react";
import Header from "../components/layout/Header";
import "./RegisterPage.css";

export default function RegisterPage() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showPasswordConfirm, setShowPasswordConfirm] = useState(false);
  const [usernameStatus, setUsernameStatus] = useState<null | "checking" | "available" | "taken">(null);

  const [formData, setFormData] = useState({
    username: "",
    full_name: "",
    email: "",
    password: "",
    passwordConfirm: "",
  });


  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    setError("");
    setSuccess("");
    if (name === "username") setUsernameStatus(null);
  };

  const checkUsername = useCallback(async () => {
    const username = formData.username.trim();
    if (username.length < 3) {
      setError("ID는 3자 이상이어야 합니다.");
      return;
    }
    setUsernameStatus("checking");
    try {
      const res = await fetch(`/auth/check-username?username=${encodeURIComponent(username)}`);
      const data = await res.json();
      setUsernameStatus(data.available ? "available" : "taken");
    } catch {
      setUsernameStatus(null);
      setError("중복 확인 중 오류가 발생했습니다.");
    }
  }, [formData.username]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");

    if (usernameStatus !== "available") {
      setError("ID 중복 확인을 완료해주세요.");
      return;
    }
    if (formData.password !== formData.passwordConfirm) {
      setError("비밀번호가 일치하지 않습니다.");
      return;
    }

    setLoading(true);
    try {
      const { passwordConfirm, ...payload } = formData;
      const res = await fetch("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const text = await res.text();
      const data = text ? JSON.parse(text) : {};
      if (!res.ok) {
        if (Array.isArray(data.detail)) throw new Error(data.detail.map((e: { msg?: string }) => e.msg).join(", "));
        throw new Error(data.detail || "회원가입에 실패했습니다");
      }
      setSuccess("회원가입이 완료되었습니다! 로그인 페이지로 이동합니다...");
      setTimeout(() => navigate("/login"), 2000);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "서버 오류가 발생했습니다");
    } finally {
      setLoading(false);
    }
  };

  const passwordMatch = formData.passwordConfirm && formData.password === formData.passwordConfirm;
  const passwordMismatch = formData.passwordConfirm && formData.password !== formData.passwordConfirm;

  return (
    <div className="register-page">
      <Header variant="auth" />

      <main className="register-main">
        <div className="register-box">
          <h2 className="register-box__title">회원가입</h2>
          <p className="register-box__subtitle">새 계정을 만들어 시스템을 이용하세요</p>

          {error && <div className="register-error">{error}</div>}
          {success && <div className="register-success">{success}</div>}

          <form className="register-form" onSubmit={handleSubmit}>

            {/* ID */}
            <div className="register-form__group">
              <label className="register-form__label">ID *</label>
              <div className="register-form__username-row">
                <input
                  type="text"
                  name="username"
                  value={formData.username}
                  onChange={handleChange}
                  placeholder="ID를 입력하세요 (3자 이상)"
                  required
                  minLength={3}
                  maxLength={50}
                  autoComplete="username"
                  className="register-form__input"
                />
                <button
                  type="button"
                  onClick={checkUsername}
                  disabled={usernameStatus === "checking" || formData.username.length < 3}
                  className="register-form__check-btn"
                >
                  {usernameStatus === "checking" ? (
                    <Loader size={14} className="register-spin" />
                  ) : "중복 확인"}
                </button>
              </div>
              {usernameStatus === "available" && (
                <span className="register-form__status register-form__status--ok">
                  <CheckCircle size={14} /> 사용 가능한 ID입니다
                </span>
              )}
              {usernameStatus === "taken" && (
                <span className="register-form__status register-form__status--err">
                  <XCircle size={14} /> 이미 사용 중인 ID입니다
                </span>
              )}
            </div>

            {/* 이름 */}
            <div className="register-form__group">
              <label className="register-form__label">이름</label>
              <input
                type="text"
                name="full_name"
                value={formData.full_name}
                onChange={handleChange}
                placeholder="실제 이름을 입력하세요"
                maxLength={100}
                autoComplete="name"
                className="register-form__input"
              />
            </div>

            {/* 이메일 */}
            <div className="register-form__group">
              <label className="register-form__label">이메일 *</label>
              <input
                type="email"
                name="email"
                value={formData.email}
                onChange={handleChange}
                placeholder="이메일을 입력하세요"
                required
                autoComplete="email"
                className="register-form__input"
              />
            </div>

            {/* 비밀번호 */}
            <div className="register-form__group">
              <label className="register-form__label">비밀번호 *</label>
              <div className="register-form__password-wrap">
                <input
                  type={showPassword ? "text" : "password"}
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  placeholder="비밀번호를 입력하세요 (4자 이상)"
                  required
                  minLength={4}
                  maxLength={72}
                  autoComplete="new-password"
                  className="register-form__input"
                />
                <button
                  type="button"
                  className="register-form__password-toggle"
                  onClick={() => setShowPassword((v) => !v)}
                  tabIndex={-1}
                >
                  {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
                </button>
              </div>
            </div>

            {/* 비밀번호 확인 */}
            <div className="register-form__group">
              <label className="register-form__label">비밀번호 확인 *</label>
              <div className="register-form__password-wrap">
                <input
                  type={showPasswordConfirm ? "text" : "password"}
                  name="passwordConfirm"
                  value={formData.passwordConfirm}
                  onChange={handleChange}
                  placeholder="비밀번호를 다시 입력하세요"
                  required
                  autoComplete="new-password"
                  className={`register-form__input ${passwordMismatch ? "register-form__input--err" : ""} ${passwordMatch ? "register-form__input--ok" : ""}`}
                />
                <button
                  type="button"
                  className="register-form__password-toggle"
                  onClick={() => setShowPasswordConfirm((v) => !v)}
                  tabIndex={-1}
                >
                  {showPasswordConfirm ? <EyeOff size={20} /> : <Eye size={20} />}
                </button>
              </div>
              {passwordMismatch && (
                <span className="register-form__status register-form__status--err">
                  <XCircle size={14} /> 비밀번호가 일치하지 않습니다
                </span>
              )}
              {passwordMatch && (
                <span className="register-form__status register-form__status--ok">
                  <CheckCircle size={14} /> 비밀번호가 일치합니다
                </span>
              )}
            </div>

            <button type="submit" disabled={loading} className="register-form__submit">
              {loading ? "가입 처리 중..." : "회원가입"}
            </button>
          </form>

          <div className="register-box__login">
            이미 계정이 있으신가요?
            <span onClick={() => navigate("/login")} className="register-box__login-link">
              로그인하기
            </span>
          </div>
        </div>
      </main>

      <footer className="register-footer">© 2025 AI Industrial Safety System. All rights reserved.</footer>
    </div>
  );
}
