import {
  Activity,
  Bell,
  CheckCircle2,
  ClipboardCheck,
  FileSearch,
  LockKeyhole,
  MessageSquare,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  UserRound,
} from "lucide-react";
import "./DoctorDashboard.css";
import { getDoctorVerification } from "./doctorVerification.js";

export default function DoctorDashboard({
  account,
  overview,
  verification,
  loading = false,
  error = "",
  onRefresh,
  onNavigate,
}) {
  const counts = overview?.counts || {};
  const badge = getDoctorVerification(verification);

  return (
    <div className="role-foundation-page doctor-foundation">
      <div className="page-header doctor-page-header">
        <div>
          <span className="page-eyebrow">DOCTOR WORKSPACE</span>
          <h1>Dashboard Bác sĩ</h1>
          <p>
            Không gian làm việc chuyên môn dành cho Bác sĩ. Kết quả AI chỉ mang tính hỗ trợ nghiên cứu và tham khảo.
          </p>
        </div>

        {onRefresh && (
          <button type="button" className="doctor-refresh-btn" onClick={onRefresh} disabled={loading}>
            <RefreshCw size={16} className={loading ? "spin-icon" : ""} />
            <span>{loading ? "Đang tải..." : "Làm mới"}</span>
          </button>
        )}
      </div>

      {error && (
        <div className="doctor-error-banner" role="alert">
          <ShieldAlert size={18} />
          <span>{error}</span>
        </div>
      )}

      <div className="role-account-card">
        <div className="role-account-avatar">
          <UserRound size={24} />
        </div>
        <div className="role-account-meta">
          <strong>{account?.name || "Tài khoản bác sĩ"}</strong>
          <span>{account?.email || "Bác sĩ"} · Vai trò Bác sĩ</span>
        </div>
        <div className={`role-verification-badge tone-${badge.tone}`}>
          {badge.isApproved ? <CheckCircle2 size={16} /> : <ShieldCheck size={16} />}
          <span>{badge.label}</span>
        </div>
      </div>

      {verification && !badge.canAccess && (
        <div className="doctor-unverified-alert" role="status">
          {badge.isDemo ? <ShieldAlert size={18} /> : <LockKeyhole size={18} />}
          <div><strong>{badge.lockReason}</strong></div>
        </div>
      )}

      <div className="doctor-stats-grid">
        <article className="doctor-stat-card">
          <div className="doctor-stat-icon teal"><ClipboardCheck size={21} /></div>
          <div>
            <span>Yêu cầu chờ tiếp nhận</span>
            <strong>{counts.pending_reviews ?? 0}</strong>
          </div>
        </article>
        <article className="doctor-stat-card">
          <div className="doctor-stat-icon blue"><Activity size={21} /></div>
          <div>
            <span>Đang xem xét</span>
            <strong>{counts.in_review_count ?? 0}</strong>
          </div>
        </article>
        <article className="doctor-stat-card">
          <div className="doctor-stat-icon green"><FileSearch size={21} /></div>
          <div>
            <span>Kết quả được chia sẻ</span>
            <strong>{counts.active_shares ?? 0}</strong>
          </div>
        </article>
        <article className="doctor-stat-card">
          <div className="doctor-stat-icon amber"><Bell size={21} /></div>
          <div>
            <span>Thông báo chưa đọc</span>
            <strong>{counts.unread_notifications ?? 0}</strong>
          </div>
        </article>
      </div>

      <div className="role-foundation-grid">
        <button type="button" onClick={() => onNavigate?.("/doctor/profile")}>
          <UserCheck size={22} />
          <span>Hồ sơ chuyên môn</span>
          <small>Xem trạng thái hồ sơ chuyên môn gắn với tài khoản bác sĩ.</small>
        </button>

        <button type="button" onClick={() => onNavigate?.("/doctor/verification")}>
          <ShieldCheck size={22} />
          <span>{badge.isDemo ? "Trạng thái xét duyệt" : "Trạng thái xác minh"}</span>
          <small>Trạng thái hiện tại: {badge.label}.</small>
        </button>

        <button type="button" onClick={() => onNavigate?.("/doctor/reviews")} className={!badge.canAccess ? "is-restricted" : ""}>
          <ClipboardCheck size={22} />
          <span>Yêu cầu xem xét kết quả AI</span>
          <small>{badge.canAccess ? "Xem, tiếp nhận hoặc từ chối yêu cầu được gửi đến bạn." : badge.lockReason}</small>
        </button>

        <button type="button" onClick={() => onNavigate?.("/doctor/shared-analyses")} className={!badge.canAccess ? "is-restricted" : ""}>
          <FileSearch size={22} />
          <span>Kết quả AI được chia sẻ</span>
          <small>{badge.canAccess ? "Chỉ xem dữ liệu nằm trong phạm vi chia sẻ hợp lệ." : badge.lockReason}</small>
        </button>

        <button type="button" onClick={() => onNavigate?.("/doctor/consultations")} className={!badge.canAccess ? "is-restricted" : ""}>
          <MessageSquare size={22} />
          <span>Hỏi đáp với người dùng</span>
          <small>{badge.canAccess ? "Trao đổi trong phạm vi yêu cầu xem xét." : badge.lockReason}</small>
        </button>

        <button type="button" onClick={() => onNavigate?.("/doctor/settings")}>
          <LockKeyhole size={22} />
          <span>Tài khoản & Cài đặt</span>
          <small>Cập nhật tên, đổi mật khẩu và chọn giao diện sáng/tối.</small>
        </button>
      </div>

      <div className="role-foundation-notice">
        Số liệu được cập nhật từ hệ thống. Chỉ truy cập kết quả được chia sẻ hợp lệ trong phạm vi quyền của bạn.
      </div>
    </div>
  );
}
