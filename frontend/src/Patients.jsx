import { useEffect, useState } from "react";
import { Archive, Edit3, Eye, Plus, RefreshCw, RotateCcw, Search, UserRound, Users } from "lucide-react";
import { archivePatient, createPatient, getPatientHistory, listPatients, restorePatient, updatePatient } from "./services/patientApi.js";
import "./Patients.css";

const emptyForm = { patient_code: "", full_name: "", date_of_birth: "", gender: "", phone: "", address: "", notes: "" };

export default function Patients({ goToAnalysis }) {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [search, setSearch] = useState("");
  const [gender, setGender] = useState("");
  const [status, setStatus] = useState("all");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [successMessage, setSuccessMessage] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [detail, setDetail] = useState(null);
  const [history, setHistory] = useState([]);
  const [archiveTarget, setArchiveTarget] = useState(null);
  const [withHistoryCount, setWithHistoryCount] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  const load = async () => {
    setLoading(true);
    setMessage("");
    try {
      const data = await listPatients({ search, gender, status, page, page_size: 10 });
      setItems(data.items || []);
      setTotal(data.total || 0);
      setPages(data.pages || 1);
      setWithHistoryCount(data.patients_with_history || 0);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [page, gender, status, search]);

  const openCreate = () => {
    const stamp = new Date().toISOString().slice(0, 10).replace(/-/g, "");
    const random = Math.random().toString(36).slice(2, 8).toUpperCase();
    setEditing(null);
    setForm({ ...emptyForm, patient_code: `BN-${stamp}-${random}` });
    setFieldErrors({});
    setSuccessMessage("");
    setFormOpen(true);
    setMessage("");
  };
  const openEdit = (patient) => { setEditing(patient); setForm({ patient_code: patient.patient_code, full_name: patient.full_name, date_of_birth: patient.date_of_birth || "", gender: patient.gender || "", phone: patient.phone || "", address: patient.address || "", notes: patient.notes || "" }); setFieldErrors({}); setSuccessMessage(""); setFormOpen(true); setMessage(""); };

  const submitForm = async (event) => {
    event.preventDefault();
    setMessage("");
    setSuccessMessage("");
    const code = form.patient_code.trim();
    const fullName = form.full_name.trim();
    const errors = {};
    if (!fullName) errors.full_name = "Vui lòng nhập họ và tên.";
    else if (fullName.length < 2) errors.full_name = "Họ và tên phải có ít nhất 2 ký tự.";
    if (form.date_of_birth) {
      const dob = new Date(`${form.date_of_birth}T00:00:00`);
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      if (Number.isNaN(dob.getTime())) errors.date_of_birth = "Ngày sinh không hợp lệ.";
      else if (dob > today) errors.date_of_birth = "Ngày sinh không được lớn hơn ngày hiện tại.";
    }
    setFieldErrors(errors);
    if (Object.keys(errors).length) return;
    const payload = {
      ...form,
      patient_code: code,
      full_name: fullName,
      date_of_birth: form.date_of_birth || null,
      gender: form.gender || null,
      phone: form.phone.trim() || null,
      address: form.address.trim() || null,
      notes: form.notes.trim() || null,
    };
    setSubmitting(true);
    try {
      const saved = editing
        ? await updatePatient(editing.patient_id, payload)
        : await createPatient(payload);
      setSuccessMessage(editing ? "Cập nhật hồ sơ thành công." : `Thêm hồ sơ thành công: ${saved.patient_code}`);
      setFormOpen(false);
      setEditing(null);
      await load();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setSubmitting(false);
    }
  };

  const openDetail = async (patient) => {
    setDetail(patient);
    setHistory([]);
    try {
      const data = await getPatientHistory(patient.patient_id);
      setHistory(data.history || []);
    } catch (error) {
      setMessage(error.message);
    }
  };

  const confirmArchive = async () => {
    if (!archiveTarget) return;
    try {
      await archivePatient(archiveTarget.patient_id);
      setArchiveTarget(null);
      await load();
    } catch (error) {
      setMessage(error.message);
    }
  };

  const confirmRestore = async (patient) => {
    try {
      await restorePatient(patient.patient_id);
      setSuccessMessage(`Đã khôi phục hồ sơ ${patient.patient_code}`);
      await load();
    } catch (error) {
      setMessage(error.message);
    }
  };

  return (
    <div className="patients-page">
      <div className="patients-heading">
        <div><h1>Quản lý hồ sơ bệnh nhân</h1><p>Hồ sơ xét nghiệm và liên kết kết quả AI</p></div>
        <button className="patient-primary" onClick={openCreate}><Plus size={18} /> Thêm bệnh nhân</button>
      </div>

      <div className="patient-stat-grid">
        <div className="patient-stat"><div className="patient-stat-icon"><Users size={21} /></div><div><span>Tổng số bệnh nhân</span><strong>{total}</strong></div></div>
        <div className="patient-stat"><div className="patient-stat-icon"><UserRound size={21} /></div><div><span>Có lịch sử phân tích</span><strong>{withHistoryCount}</strong></div></div>
      </div>

      {message && <div className="patient-message">{message}</div>}
      {successMessage && <div className="patient-success">{successMessage}</div>}

      <div className="patient-toolbar">
        <div className="patient-search"><Search size={18} /><input value={search} onChange={(event) => setSearch(event.target.value)} onKeyDown={(event) => event.key === "Enter" && (setPage(1), load())} placeholder="Tìm mã, tên hoặc số điện thoại" /></div>
        <select value={gender} onChange={(event) => { setGender(event.target.value); setPage(1); }}><option value="">Tất cả giới tính</option><option value="Nam">Nam</option><option value="Nữ">Nữ</option><option value="Khác">Khác</option></select>
        <select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }}><option value="all">Tất cả trạng thái</option><option value="active">Đang hoạt động</option><option value="archived">Đã lưu trữ</option></select>
        <button type="button" className="patient-secondary" onClick={load} disabled={loading}><RefreshCw size={16} className={loading ? "spinning" : ""}/> Làm mới</button>
      </div>

      <div className="patient-table-wrap">
        <table className="patient-table">
          <thead><tr><th>STT</th><th>Mã bệnh nhân</th><th>Họ tên</th><th>Ngày sinh</th><th>Tuổi</th><th>Giới tính</th><th>Điện thoại</th><th>Lần phân tích</th><th>Ngày tạo</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
          <tbody>
            {loading ? <tr><td colSpan="11" className="patient-empty">Đang tải...</td></tr> : items.length === 0 ? <tr><td colSpan="11" className="patient-empty">Chưa có hồ sơ phù hợp</td></tr> : items.map((patient, index) => (
              <tr key={patient.patient_id}><td>{(page - 1) * 10 + index + 1}</td><td>{patient.patient_code}</td><td>{patient.full_name}</td><td>{patient.date_of_birth || "—"}</td><td>{patient.age ?? "—"}</td><td>{patient.gender || "—"}</td><td>{patient.phone || "—"}</td><td>{patient.analysis_count}</td><td>{patient.created_at ? new Date(patient.created_at).toLocaleDateString("vi-VN") : "—"}</td><td><span className={`patient-status ${patient.is_active ? "active" : "archived"}`}>{patient.is_active ? "Đang hoạt động" : "Đã lưu trữ"}</span></td><td><div className="patient-actions"><button title="Xem chi tiết" onClick={() => openDetail(patient)}><Eye size={16} /></button><button title="Chỉnh sửa" onClick={() => openEdit(patient)}><Edit3 size={16} /></button>{patient.is_active ? <button title="Lưu trữ" onClick={() => setArchiveTarget(patient)}><Archive size={16} /></button> : <button title="Khôi phục" onClick={() => confirmRestore(patient)}><RotateCcw size={16} /></button>}</div></td></tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="patient-pagination"><button disabled={page <= 1} onClick={() => setPage(page - 1)}>Trước</button><span>Trang {page}/{pages}</span><button disabled={page >= pages} onClick={() => setPage(page + 1)}>Sau</button></div>

      {formOpen && <div className="patient-modal-backdrop"><form className="patient-modal" onSubmit={submitForm}><h2>{editing ? "Chỉnh sửa hồ sơ" : "Thêm bệnh nhân"}</h2>{message && <div className="patient-modal-message">{message}</div>}<div className="patient-form-grid">
        <label>Mã bệnh nhân <small>(tự sinh, có thể nhập tay)</small><input value={form.patient_code} maxLength={100} onChange={(e) => setForm({...form, patient_code:e.target.value})}/></label>
        <label>Họ và tên <span>*</span><input required minLength={2} value={form.full_name} onChange={(e) => setForm({...form, full_name:e.target.value})}/>{fieldErrors.full_name && <small className="patient-field-error">{fieldErrors.full_name}</small>}</label>
        <label>Ngày sinh<input type="date" max={new Date().toISOString().slice(0,10)} value={form.date_of_birth || ""} onChange={(e) => setForm({...form, date_of_birth:e.target.value})}/>{fieldErrors.date_of_birth && <small className="patient-field-error">{fieldErrors.date_of_birth}</small>}</label>
        <label>Giới tính<select value={form.gender} onChange={(e) => setForm({...form, gender:e.target.value})}><option value="">Chọn</option><option value="Nam">Nam</option><option value="Nữ">Nữ</option><option value="Khác">Khác</option></select></label>
        <label>Số điện thoại <small>(không bắt buộc)</small><input value={form.phone} onChange={(e) => setForm({...form, phone:e.target.value})}/></label>
        <label>Địa chỉ <small>(không bắt buộc)</small><input value={form.address} onChange={(e) => setForm({...form, address:e.target.value})}/></label>
        <label className="patient-span">Ghi chú <small>(không bắt buộc)</small><textarea value={form.notes} onChange={(e) => setForm({...form, notes:e.target.value})}/></label>
      </div><div className="patient-modal-actions"><button type="button" onClick={() => setFormOpen(false)}>Hủy</button><button type="submit" className="patient-primary" disabled={submitting}>{submitting ? "Đang lưu..." : "Lưu hồ sơ"}</button></div></form></div>}

      {detail && <div className="patient-modal-backdrop"><div className="patient-modal detail-modal"><div className="detail-head"><h2>{detail.full_name}</h2><button type="button" onClick={() => setDetail(null)}>Đóng</button></div><div className="detail-info"><span><b>Mã:</b> {detail.patient_code}</span><span><b>Tuổi:</b> {detail.age ?? "—"}</span><span><b>Giới tính:</b> {detail.gender || "—"}</span><span><b>Điện thoại:</b> {detail.phone || "—"}</span><span><b>Ngày sinh:</b> {detail.date_of_birth || "—"}</span><span><b>Địa chỉ:</b> {detail.address || "—"}</span><span><b>Ghi chú:</b> {detail.notes || "—"}</span><span><b>Ngày tạo:</b> {detail.created_at ? new Date(detail.created_at).toLocaleString("vi-VN") : "—"}</span><span><b>Tổng phân tích:</b> {detail.analysis_count}</span><span><b>Trạng thái:</b> {detail.is_active ? "Đang hoạt động" : "Đã lưu trữ"}</span></div><h3>Lịch sử phân tích AI</h3><div className="detail-history">{history.length === 0 ? <p>Chưa có lịch sử phân tích.</p> : history.map((item) => <div className="detail-history-row" key={item.analysis_id}><strong>{item.prediction}</strong><span>Độ tin cậy: {item.confidence == null ? "—" : `${(item.confidence * 100).toFixed(2)}%`}</span><span>{item.analyzed_at ? new Date(item.analyzed_at).toLocaleString("vi-VN") : "—"}</span><button type="button" className="patient-secondary" onClick={() => goToAnalysis?.(detail)}>Mở phân tích AI</button></div>)}</div><div className="patient-modal-actions"><button type="button" onClick={() => { setDetail(null); openEdit(detail); }}>Chỉnh sửa hồ sơ</button><button className="patient-primary" onClick={() => { setDetail(null); goToAnalysis?.(detail); }}>Thực hiện phân tích mới</button></div></div></div>}

      {archiveTarget && <div className="patient-modal-backdrop"><div className="patient-confirm"><h2>Xác nhận lưu trữ hồ sơ</h2><p>Bạn có chắc muốn lưu trữ <b>{archiveTarget.full_name}</b>? Lịch sử xét nghiệm sẽ được giữ lại.</p><div className="patient-modal-actions"><button onClick={() => setArchiveTarget(null)}>Hủy</button><button className="patient-danger" onClick={confirmArchive}>Lưu trữ</button></div></div></div>}
    </div>
  );
}
