import { lazy, useState } from "react";
import {
  Activity,
  ArrowRight,
  BrainCircuit,
  Clock3,
  CloudUpload,
  FileImage,
  ImagePlus,
  Info,
  RefreshCw,
  ShieldCheck,
  Trash2,
} from "lucide-react";

const GradCAM = lazy(() => import("../GradCAM.jsx"));
import ReviewRequestForm from "../ReviewRequestForm.jsx";
import "./AnalysisPage.css";
import AnalysisAssessment from "./AnalysisAssessment.jsx";

export function PageHeader({ eyebrow, title, description, actions = null }) {
  return (
    <div className="page-header">
      <div>
        <span className="page-eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions && <div className="page-header-actions">{actions}</div>}
    </div>
  );
}

export function StatCard({ icon: Icon, label, value, detail, tone = "blue" }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${tone}`}>
        <Icon size={23} />
      </div>

      <div>
        <p>{label}</p>
        <h2>{value}</h2>
        <small>{detail}</small>
      </div>
    </div>
  );
}

export function AnalysisResultsView({ analysisResult, goToAnalysis, goToHistory }) {
  const [reviewOpen, setReviewOpen] = useState(false);

  if (!analysisResult) {
    return (
      <div className="panel statistics-empty">
        <Activity size={46} />
        <h3>Chưa có kết quả phân tích trong phiên hiện tại</h3>
        <p>
          Hãy thực hiện phân tích ảnh tế bào máu mới hoặc mở trang Lịch sử phân tích để xem lại các kết quả đã lưu trong SQL Server.
        </p>
        <div className="role-inline-actions">
          <button type="button" className="primary-button" onClick={goToAnalysis}>
            Phân tích ảnh tế bào máu
          </button>
          <button type="button" className="secondary-button" onClick={goToHistory}>
            Mở Lịch sử phân tích
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="panel result-panel">
      <div className="panel-heading">
        <div>
          <h3>Kết quả phân tích gần nhất</h3>
          <p>Kết quả dự đoán từ mô hình MobileNetV2</p>
        </div>
        <Activity size={21} />
      </div>

      <div className="ai-result-card">
        <span className="ai-result-label">Kết quả AI</span>
        <h3 className={analysisResult.predicted_label === "Parasitized" ? "ai-result-parasitized" : "ai-result-uninfected"}>
          {analysisResult.predicted_label}
        </h3>
        <p>
          {analysisResult.predicted_label === "Parasitized"
            ? "Phát hiện dấu hiệu ký sinh trùng."
            : "Không phát hiện dấu hiệu ký sinh trùng."}
        </p>
      </div>

      <div className="ai-probability-list">
        <div>
          <div className="ai-probability-heading">
            <span>Parasitized</span>
            <strong>{(analysisResult.parasitized_probability * 100).toFixed(2)}%</strong>
          </div>
          <progress className="ai-progress-track analysis-progress parasitized" aria-label="Parasitized" max="1" value={analysisResult.parasitized_probability} />
        </div>

        <div>
          <div className="ai-probability-heading">
            <span>Uninfected</span>
            <strong>{(analysisResult.uninfected_probability * 100).toFixed(2)}%</strong>
          </div>
          <progress className="ai-progress-track analysis-progress uninfected" aria-label="Uninfected" max="1" value={analysisResult.uninfected_probability} />
        </div>
      </div>

      <div className="result-information">
        <div>
          <span>Mô hình</span>
          <strong>{analysisResult.model_name || "MobileNetV2"}</strong>
        </div>
        <div>
          <span>Kết quả dự đoán</span>
          <strong>{analysisResult.predicted_label}</strong>
        </div>
      </div>

      <AnalysisAssessment assessment={analysisResult.assessment} />

      <p className="ai-result-disclaimer">
        Kết quả chỉ dành cho một tế bào máu đơn lẻ và không thay thế xét nghiệm hay chẩn đoán y tế.
      </p>

      {analysisResult.history_id && (
        <button type="button" className="secondary-button" onClick={() => setReviewOpen(true)}>
          Yêu cầu bác sĩ xem xét
        </button>
      )}

      {analysisResult.history_id && <GradCAM analysisId={Number(analysisResult.history_id)} />}
      {reviewOpen && analysisResult.history_id && (
        <ReviewRequestForm analysisId={analysisResult.history_id} onClose={() => setReviewOpen(false)} />
      )}
    </div>
  );
}

export default function AnalysisPage({
  selectedImage,
  preview,
  handleImage,
  handleAnalyze,
  analysisMessage,
  analysisResult,
  isAnalyzing,
  clearImage,
}) {
  const [reviewOpen, setReviewOpen] = useState(false);
  return (
    <>
      <PageHeader
        eyebrow="AI IMAGE ANALYSIS"
        title="Phân tích hình ảnh tế bào máu"
        description="Chỉ tải ảnh kính hiển vi của tế bào máu đơn lẻ, cùng loại ảnh dùng để huấn luyện mô hình."
      />
      <div className="analysis-layout">
        <div className="panel upload-panel">
          <div className="panel-heading">
            <div>
              <h3>Tải hình ảnh</h3>
              <p>Chọn ảnh tế bào máu từ máy tính</p>
            </div>
            <ImagePlus size={21} />
          </div>

          <label className="upload-area">
            {preview ? (
              <img src={preview} alt="Ảnh tế bào máu đã chọn" className="uploaded-image" />
            ) : (
              <>
                <div className="upload-circle">
                  <CloudUpload size={38} />
                </div>

                <h3>Chọn hình ảnh để tải lên</h3>
                <p>Nhấn vào đây để chọn file từ máy tính</p>
                <span>JPG, JPEG, PNG, WEBP • Tối đa 10MB</span>
              </>
            )}

            <input type="file" accept=".jpg,.jpeg,.png,.webp" onChange={handleImage} disabled={isAnalyzing} hidden />
          </label>

          {selectedImage && (
            <div className="selected-file">
              <FileImage size={20} />

              <div>
                <strong>{selectedImage.name}</strong>
                <small>{(selectedImage.size / 1024).toFixed(1)} KB</small>
              </div>

              <button type="button" onClick={clearImage} disabled={isAnalyzing} title="Xóa ảnh">
                <Trash2 size={18} />
              </button>
            </div>
          )}

          <button type="button" className="primary-button" onClick={handleAnalyze} disabled={isAnalyzing}>
            {isAnalyzing ? <RefreshCw size={20} className="spin-icon" /> : <BrainCircuit size={20} />}
            {isAnalyzing ? "Đang phân tích ảnh..." : "Phân tích bằng AI"}
            {!isAnalyzing && <ArrowRight size={18} />}
          </button>

          {analysisMessage && (
            <div className="analysis-notice">
              <Info size={19} />
              <span>{analysisMessage}</span>
            </div>
          )}
        </div>

        <div className="panel result-panel">
          <div className="panel-heading">
            <div>
              <h3>Kết quả phân tích</h3>
              <p>{analysisResult ? "Độ tin cậy của mô hình theo nhãn" : "Kết quả dự đoán từ mô hình AI"}</p>
            </div>
            <Activity size={21} />
          </div>

          {analysisResult ? (
            <>
              <div className="ai-result-card">
                <span className="ai-result-label">Kết quả AI</span>
                <h3 className={analysisResult.predicted_label === "Parasitized" ? "ai-result-parasitized" : "ai-result-uninfected"}>
                  {analysisResult.predicted_label}
                </h3>
                <p>
                  {analysisResult.predicted_label === "Parasitized"
                    ? "Phát hiện dấu hiệu ký sinh trùng."
                    : "Không phát hiện dấu hiệu ký sinh trùng."}
                </p>
              </div>

              <div className="ai-probability-list">
                <div>
                  <div className="ai-probability-heading">
                    <span>Parasitized</span>
                    <strong>{(analysisResult.parasitized_probability * 100).toFixed(2)}%</strong>
                  </div>
                  <progress className="ai-progress-track analysis-progress parasitized" aria-label="Parasitized" max="1" value={analysisResult.parasitized_probability} />
                </div>

                <div>
                  <div className="ai-probability-heading">
                    <span>Uninfected</span>
                    <strong>{(analysisResult.uninfected_probability * 100).toFixed(2)}%</strong>
                  </div>
                  <progress className="ai-progress-track analysis-progress uninfected" aria-label="Uninfected" max="1" value={analysisResult.uninfected_probability} />
                </div>
              </div>

              <div className="result-information">
                <div>
                  <span>Trạng thái phân tích</span>
                  <strong>Phân tích AI thành công</strong>
                </div>
                <div>
                  <span>Mô hình</span>
                  <strong>{analysisResult.model_name || "MobileNetV2"}</strong>
                </div>
                <div>
                  <span>Kết quả dự đoán</span>
                  <strong>{analysisResult.predicted_label}</strong>
                </div>
              </div>

              <AnalysisAssessment assessment={analysisResult.assessment} />

              <p className="ai-result-disclaimer">
                Kết quả chỉ dành cho một tế bào máu đơn lẻ và không thay thế xét nghiệm hay chẩn đoán y tế.
              </p>

              {analysisResult.history_id && (
                <button type="button" className="secondary-button" onClick={() => setReviewOpen(true)}>
                  Yêu cầu bác sĩ xem xét
                </button>
              )}

              {analysisResult.history_id && <GradCAM analysisId={Number(analysisResult.history_id)} />}
            </>
          ) : (
            <>
              <div className="result-placeholder">
                <div className="result-placeholder-icon">
                  {isAnalyzing ? <RefreshCw size={55} className="spin-icon" /> : <BrainCircuit size={55} />}
                </div>

                <h3>{isAnalyzing ? "Đang phân tích ảnh..." : "Chưa có kết quả AI"}</h3>

                <p>
                  Tải ảnh một tế bào máu đơn lẻ, sau đó nhấn Phân tích bằng AI.
                  Không sử dụng ảnh tiêu bản nhiều tế bào để suy ra kết quả chẩn đoán.
                </p>

                <span className="waiting-badge">
                  <Clock3 size={16} />
                  {isAnalyzing ? "Đang chạy mô hình" : "Chờ kết quả mô hình"}
                </span>
              </div>

              <div className="result-information">
                <div>
                  <span>Trạng thái phân tích</span>
                  <strong>{isAnalyzing ? "Đang xử lý" : "Chưa thực hiện"}</strong>
                </div>
                <div>
                  <span>Mô hình</span>
                  <strong>MobileNetV2</strong>
                </div>
                <div>
                  <span>Kết quả dự đoán</span>
                  <strong>Chưa có dữ liệu</strong>
                </div>
              </div>
            </>
          )}
        </div>

      </div>
      <div className="medical-disclaimer">
        <ShieldCheck size={19} />
        <span>
          Kết quả AI chỉ mang tính hỗ trợ nghiên cứu.
          Không sử dụng để tự chẩn đoán hoặc quyết định điều trị.
        </span>
      </div>

      {reviewOpen && analysisResult?.history_id && (
        <ReviewRequestForm analysisId={analysisResult.history_id} onClose={() => setReviewOpen(false)} />
      )}
    </>
  );
}
