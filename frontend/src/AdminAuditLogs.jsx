import { useEffect, useState } from "react";
import { Activity, CheckCircle2, RefreshCw, Search, XCircle, Eye } from "lucide-react";
import { getAdminAuditLogs, getAdminAuditStats, getAdminAuditLogDetail } from "./services/adminApi.js";
import "./AdminAuditLogs.valid.css";

export default function AdminAuditLogs() {
  const [search,setSearch]=useState("");
  const [module,setModule]=useState("all");
  const [action,setAction]=useState("all");
  const [status,setStatus]=useState("all");
  const [dateFrom,setDateFrom]=useState("");
  const [dateTo,setDateTo]=useState("");
  const [sort,setSort]=useState("created_desc");
  const [page,setPage]=useState(1);
  const [pageSize,setPageSize]=useState(10);
  const [stats,setStats]=useState({total:0,success:0,failure:0,today:0});
  const [data,setData]=useState({items:[],total:0,page:1,pages:1});
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const [detail,setDetail]=useState(null);

  const load=async()=>{
    setLoading(true);setError("");
    try{
      const [logs,summary]=await Promise.all([getAdminAuditLogs({search,module,action,status,date_from:dateFrom,date_to:dateTo,sort,page,page_size:pageSize}),getAdminAuditStats()]);
      setData(logs);setStats(summary);
    }catch(err){setError(err.message||"Không thể tải nhật ký hoạt động.");}
    finally{setLoading(false);}
  };
  useEffect(()=>{load();},[module,action,status,dateFrom,dateTo,sort,page,pageSize]);
  const submit=(event)=>{event.preventDefault();setPage(1);load();};
  const openDetail=async(logId)=>{try{setDetail(await getAdminAuditLogDetail(logId));}catch(err){setError(err.message);}};
  const format=(value)=>value?new Date(value).toLocaleString("vi-VN"):"—";

  return <div className="audit-page">
    <div className="audit-stat-grid">
      <article><div className="audit-stat-icon navy"><Activity size={21}/></div><div><span>Tổng hoạt động</span><strong>{stats.total}</strong></div></article>
      <article><div className="audit-stat-icon green"><CheckCircle2 size={21}/></div><div><span>Thành công</span><strong>{stats.success}</strong></div></article>
      <article><div className="audit-stat-icon red"><XCircle size={21}/></div><div><span>Thất bại</span><strong>{stats.failure}</strong></div></article>
      <article><div className="audit-stat-icon teal"><Activity size={21}/></div><div><span>Hoạt động hôm nay</span><strong>{stats.today}</strong></div></article>
    </div>

    {error&&<div className="audit-error" role="alert">{error}<button onClick={()=>setError("")}>×</button></div>}
    <div className="audit-toolbar">
      <form onSubmit={submit} className="audit-search"><Search size={18}/><input value={search} onChange={(e)=>setSearch(e.target.value)} placeholder="Tìm mã, hành động, module hoặc mô tả"/><button>Tìm kiếm</button></form>
      <button className="audit-refresh" onClick={load} disabled={loading}><RefreshCw size={17} className={loading?"spin":""}/>Làm mới</button>
    </div>
    <div className="audit-filters">
      <label>Module<select value={module} onChange={(e)=>{setModule(e.target.value);setPage(1)}}><option value="all">Tất cả</option><option value="Authentication">Xác thực</option><option value="UserManagement">Quản lý tài khoản</option><option value="PatientManagement">Quản lý bệnh nhân</option><option value="AIAnalysis">Phân tích AI</option><option value="Report">Báo cáo</option></select></label>
      <label>Hành động<input value={action=== "all"?"":action} onChange={(e)=>{setAction(e.target.value.trim()?e.target.value:"all");setPage(1)}} placeholder="Ví dụ LOGIN"/></label>
      <label>Trạng thái<select value={status} onChange={(e)=>{setStatus(e.target.value);setPage(1)}}><option value="all">Tất cả</option><option value="success">Thành công</option><option value="failure">Thất bại</option></select></label>
      <label>Từ ngày<input type="datetime-local" value={dateFrom} onChange={(e)=>{setDateFrom(e.target.value);setPage(1)}}/></label>
      <label>Đến ngày<input type="datetime-local" value={dateTo} onChange={(e)=>{setDateTo(e.target.value);setPage(1)}}/></label>
      <label>Sắp xếp<select value={sort} onChange={(e)=>setSort(e.target.value)}><option value="created_desc">Mới nhất</option><option value="created_asc">Cũ nhất</option></select></label>
      <label>Số dòng<select value={pageSize} onChange={(e)=>{setPageSize(Number(e.target.value));setPage(1)}}><option value="10">10</option><option value="20">20</option><option value="50">50</option></select></label>
    </div>

    <div className="audit-table-wrap">
      {loading?<div className="audit-empty"><RefreshCw className="spin" size={22}/>Đang tải nhật ký...</div>:<table className="audit-table"><thead><tr><th>STT</th><th>Người thực hiện</th><th>Module</th><th>Hành động</th><th>Mô tả</th><th>Trạng thái</th><th>Thời gian</th><th>Chi tiết</th></tr></thead><tbody>
        {data.items.length===0?<tr><td colSpan="8"><div className="audit-empty">Không có nhật ký phù hợp</div></td></tr>:data.items.map((item,index)=><tr key={item.log_id}><td>{(page-1)*pageSize+index+1}</td><td><strong>{item.performer_name||"Hệ thống"}</strong><small>{item.performer_email||"Không xác định"}</small></td><td>{item.module}</td><td>{item.action}</td><td>{item.description||"—"}</td><td><span className={`audit-status ${item.status?.toLowerCase()}`}>{item.status}</span></td><td>{format(item.created_at)}</td><td><button className="audit-detail-button" onClick={()=>openDetail(item.log_id)}><Eye size={16}/></button></td></tr>)}
      </tbody></table>}
    </div>
    <div className="audit-pagination"><span>{data.total} hoạt động</span><div><button disabled={page<=1} onClick={()=>setPage(page-1)}>Trước</button><strong>{page}/{data.pages}</strong><button disabled={page>=data.pages} onClick={()=>setPage(page+1)}>Sau</button></div></div>
    {detail&&<div className="audit-modal-backdrop" onMouseDown={()=>setDetail(null)}><div className="audit-modal" onMouseDown={(e)=>e.stopPropagation()}><button className="audit-modal-close" onClick={()=>setDetail(null)}>×</button><h2>Chi tiết nhật ký #{detail.log_id}</h2><dl><div><dt>Người thực hiện</dt><dd>{detail.performer_name||"Hệ thống"}</dd></div><div><dt>Module</dt><dd>{detail.module}</dd></div><div><dt>Hành động</dt><dd>{detail.action}</dd></div><div><dt>Mô tả</dt><dd>{detail.description||"—"}</dd></div><div><dt>Trạng thái</dt><dd>{detail.status}</dd></div><div><dt>Thời gian</dt><dd>{format(detail.created_at)}</dd></div></dl></div></div>}
  </div>;
}
