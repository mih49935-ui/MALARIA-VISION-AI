import { apiFetch } from "./services/apiFetch.js";
import { useEffect, useState } from "react";
import {
  BrainCircuit, CheckCircle2, Database, Eye, EyeOff, KeyRound,
  Moon, Palette, RefreshCw, ShieldCheck, Sun, Trash2, User
} from "lucide-react";
import "./Settings.css";

import { API_BASE as API } from "./roleUtils.js";

export default function SettingsView({
  account,
  setAccount,
  initialTab = "account",
  roleMode = "User",
  onThemeChange,
}) {
  const [tab, setTab] = useState(initialTab);
  const [message, setMessage] = useState("");
  const [fullName, setFullName] = useState(account?.name || "");
  const [passwords, setPasswords] = useState({ current:"", next:"", confirm:"" });
  const [showPassword, setShowPassword] = useState({ current:false, next:false, confirm:false });
  const [settings, setSettings] = useState(() => {
    try { return JSON.parse(localStorage.getItem("malaria_ai_settings")) || { theme:"light", notifications:true, analysisAlert:true, compactMode:false, language:"vi" }; }
    catch { return { theme:"light", notifications:true, analysisAlert:true, compactMode:false, language:"vi" }; }
  });
  const [modelInfo, setModelInfo] = useState(null);
  const [systemInfo, setSystemInfo] = useState({ checking:false, backend:false, database:false, ai:false, gemini:{configured:false,model:"",connection_status:"not_configured"} });

  const token = localStorage.getItem("malaria_ai_token");
  const headers = { Authorization:`Bearer ${token}`, "Content-Type":"application/json" };

  const [previousTab, setPreviousTab] = useState(initialTab);
  const accountName = account?.name || "";
  const [previousName, setPreviousName] = useState(accountName);
  if (previousTab !== initialTab) {
    setPreviousTab(initialTab);
    setTab(initialTab);
  }
  if (previousName !== accountName) {
    setPreviousName(accountName);
    setFullName(accountName);
  }

  useEffect(() => {
    document.documentElement.dataset.theme = settings.theme;
    document.documentElement.dataset.compact = settings.compactMode ? "true" : "false";
    onThemeChange?.(settings.theme);
  }, [settings.theme, settings.compactMode, onThemeChange]);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    apiFetch(`${API}/api/ai/model-info`, { headers: { Authorization: `Bearer ${token}` }, signal })
      .then((response) => response.ok ? response.json() : null)
      .then((data) => { if (!signal.aborted) setModelInfo(data); })
      .catch(() => { if (!signal.aborted) setModelInfo(null); });
    return () => controller.abort();
  }, [token]);

  const saveAccount = async () => {
    const name = fullName.trim();
    if (name.length < 2) { setMessage("Họ và tên phải có ít nhất 2 ký tự."); return; }
    try {
      const response = await apiFetch(`${API}/api/auth/profile`, { method:"PUT", headers, body:JSON.stringify({ full_name:name }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Không thể cập nhật tài khoản.");
      const updated = {
        ...(account || {}),
        name: data.user.full_name,
        email: data.user.email,
      };
      setFullName(updated.name);
      setAccount(updated);
      localStorage.setItem(
        "malaria_ai_demo_account",
        JSON.stringify({ name: updated.name, email: updated.email, user_id: updated.user_id })
      );
      setMessage("Cập nhật thông tin tài khoản thành công.");
    } catch (error) { setMessage(error.message || "Không thể kết nối SQL Server."); }
  };

  const changePassword = async () => {
    if (!passwords.current || !passwords.next || !passwords.confirm) { setMessage("Vui lòng nhập đầy đủ các trường mật khẩu."); return; }
    if (passwords.next.length < 8) { setMessage("Mật khẩu mới phải có ít nhất 8 ký tự."); return; }
    if (passwords.next !== passwords.confirm) { setMessage("Mật khẩu xác nhận không khớp."); return; }
    if (passwords.current === passwords.next) { setMessage("Mật khẩu mới phải khác mật khẩu hiện tại."); return; }
    try {
      const response = await apiFetch(`${API}/api/auth/change-password`, { method:"PUT", headers, body:JSON.stringify({ current_password:passwords.current, new_password:passwords.next, confirm_new_password:passwords.confirm }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Không thể đổi mật khẩu.");
      setPasswords({ current:"", next:"", confirm:"" });
      if (data.requires_sign_in) window.dispatchEvent(new Event("malaria-auth-expired"));
      else setMessage(data.message || "Đổi mật khẩu thành công.");
    } catch (error) { setMessage(error.message || "Không thể kết nối backend."); }
  };

  const saveInterface = () => {
    localStorage.setItem("malaria_ai_settings", JSON.stringify(settings));
    document.documentElement.dataset.theme = settings.theme;
    document.documentElement.dataset.compact = settings.compactMode ? "true" : "false";
    setMessage("Đã lưu tùy chọn giao diện.");
  };

  const checkSystem = async (testGemini = false) => {
    if (testGemini && !window.confirm("Gửi yêu cầu kiểm thử đến Gemini có thể phát sinh chi phí. Tiếp tục?")) return;
    setSystemInfo((prev) => ({ ...prev, checking:true }));
    let backend=false, database=false, ai=false, gemini={configured:false,model:"",connection_status:"not_configured"};
    try {
      const health=await apiFetch(`${API}/api/health`); backend=health.ok;
      if (backend) {
        const db=await apiFetch(`${API}/api/test-db`,{headers:{Authorization:`Bearer ${token}`}});
        if (db.ok) database=(await db.json()).database;
        const aiStatus=await apiFetch(`${API}/api/ai/status`,{headers:{Authorization:`Bearer ${token}`}}); ai=aiStatus.ok && (await aiStatus.json()).checkpoint_available;
        const geminiStatus=await apiFetch(`${API}/api/chat/status`,{headers:{Authorization:`Bearer ${token}`}});
        if (geminiStatus.ok) gemini=await geminiStatus.json();
        if (testGemini) {
          const test=await apiFetch(`${API}/api/chat/test?confirm_provider_call=true`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:"{}"});
          const testData=await test.json().catch(()=>({}));
          gemini={...gemini,...testData};
        }
      }
    } catch { backend=false; database=false; ai=false; }
    setSystemInfo({checking:false,backend,database,ai,gemini});
  };

  const clearAnalysisData = async () => {
    if (!window.confirm("Xóa lịch sử phân tích của tài khoản hiện tại?")) return;
    try {
      const response=await apiFetch(`${API}/api/history`,{method:"DELETE",headers:{Authorization:`Bearer ${token}`}});
      const data=await response.json();
      setMessage(response.ok ? data.message : (data.detail || "Không thể xóa dữ liệu phân tích."));
    } catch { setMessage("Không thể kết nối backend."); }
  };

  const isUserMode = String(roleMode || "User").toLowerCase() === "user";
  const tabs = isUserMode
    ? [
        { id: "account", label: "Tài khoản", icon: User },
        { id: "ai", label: "Phân tích AI", icon: BrainCircuit },
        { id: "security", label: "Bảo mật", icon: ShieldCheck },
        { id: "interface", label: "Giao diện", icon: Palette },
        { id: "system", label: "Hệ thống", icon: Database },
      ]
    : [
        { id: "account", label: "Tài khoản", icon: User },
        { id: "security", label: "Bảo mật", icon: ShieldCheck },
        { id: "interface", label: "Giao diện", icon: Palette },
      ];

  const passwordField=(name,label)=>{
    const value=passwords[name];
    return (
      <div className="settings-field">
        <label>{label}</label>
        <div className="password-field">
          <input type={showPassword[name]?"text":"password"} value={value} onChange={(event)=>setPasswords((prev)=>({...prev,[name]:event.target.value}))} />
          <button type="button" className="password-toggle" onClick={()=>setShowPassword((prev)=>({...prev,[name]:!prev[name]}))}>
            {showPassword[name]?<EyeOff size={17}/>:<Eye size={17}/>}
          </button>
        </div>
      </div>
    );
  };

  return (
    <>
      <div className="settings-layout">
        <aside className="settings-menu">
          {tabs.map(({id,label,icon:Icon})=>(
            <button key={id} type="button" className={`settings-menu-item ${tab===id?"active":""}`} onClick={()=>{setTab(id);setMessage("");}}>
              <Icon size={19}/><span>{label}</span>
            </button>
          ))}
        </aside>

        <div className="settings-main">
          {tab=== "account" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Thông tin tài khoản</h3><p>Thông tin được lưu trong SQL Server</p></div><div className="settings-avatar">{fullName?.charAt(0)?.toUpperCase()||"U"}</div></div>
              <div className="settings-form-grid">
                <div className="settings-field"><label>Họ và tên</label><input value={fullName} maxLength={100} onChange={(event)=>setFullName(event.target.value)} /></div>
                <div className="settings-field"><label>Email</label><input type="email" value={account?.email||""} readOnly /></div>
              </div>
              <div className="settings-actions"><button type="button" className="settings-save-button" onClick={saveAccount}><CheckCircle2 size={17}/>Lưu thay đổi</button></div>
            </section>
          )}

          {tab=== "ai" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Cấu hình phân tích AI</h3><p>Mô hình duy nhất phục vụ phân tích ảnh tế bào máu</p></div><BrainCircuit size={22}/></div>
              {modelInfo ? (
                <>
                  <div className="model-summary-grid">
                    <div><span>Mô hình</span><strong>{modelInfo.model_name}</strong></div>
                    <div><span>Phiên bản</span><strong>{modelInfo.version}</strong></div>
                    <div><span>Kích thước ảnh</span><strong>{modelInfo.image_size.join(" × ")} px</strong></div>
                    <div><span>Ngưỡng phân loại</span><strong>{modelInfo.threshold}</strong></div>
                    <div><span>Trạng thái checkpoint</span><strong className={modelInfo.checkpoint_available?"status-ok":"status-off"}>{modelInfo.checkpoint_available?"Sẵn sàng":"Chưa sẵn sàng"}</strong></div>
                    <div><span>Mô hình đã tải</span><strong className={modelInfo.model_loaded?"status-ok":"status-off"}>{modelInfo.model_loaded?"Đã tải":"Chưa tải"}</strong></div>
                  </div>
                  <div className="settings-stat-grid" style={{marginTop:12}}>
                    <div><span>Accuracy</span><strong>{(modelInfo.accuracy*100).toFixed(2)}%</strong></div>
                    <div><span>Precision</span><strong>{(modelInfo.precision*100).toFixed(2)}%</strong></div>
                    <div><span>Recall</span><strong>{(modelInfo.recall*100).toFixed(2)}%</strong></div>
                    <div><span>F1-Score</span><strong>{(modelInfo.f1_score*100).toFixed(2)}%</strong></div>
                    <div><span>Tổng dataset</span><strong>{modelInfo.dataset_total?.toLocaleString("vi-VN")}</strong></div>
                    <div><span>Train / Validation / Test</span><strong>{modelInfo.train_images?.toLocaleString("vi-VN")} / {modelInfo.validation_images?.toLocaleString("vi-VN")} / {modelInfo.test_images?.toLocaleString("vi-VN")}</strong></div>
                  </div>
                  <div className="confusion-grid">
                    <div><span>Thực tế Parasitized</span><strong>{modelInfo.confusion_matrix?.[0]?.[0]} TP / {modelInfo.confusion_matrix?.[0]?.[1]} FN</strong></div>
                    <div><span>Thực tế Uninfected</span><strong>{modelInfo.confusion_matrix?.[1]?.[0]} FP / {modelInfo.confusion_matrix?.[1]?.[1]} TN</strong></div>
                  </div>
                </>
              ) : <p>Đang tải thông tin mô hình thực tế...</p>}
              <p className="ai-note">MobileNetV2 chỉ phân tích ảnh tế bào máu đơn lẻ để hỗ trợ nghiên cứu. Kết quả không thay thế xét nghiệm hoặc chẩn đoán y tế.</p>
            </section>
          )}

          {tab=== "security" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Bảo mật tài khoản</h3><p>Đổi mật khẩu bằng API SQL Server hiện tại</p></div><KeyRound size={22}/></div>
              <div className="settings-form-grid">
                {passwordField("current","Mật khẩu hiện tại")}
                {passwordField("next","Mật khẩu mới")}
                {passwordField("confirm","Xác nhận mật khẩu mới")}
              </div>
              <div className="settings-actions"><button type="button" className="settings-save-button" onClick={changePassword}><KeyRound size={17}/>Đổi mật khẩu</button></div>
            </section>
          )}

          {tab=== "interface" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Giao diện</h3><p>Tùy chỉnh hiển thị và ngôn ngữ</p></div><Palette size={22}/></div>
              <div className="theme-grid">
                <button type="button" className={`theme-option ${settings.theme=== "light"?"active":""}`} onClick={()=>setSettings((prev)=>({...prev,theme:"light"}))}><Sun size={20}/><span>Chế độ sáng</span></button>
                <button type="button" className={`theme-option ${settings.theme=== "dark"?"active":""}`} onClick={()=>setSettings((prev)=>({...prev,theme:"dark"}))}><Moon size={20}/><span>Chế độ tối</span></button>
              </div>
              <div className="setting-toggle-row"><div><strong>Thu gọn menu</strong><span>Hiển thị thanh điều hướng tối giản</span></div><label className="switch"><input type="checkbox" checked={settings.compactMode} onChange={(event)=>setSettings((prev)=>({...prev,compactMode:event.target.checked}))}/><span/></label></div>
              <div className="setting-toggle-row"><div><strong>Thông báo hệ thống</strong><span>Hiển thị thông báo trạng thái</span></div><label className="switch"><input type="checkbox" checked={settings.notifications} onChange={(event)=>setSettings((prev)=>({...prev,notifications:event.target.checked}))}/><span/></label></div>
              <div className="settings-actions"><button type="button" className="settings-save-button" onClick={saveInterface}><CheckCircle2 size={17}/>Lưu giao diện</button></div>
            </section>
          )}

          {tab=== "system" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Trạng thái hệ thống</h3><p>Kiểm tra dịch vụ đang hoạt động</p></div><RefreshCw size={22}/></div>
              <div className="system-status-grid">
                <div><span>FastAPI</span><strong className={systemInfo.backend?"status-ok":"status-off"}>{systemInfo.backend?"Đã kết nối":"Chưa kiểm tra"}</strong></div>
                <div><span>SQL Server</span><strong className={systemInfo.database?"status-ok":"status-off"}>{systemInfo.database?`${systemInfo.database} đã kết nối`:"Chưa kiểm tra"}</strong></div>
                <div><span>MobileNetV2</span><strong className={systemInfo.ai?"status-ok":"status-off"}>{systemInfo.ai?"Checkpoint sẵn sàng":"Chưa kiểm tra"}</strong></div>
                <div><span>Gemini AI</span><strong className={systemInfo.gemini.connection_status=== "success"?"status-ok":"status-off"}>{systemInfo.gemini.connection_status=== "success"?`Đã kiểm thử: ${systemInfo.gemini.model}`:systemInfo.gemini.configured?`Đã cấu hình: ${systemInfo.gemini.model}`:"Chưa cấu hình"}</strong></div>
              </div>
              {systemInfo.gemini.detail && <p className="ai-note">Lỗi Gemini: {systemInfo.gemini.detail}</p>}
              <div className="settings-actions"><button type="button" className="settings-reset-button" onClick={()=>checkSystem(false)}><RefreshCw size={17}/>{systemInfo.checking?"Đang kiểm tra...":"Kiểm tra hệ thống"}</button><button type="button" className="settings-save-button" onClick={()=>checkSystem(true)}><RefreshCw size={17}/>Kiểm thử Gemini</button><button type="button" className="danger-button" onClick={clearAnalysisData}><Trash2 size={17}/>Xóa lịch sử phân tích</button></div>
            </section>
          )}

          {message && <div className="settings-save-message"><CheckCircle2 size={18}/>{message}</div>}
        </div>
      </div>
    </>
  );
}
