import { useEffect, useState } from "react";
import { Eye, RefreshCw, Search, Stethoscope, Send } from "lucide-react";
import { getEligibleDoctors, getEligibleDoctorDetail } from "./services/userReviewApi.js";
import ReviewRequestForm from "./ReviewRequestForm.jsx";
import { DEMO_APPROVED_LABEL } from "./doctorVerification.js";
import "./UserDoctors.css";

export default function UserDoctors({ initialAnalysisId = null }) {
  const [search, setSearch] = useState("");
  const [specialization, setSpecialization] = useState("");
  const [workplace, setWorkplace] = useState("");
  const [filters, setFilters] = useState({ search: "", specialization: "", workplace: "" });
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ total: 0, items: [], total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [detail, setDetail] = useState(null);
  const [requestAnalysisId] = useState(initialAnalysisId);
  const [selectedDoctorId, setSelectedDoctorId] = useState(null);
  const [requestOpen, setRequestOpen] = useState(Boolean(initialAnalysisId));
  const [message, setMessage] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    getEligibleDoctors({ ...filters, page, page_size: 10 }, signal)
      .then((result) => { if (!signal.aborted) setData(result); })
      .catch((err) => { if (!signal.aborted) setError(err.message); })
      .finally(() => { if (!signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [filters, page]);

  const load = () => { setLoading(true); setError(""); setFilters({ search, specialization, workplace }); };
  const submit = (event) => { event.preventDefault(); setPage(1); load(); };
  const changePage = (nextPage) => { setLoading(true); setError(""); setPage(nextPage); };
  const openDetail = async (doctorId) => { try { setDetail(await getEligibleDoctorDetail(doctorId)); } catch (err) { setError(err.message); } };

  return <div className="user-doctors-page">
    {message && <div className="user-doctors-message">{message}<button onClick={() => setMessage("")}>×</button></div>}
    {error && <div className="user-doctors-error">{error}<button onClick={() => setError("")}>×</button></div>}
    <div className="user-doctors-header"><div><span className="page-eyebrow">FIND VERIFIED DOCTOR</span><h1>Tìm bác sĩ</h1></div><button onClick={load} disabled={loading}><RefreshCw size={16} className={loading ? "spin" : ""}/>Làm mới</button></div>
    <form className="user-doctors-filters" onSubmit={submit}><label><Search size={16}/><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Họ tên hoặc chuyên khoa"/></label><input value={specialization} onChange={(e) => setSpecialization(e.target.value)} placeholder="Chuyên khoa"/><input value={workplace} onChange={(e) => setWorkplace(e.target.value)} placeholder="Nơi làm việc"/><button>Tìm kiếm</button></form>
    {loading ? <div className="user-doctors-state"><RefreshCw className="spin" size={22}/>Đang tải bác sĩ...</div> : data.items.length === 0 ? <div className="user-doctors-state"><Stethoscope size={28}/><strong>Không có bác sĩ đủ điều kiện</strong><p>Danh sách chỉ hiển thị hồ sơ đang hoạt động và đủ điều kiện tiếp nhận yêu cầu.</p></div> : <div className="user-doctors-grid">{data.items.map((doctor) => <article key={doctor.doctor_id}><div className="user-doctor-avatar"><Stethoscope size={24}/></div><div className="user-doctor-main"><h3>{doctor.full_name}</h3>{doctor.is_demo && doctor.verification_status === "VERIFIED" && <small>{DEMO_APPROVED_LABEL}</small>}<span>{doctor.specialization || "Chưa cập nhật chuyên khoa"}</span><p>{doctor.workplace || "Chưa cập nhật nơi làm việc"}</p><small>{doctor.qualification || "Chưa cập nhật trình độ"} · {doctor.years_of_experience ?? 0} năm kinh nghiệm</small></div><div className="user-doctor-actions"><button onClick={() => openDetail(doctor.doctor_id)}><Eye size={16}/>Xem hồ sơ</button>{requestAnalysisId ? <button className="send" onClick={() => { setSelectedDoctorId(doctor.doctor_id); setRequestOpen(true); }}><Send size={16}/>Gửi yêu cầu</button> : <button className="send" onClick={() => setMessage("Vui lòng mở chức năng này từ kết quả phân tích AI hoặc lịch sử phân tích để tự động gắn mã lần phân tích.")}><Send size={16}/>Chọn kết quả</button>}</div></article>)}</div>}
    <div className="user-doctors-pagination"><span>{data.total} bác sĩ</span><div><button disabled={page<=1} onClick={() => changePage(page-1)}>Trước</button><strong>{page}/{data.total_pages}</strong><button disabled={page>=data.total_pages} onClick={() => changePage(page+1)}>Sau</button></div></div>
    {detail && <div className="review-modal-backdrop" onMouseDown={() => setDetail(null)}><div className="user-doctor-detail-modal" onMouseDown={(e) => e.stopPropagation()}><button className="review-modal-close" onClick={() => setDetail(null)}>×</button><h2>{detail.full_name}</h2>{detail.is_demo && detail.verification_status === "VERIFIED" && <p>{DEMO_APPROVED_LABEL}</p>}<dl><div><dt>Chuyên khoa</dt><dd>{detail.specialization || "Chưa có"}</dd></div><div><dt>Trình độ</dt><dd>{detail.qualification || "Chưa có"}</dd></div><div><dt>Nơi làm việc</dt><dd>{detail.workplace || "Chưa có"}</dd></div><div><dt>Kinh nghiệm</dt><dd>{detail.years_of_experience ?? 0} năm</dd></div><div><dt>Giới thiệu</dt><dd>{detail.biography || "Chưa có"}</dd></div></dl></div></div>}
    {requestOpen && requestAnalysisId && <ReviewRequestForm analysisId={requestAnalysisId} initialDoctorId={selectedDoctorId} onClose={() => setRequestOpen(false)} onCreated={() => setMessage("Đã gửi yêu cầu xem xét cho bác sĩ.")}/>} 
  </div>;
}
