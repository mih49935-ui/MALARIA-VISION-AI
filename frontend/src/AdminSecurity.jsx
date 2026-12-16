import { useEffect, useState } from "react";
import { Activity, LockKeyhole, ShieldCheck, XCircle, RefreshCw } from "lucide-react";
import { getAdminSecurity } from "./services/adminApi.js";
import "./AdminSecurity.valid.css";

export default function AdminSecurity() {
  const [data,setData]=useState(null);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const [revision, setRevision] = useState(0);
  const load = () => { setLoading(true); setError(""); setRevision((value) => value + 1); };
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    getAdminSecurity({ signal }).then((result) => {
      if (!signal.aborted) setData(result);
    }).catch((err) => {
      if (!signal.aborted) setError(err.message);
    }).finally(() => {
      if (!signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [revision]);
  const overview=data?.overview||{};
  const config=data?.configuration||{};
  const format=(value)=>value?new Date(value).toLocaleString("vi-VN"):"—";
  return <div className="security-page">
    <div className="security-heading"><div><span>Phân tích bảo mật</span><h2>Tổng quan bảo vệ hệ thống</h2></div><button onClick={load} disabled={loading}><RefreshCw size={17} className={loading?"spin":""}/>Làm mới</button></div>
    {loading&&<div className="security-state"><RefreshCw className="spin"/>Đang tải dữ liệu bảo mật...</div>}
    {!loading&&error&&<div className="security-error" role="alert"><strong>Không thể tải dữ liệu bảo mật</strong><span>{error}</span><button onClick={load}>Thử lại</button></div>}
    {!loading&&!error&&data&&<>
      <div className="security-cards">
        <article><div className="security-icon green"><ShieldCheck size={21}/></div><div><span>Tài khoản hoạt động</span><strong>{overview.active_accounts??0}</strong></div></article>
        <article><div className="security-icon red"><LockKeyhole size={21}/></div><div><span>Tài khoản bị khóa</span><strong>{overview.inactive_accounts??0}</strong></div></article>
        <article><div className="security-icon orange"><XCircle size={21}/></div><div><span>Đăng nhập thất bại hôm nay</span><strong>{overview.failed_logins_today??0}</strong></div></article>
        <article><div className="security-icon teal"><Activity size={21}/></div><div><span>Sự kiện bảo mật hôm nay</span><strong>{overview.security_events_today??0}</strong></div></article>
      </div>
      <div className="security-content-grid">
        <section className="security-card"><div className="security-card-heading"><span>Cấu hình hiện hành</span><h3>Bảo vệ hệ thống</h3></div><dl>{Object.entries(config).map(([key,value])=>{const labels={jwt_auth:"Xác thực JWT",token_expiry_minutes:"Thời hạn token",login_failure_limit:"Giới hạn đăng nhập sai",roles:"Phân quyền",api_protection:"Bảo vệ API"};return <div key={key}><dt>{labels[key]||key}</dt><dd>{typeof value=== "number"?`${value} phút`:value}</dd></div>})}</dl></section>
        <section className="security-card"><div className="security-card-heading"><span>Khuyến nghị</span><h3>Biện pháp tiếp theo</h3></div><ul>{(data.recommendations||[]).map((item)=><li key={item}>{item}</li>)}</ul></section>
      </div>
      <section className="security-card"><div className="security-card-heading"><span>Hoạt động gần đây</span><h3>Sự kiện bảo mật</h3></div><div className="security-table-wrap"><table className="security-table"><thead><tr><th>STT</th><th>Hành động</th><th>Module</th><th>Trạng thái</th><th>Mô tả</th><th>Thời gian</th></tr></thead><tbody>{(data.recent||[]).length===0?<tr><td colSpan="6"><div className="security-empty">Không có sự kiện bảo mật</div></td></tr>:data.recent.map((item,index)=><tr key={item.log_id}><td>{index+1}</td><td>{item.action}</td><td>{item.module}</td><td><span className={item.status?.toLowerCase()==="success"?"ok":"bad"}>{item.status}</span></td><td>{item.description||"—"}</td><td>{format(item.created_at)}</td></tr>)}</tbody></table></div></section>
    </>}
  </div>;
}
