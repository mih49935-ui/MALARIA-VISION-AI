import { ArrowLeft, Construction, LockKeyhole } from "lucide-react";
import "./FeaturePlaceholder.css";

export default function FeaturePlaceholder({
  eyebrow = "ĐANG PHÁT TRIỂN",
  title,
  description,
  statusType = "developing",
  statusTitle,
  statusMessage = "",
  apiSummary = "",
  onBack,
  backLabel = "Quay lại Tổng quan",
}) {
  const isLocked = statusType === "locked";
  return (
    <div className="feature-placeholder-page">
      <div className="page-header">
        <span className="page-eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>

      <section className={`feature-placeholder-card ${isLocked ? "locked" : "developing"}`}>
        <div className="feature-placeholder-icon">
          {isLocked ? <LockKeyhole size={28} /> : <Construction size={28} />}
        </div>

        <span className="feature-placeholder-badge">
          {isLocked ? "BỊ GIỚI HẠN QUYỀN TRUY CẬP" : "CHỨC NĂNG ĐANG PHÁT TRIỂN"}
        </span>

        <h2>{statusTitle || (isLocked ? "Yêu cầu xác minh chuyên môn" : "Chưa khả dụng trong bước 18.4")}</h2>
        <p>
          {statusMessage ||
            (isLocked
              ? "Tài khoản bác sĩ chưa được Admin xác minh chuyên môn nên không thể thực hiện nghiệp vụ này hoặc truy cập dữ liệu được chia sẻ."
              : "Giao diện và cấu trúc điều hướng đã được chuẩn bị. Nghiệp vụ chi tiết và luồng dữ liệu thực tế sẽ được hoàn thiện ở bước tiếp theo, không hiển thị dữ liệu giả.")}
        </p>

        {apiSummary && (
          <div className="feature-placeholder-api">
            <span>Trạng thái kiểm tra backend:</span>
            <strong>{apiSummary}</strong>
          </div>
        )}

        {onBack && (
          <button type="button" className="feature-placeholder-back" onClick={onBack}>
            <ArrowLeft size={17} />
            <span>{backLabel}</span>
          </button>
        )}
      </section>
    </div>
  );
}
