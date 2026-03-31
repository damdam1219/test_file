import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Eye, EyeOff } from "lucide-react";
import Header from "../components/layout/Header";
import "./LoginPage.css";

interface Props {
  onLoginSuccess: (user: object) => void;
}

export default function LoginPage({ onLoginSuccess }: Props) {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [formData, setFormData] = useState({ username: "", password: "", remember: false });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setFormData((prev) => ({ ...prev, [name]: type === "checkbox" ? checked : value }));
    setError("");
  };

  const handleSubmit = async (e: React.SyntheticEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: formData.username, password: formData.password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "로그인에 실패했습니다");
      sessionStorage.setItem("access_token", data.access_token);
      sessionStorage.setItem("user", JSON.stringify(data.user));
      onLoginSuccess(data.user);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "서버 오류가 발생했습니다");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <Header variant="auth" />

      <main className="login-main">
        <div className="login-box">
          <div className="login-box__logo-section">
            <img src="/logo.png" alt="Logo" className="login-box__big-logo" />
            <h2 className="login-box__title">AI INDUSTRIAL SAFETY SYSTEM</h2>
            <p className="login-box__subtitle">산업 안전 모니터링 시스템</p>
          </div>

          {error && <div className="login-error">{error}</div>}

          <form className="login-form" onSubmit={handleSubmit}>
            <div className="login-form__group">
              <label className="login-form__label">ID</label>
              <input
                type="text"
                name="username"
                value={formData.username}
                onChange={handleChange}
                placeholder="아이디를 입력하세요"
                required
                autoComplete="username"
                className="login-form__input"
              />
            </div>

            <div className="login-form__group">
              <label className="login-form__label">PASSWORD</label>
              <div className="login-form__password-wrap">
                <input
                  type={showPassword ? "text" : "password"}
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  placeholder="비밀번호를 입력하세요"
                  required
                  autoComplete="current-password"
                  className="login-form__input"
                />
                <button
                  type="button"
                  className="login-form__password-toggle"
                  onClick={() => setShowPassword((v) => !v)}
                  tabIndex={-1}
                >
                  {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
                </button>
              </div>
            </div>

            <div className="login-form__remember-row">
              <label className="login-form__checkbox-label">
                <input
                  type="checkbox"
                  name="remember"
                  checked={formData.remember}
                  onChange={handleChange}
                />
                자동 로그인
              </label>
            </div>

            <button type="submit" disabled={loading} className="login-form__submit">
              {loading ? "로그인 중..." : "로그인"}
            </button>
          </form>

          <div className="login-box__signup">
            계정이 없으신가요?
            <span onClick={() => navigate("/register")} className="login-box__signup-link">
              회원가입하기
            </span>
          </div>
        </div>
      </main>

      <footer className="login-footer">© 2025 AI Industrial Safety System. All rights reserved.</footer>
    </div>
  );
}
