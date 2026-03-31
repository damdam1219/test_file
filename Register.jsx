/**
 * 회원가입 페이지
 */

import { useState, useCallback, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, EyeOff, CheckCircle, XCircle, Loader, Search, Building2 } from 'lucide-react';
import styles from './Register.module.css';

function Register() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [currentDateTime, setCurrentDateTime] = useState(new Date());
  const [showPassword, setShowPassword] = useState(false);
  const [showPasswordConfirm, setShowPasswordConfirm] = useState(false);

  // ID 중복 확인 상태
  const [usernameStatus, setUsernameStatus] = useState(null); // null | 'checking' | 'available' | 'taken'

  const [formData, setFormData] = useState({
    username: '',
    full_name: '',
    email: '',
    password: '',
    passwordConfirm: '',
    signup_type: 'user',
    factory_id: '',
  });
  const [factoryOptions, setFactoryOptions] = useState([]);
  const [factoryOptionsLoading, setFactoryOptionsLoading] = useState(false);
  const [factorySearch, setFactorySearch] = useState('');
  const [factoryOpen, setFactoryOpen] = useState(false);

  // 공장 목록 (비인증 옵션 API — 회원가입용)
  useEffect(() => {
    setFactoryOptionsLoading(true);
    fetch('/api/v1/factories/options')
      .then((r) => (r.ok ? r.json() : []))
      .then((list) => setFactoryOptions(Array.isArray(list) ? list : []))
      .catch(() => setFactoryOptions([]))
      .finally(() => setFactoryOptionsLoading(false));
  }, []);

  const filteredFactories = factoryOptions.filter(f =>
    f.name.toLowerCase().includes(factorySearch.toLowerCase()) ||
    (f.location || '').toLowerCase().includes(factorySearch.toLowerCase())
  );

  // 1초마다 시간 업데이트
  useState(() => {
    const timer = setInterval(() => {
      setCurrentDateTime(new Date());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData({ ...formData, [name]: value });
    setError('');
    setSuccess('');
    if (name === 'username') setUsernameStatus(null);
  };

  // ID 중복 확인
  const checkUsername = useCallback(async () => {
    const username = formData.username.trim();
    if (username.length < 3) {
      setError('ID는 3자 이상이어야 합니다.');
      return;
    }
    setUsernameStatus('checking');
    try {
      const res = await fetch(`/api/v1/auth/check-username?username=${encodeURIComponent(username)}`);
      const data = await res.json();
      setUsernameStatus(data.available ? 'available' : 'taken');
    } catch {
      setUsernameStatus(null);
      setError('중복 확인 중 오류가 발생했습니다.');
    }
  }, [formData.username]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (usernameStatus !== 'available') {
      setError('ID 중복 확인을 완료해주세요.');
      return;
    }
    if (formData.password !== formData.passwordConfirm) {
      setError('비밀번호가 일치하지 않습니다.');
      return;
    }

    setLoading(true);
    try {
      const { passwordConfirm, factory_id, ...rest } = formData;
      const payload = {
        ...rest,
        factory_id: factory_id ? parseInt(factory_id, 10) : undefined,
      };
      const response = await fetch('/api/v1/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      const text = await response.text();
      const data = text ? JSON.parse(text) : {};

      if (!response.ok) {
        if (data.detail && Array.isArray(data.detail)) {
          throw new Error(data.detail.map(err => err.msg || err.message).join(', '));
        }
        throw new Error(data.detail || '회원가입에 실패했습니다');
      }

      setSuccess('회원가입이 완료되었습니다! 로그인 페이지로 이동합니다...');
      setTimeout(() => navigate('/login'), 2000);
    } catch (err) {
      setError(err.message || '서버 오류가 발생했습니다');
    } finally {
      setLoading(false);
    }
  };

  // 날짜/시간 포맷
  const formatDate = currentDateTime.toLocaleDateString('ko-KR', {
    year: 'numeric', month: '2-digit', day: '2-digit',
  }).replace(/\. /g, '.').replace(/\.$/, '');

  const formatTime = currentDateTime.toLocaleTimeString('ko-KR', {
    hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
  });

  const passwordMatch = formData.passwordConfirm && formData.password === formData.passwordConfirm;
  const passwordMismatch = formData.passwordConfirm && formData.password !== formData.passwordConfirm;

  return (
    <div className={styles.pageContainer}>
      <header className={styles.header}>
        <div className={styles.headerLeft}>
          <img src="/logo.png" alt="Logo" className={styles.logo} />
          <div className={styles.headerText}>
            <h1 className={styles.headerTitle}>AI INDUSTRIAL SAFETY SYSTEM</h1>
            <p className={styles.headerSubtitle}>Smart Factory Real-time Monitoring</p>
          </div>
        </div>
        <div className={styles.dateTime}>
          <span className={styles.dateText}>{formatDate}</span>
          <span className={styles.dateTimeDivider} />
          <span className={styles.timeText}>{formatTime}</span>
        </div>
      </header>

      <main className={styles.mainContent}>
        <div className={styles.registerBox}>
          <h2 className={styles.title}>회원가입</h2>
          <p className={styles.subtitle}>새 계정을 만들어 시스템을 이용하세요</p>

          {error && <div className={styles.errorMessage}>{error}</div>}
          {success && <div className={styles.successMessage}>{success}</div>}

          <form className={styles.registerForm} onSubmit={handleSubmit}>

            {/* ID */}
            <div className={styles.inputGroup}>
              <label className={styles.label}>ID *</label>
              <div className={styles.usernameWrapper}>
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
                  className={`${styles.input} ${styles.usernameInput}`}
                />
                <button
                  type="button"
                  onClick={checkUsername}
                  disabled={usernameStatus === 'checking' || formData.username.length < 3}
                  className={styles.checkBtn}
                >
                  {usernameStatus === 'checking' ? <Loader size={14} className={styles.spin} /> : '중복 확인'}
                </button>
              </div>
              {usernameStatus === 'available' && (
                <span className={styles.usernameAvailable}><CheckCircle size={14} /> 사용 가능한 ID입니다</span>
              )}
              {usernameStatus === 'taken' && (
                <span className={styles.usernameTaken}><XCircle size={14} /> 이미 사용 중인 ID입니다</span>
              )}
            </div>

            {/* 이름 */}
            <div className={styles.inputGroup}>
              <label className={styles.label}>이름</label>
              <input
                type="text"
                name="full_name"
                value={formData.full_name}
                onChange={handleChange}
                placeholder="실제 이름을 입력하세요"
                maxLength={100}
                autoComplete="name"
                className={styles.input}
              />
            </div>

            {/* 이메일 */}
            <div className={styles.inputGroup}>
              <label className={styles.label}>이메일 *</label>
              <input
                type="email"
                name="email"
                value={formData.email}
                onChange={handleChange}
                placeholder="이메일을 입력하세요"
                required
                autoComplete="email"
                className={styles.input}
              />
            </div>

            {/* 소속 공장 (드롭다운) */}
            <div className={styles.inputGroup}>
              <label className={styles.label}>소속 공장</label>
              {factoryOptionsLoading ? (
                <div className={styles.factoryLoading}><Loader size={16} className={styles.spin} /> 공장 목록 불러오는 중...</div>
              ) : factoryOptions.length === 0 ? (
                <div className={styles.factoryEmpty}>관리자가 아직 공장을 등록하지 않았습니다. 나중에 사용자 설정에서 선택할 수 있습니다.</div>
              ) : (
                <div className={styles.factoryDropdownWrap}>
                  {/* 트리거 버튼 */}
                  <button
                    type="button"
                    className={styles.factoryTrigger}
                    onClick={() => setFactoryOpen(o => !o)}
                  >
                    <Building2 size={16} className={styles.factoryCardIcon} />
                    <span className={styles.factoryTriggerLabel} style={formData.factory_id ? {color: '#fff'} : {}}>
                      {formData.factory_id
                        ? factoryOptions.find(f => String(f.id) === String(formData.factory_id))?.name ?? '선택된 공장'
                        : '소속 공장 선택 (선택사항)'}
                    </span>
                    <span className={`${styles.factoryChevron} ${factoryOpen ? styles.factoryChevronOpen : ''}`}>▾</span>
                  </button>

                  {/* 드롭다운 패널 */}
                  {factoryOpen && (
                    <div className={styles.factoryDropdownPanel}>
                      <div className={styles.factorySearchWrap}>
                        <Search size={14} className={styles.factorySearchIcon} />
                        <input
                          type="text"
                          className={styles.factorySearchInput}
                          placeholder="공장명 또는 위치 검색..."
                          value={factorySearch}
                          onChange={e => setFactorySearch(e.target.value)}
                          autoFocus
                        />
                      </div>
                      <div className={styles.factoryCardList}>
                        {filteredFactories.length === 0 ? (
                          <div className={styles.factoryEmpty}>검색 결과가 없습니다.</div>
                        ) : filteredFactories.map(f => {
                          const selected = String(formData.factory_id) === String(f.id);
                          return (
                            <button
                              key={f.id}
                              type="button"
                              className={`${styles.factoryCard} ${selected ? styles.factoryCardSelected : ''}`}
                              onClick={() => {
                                setFormData(prev => ({ ...prev, factory_id: selected ? '' : String(f.id) }));
                                setFactoryOpen(false);
                                setFactorySearch('');
                              }}
                            >
                              <Building2 size={15} className={styles.factoryCardIcon} />
                              <div className={styles.factoryCardInfo}>
                                <span className={styles.factoryCardName}>{f.name}</span>
                                {f.location && <span className={styles.factoryCardLoc}>{f.location}</span>}
                              </div>
                              {selected && <CheckCircle size={14} className={styles.factoryCardCheck} />}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
              )}
              <span className={styles.helperText}>
                같은 공장을 선택하면 해당 공장의 카메라를 함께 사용할 수 있습니다. 나중에 사용자 설정에서도 변경 가능합니다.
              </span>
            </div>

            {/* 비밀번호 */}
            <div className={styles.inputGroup}>
              <label className={styles.label}>비밀번호 *</label>
              <div className={styles.passwordInputWrapper}>
                <input
                  type={showPassword ? 'text' : 'password'}
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  placeholder="비밀번호를 입력하세요 (4자 이상)"
                  required
                  minLength={4}
                  maxLength={72}
                  autoComplete="new-password"
                  className={styles.input}
                />
                <button
                  type="button"
                  className={styles.passwordToggle}
                  onClick={() => setShowPassword(!showPassword)}
                  tabIndex={-1}
                >
                  {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
                </button>
              </div>
            </div>

            {/* 비밀번호 확인 */}
            <div className={styles.inputGroup}>
              <label className={styles.label}>비밀번호 확인 *</label>
              <div className={styles.passwordInputWrapper}>
                <input
                  type={showPasswordConfirm ? 'text' : 'password'}
                  name="passwordConfirm"
                  value={formData.passwordConfirm}
                  onChange={handleChange}
                  placeholder="비밀번호를 다시 입력하세요"
                  required
                  autoComplete="new-password"
                  className={`${styles.input} ${passwordMismatch ? styles.inputError : ''} ${passwordMatch ? styles.inputSuccess : ''}`}
                />
                <button
                  type="button"
                  className={styles.passwordToggle}
                  onClick={() => setShowPasswordConfirm(!showPasswordConfirm)}
                  tabIndex={-1}
                >
                  {showPasswordConfirm ? <EyeOff size={20} /> : <Eye size={20} />}
                </button>
              </div>
              {passwordMismatch && (
                <span className={styles.usernameTaken}><XCircle size={14} /> 비밀번호가 일치하지 않습니다</span>
              )}
              {passwordMatch && (
                <span className={styles.usernameAvailable}><CheckCircle size={14} /> 비밀번호가 일치합니다</span>
              )}
            </div>

            <button type="submit" disabled={loading} className={styles.registerButton}>
              {loading ? '가입 처리 중...' : '회원가입'}
            </button>
          </form>

          <div className={styles.loginSection}>
            이미 계정이 있으신가요?
            <a onClick={() => navigate('/login')} className={styles.loginLink}>로그인하기</a>
          </div>
        </div>
      </main>

      <footer className={styles.footer}>
        © 2024 AI Industrial Safety System. All rights reserved.
      </footer>
    </div>
  );
}

export default Register;
