import { useCallback, useEffect, useRef, useState } from "react";

import {
  RefreshCw,
  Search,
  Eye,
  RotateCcw,
  Image as ImageIcon,
  ArrowLeft,
  FileDown,
  LoaderCircle,
  CheckCircle2,
  FileSpreadsheet,
  FileText,
  Printer,
  X,
} from "lucide-react";

import {
  getHistory,
  getHistoryDetail,
  getHistoryImageBlob,
  getAnalysisPdfBlob,
  downloadAnalysisPdf,
  downloadHistoryExcel,
  downloadHistoryCsv,
} from "./services/historyApi.js";

import GradCAM from "./GradCAM.jsx";
import ReviewRequestForm from "./ReviewRequestForm.jsx";
import "./History.css";
import "./PrintReport.css";
import AnalysisAssessment from "./components/AnalysisAssessment.jsx";

const initialFilters = {
  search: "",
  prediction: "",
  date_from: "",
  date_to: "",
  sort: "desc",
  page: 1,
  page_size: 10,
};

export default function History({ initialAnalysisId }) {
  const [filters, setFilters] = useState(initialFilters);

  const [data, setData] = useState({
    total: 0,
    parasitized: 0,
    uninfected: 0,
    pages: 1,
    history: [],
  });

  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [imageUrl, setImageUrl] = useState("");
  const detailRequest = useRef(null);
  const previewRequest = useRef(null);

  const [downloadingId, setDownloadingId] = useState(null);
  const [exportingExcel, setExportingExcel] = useState(false);
  const [exportingCsv, setExportingCsv] = useState(false);
  const [pdfError, setPdfError] = useState("");

  const [previewPdfUrl, setPreviewPdfUrl] = useState("");
  const [previewLoading, setPreviewLoading] = useState(false);
  const previewIframeRef = useRef(null);

  const [reviewOpen, setReviewOpen] = useState(false);

  // ==========================================
  // 1. TẢI DANH SÁCH LỊCH SỬ
  // ==========================================

  const prepareLoad = () => { setLoading(true); setError(""); };
  const load = () => { prepareLoad(); setRevision((value) => value + 1); };

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    getHistory(filters, signal).then((result) => {
      if (!signal.aborted) setData(result);
    }).catch((err) => {
      if (!signal.aborted) setError(err.message);
    }).finally(() => {
      if (!signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [filters, revision]);

  useEffect(() => () => { if (imageUrl) URL.revokeObjectURL(imageUrl); }, [imageUrl]);
  useEffect(() => () => { if (previewPdfUrl) URL.revokeObjectURL(previewPdfUrl); }, [previewPdfUrl]);
  useEffect(() => () => {
    detailRequest.current?.abort();
    previewRequest.current?.abort();
  }, []);

  useEffect(() => {
    if (!success) return;

    const timer = setTimeout(() => {
      setSuccess("");
    }, 4000);

    return () => clearTimeout(timer);
  }, [success]);

  const update = (field, value) => {
    prepareLoad();
    setFilters((current) => ({
      ...current,
      [field]: value,
      page: field === "page" ? value : 1,
    }));
  };

  // ==========================================
  // 2. XEM CHI TIẾT PHÂN TÍCH
  // ==========================================

  const openDetail = useCallback(async (analysisId) => {
    detailRequest.current?.abort();
    const controller = new AbortController();
    detailRequest.current = controller;
    const { signal } = controller;
    setDetailLoading(true);
    setDetail(null);
    setImageUrl("");
    setPdfError("");

    try {
      const result = await getHistoryDetail(analysisId, signal);
      if (signal.aborted) return;
      setDetail(result);
      if (result.image_available) {
        try {
          const url = await getHistoryImageBlob(analysisId, signal);
          if (signal.aborted) URL.revokeObjectURL(url);
          else setImageUrl(url);
        } catch {
          if (!signal.aborted) setImageUrl("");
        }
      }
    } catch (err) {
      if (!signal.aborted) setError(err.message);
    } finally {
      if (!signal.aborted) setDetailLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!initialAnalysisId) return;
    const timer = setTimeout(() => openDetail(initialAnalysisId), 0);
    return () => {
      clearTimeout(timer);
      detailRequest.current?.abort();
    };
  }, [initialAnalysisId, openDetail]);

  const closeDetail = () => {
    detailRequest.current?.abort();
    setDetailLoading(false);
    setImageUrl("");
    setDetail(null);
    setPdfError("");
    closePreviewPdf();
  };

  // ==========================================
  // 3. XUẤT BÁO CÁO PDF
  // ==========================================

  const handleDownloadPdf = async (analysisId) => {
    if (downloadingId !== null) return;

    setDownloadingId(analysisId);
    setPdfError("");
    setError("");
    setSuccess("");

    try {
      await downloadAnalysisPdf(analysisId);

      setSuccess(
        `Đã gửi yêu cầu tải báo cáo PDF #${analysisId}`
      );
    } catch (err) {
      const message =
        err.message || "Không thể tải báo cáo PDF";

      setPdfError(message);
      setError(message);
    } finally {
      setDownloadingId(null);
    }
  };

  const handlePreviewPdf = async (analysisId) => {
    previewRequest.current?.abort();
    const controller = new AbortController();
    previewRequest.current = controller;
    const { signal } = controller;
    setPreviewLoading(true);
    setPreviewPdfUrl("");
    setError("");

    try {
      const blob = await getAnalysisPdfBlob(analysisId, signal);
      if (!signal.aborted) setPreviewPdfUrl(URL.createObjectURL(blob));
    } catch (err) {
      if (!signal.aborted) setError(err.message);
    } finally {
      if (!signal.aborted) setPreviewLoading(false);
    }
  };

  const closePreviewPdf = () => {
    previewRequest.current?.abort();
    setPreviewPdfUrl("");
    setPreviewLoading(false);
  };

  const formatDate = (value) => {
    if (!value) return "—";
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? String(value)
      : date.toLocaleString("vi-VN");
  };

  const formatPercent = (value) => {
    if (value === null || value === undefined) return "—";
    const number = Number(value);
    if (!Number.isFinite(number)) return "—";
    return `${(number * 100).toFixed(2)}%`;
  };

  const scoreWidth = (value) => {
    const number = Number(value);
    if (!Number.isFinite(number)) return "0%";
    return `${Math.max(0, Math.min(100, number * 100))}%`;
  };

  // ==========================================
  // XUẤT BÁO CÁO EXCEL LỊCH SỬ
  // ==========================================

  const handleDownloadExcel = async () => {
    if (exportingExcel) return;

    setExportingExcel(true);
    setError("");
    setSuccess("");

    try {
      await downloadHistoryExcel({
        search: filters.search,
        prediction: filters.prediction,
        date_from: filters.date_from,
        date_to: filters.date_to,
        sort: filters.sort,
      });

      setSuccess("Đã tải báo cáo Excel lịch sử phân tích");
    } catch (err) {
      setError(err.message || "Không thể xuất báo cáo Excel");
    } finally {
      setExportingExcel(false);
    }
  };

  const handleDownloadCsv = async () => {
    if (exportingCsv) return;

    setExportingCsv(true);
    setError("");
    setSuccess("");

    try {
      await downloadHistoryCsv({
        search: filters.search,
        prediction: filters.prediction,
        date_from: filters.date_from,
        date_to: filters.date_to,
        sort: filters.sort,
      });
      setSuccess("Đã tải báo cáo CSV lịch sử phân tích");
    } catch (err) {
      setError(err.message || "Không thể xuất báo cáo CSV");
    } finally {
      setExportingCsv(false);
    }
  };

  // ==========================================
  // 5. GIAO DIỆN
  // ==========================================

  return (
    <div className="history-v2-page">

      {/* TIÊU ĐỀ */}

      <div className="history-v2-heading">
        <div>
          <h1>Lịch sử phân tích</h1>

          <p>
            Quản lý và tra cứu kết quả phân tích tế bào máu.
          </p>
        </div>

        <div className="history-v2-heading-actions">
          <button
            className="history-v2-secondary"
            onClick={load}
            disabled={loading}
          >
            <RefreshCw
              size={17}
              className={loading ? "spin-icon" : ""}
            />

            Làm mới
          </button>

          <button
            className="history-v2-excel"
            onClick={handleDownloadExcel}
            disabled={exportingExcel || loading}
          >
            {exportingExcel ? (
              <LoaderCircle size={17} className="spin-icon" />
            ) : (
              <FileSpreadsheet size={17} />
            )}
            {exportingExcel ? "Đang xuất..." : "Xuất Excel"}
          </button>

          <button
            className="history-v2-csv"
            onClick={handleDownloadCsv}
            disabled={exportingCsv || loading}
          >
            {exportingCsv ? (
              <LoaderCircle size={17} className="spin-icon" />
            ) : (
              <FileText size={17} />
            )}
            {exportingCsv ? "Đang xuất..." : "Xuất CSV"}
          </button>
        </div>
      </div>

      {/* THỐNG KÊ */}

      <div className="history-v2-stats">
        <div>
          <span>Tổng lượt phân tích</span>
          <strong>{data.total}</strong>
        </div>

        <div>
          <span>Dự đoán Parasitized</span>

          <strong className="history-v2-red">
            {data.parasitized}
          </strong>
        </div>

        <div>
          <span>Dự đoán Uninfected</span>

          <strong className="history-v2-green">
            {data.uninfected}
          </strong>
        </div>
      </div>

      {/* BỘ LỌC */}

      <div className="history-v2-toolbar">

        <div className="history-v2-search">
          <Search size={18} />

          <input
            value={filters.search}
            onChange={(e) =>
              update("search", e.target.value)
            }
            placeholder="Tìm mã phân tích"
          />
        </div>

        <select
          value={filters.prediction}
          onChange={(e) =>
            update("prediction", e.target.value)
          }
        >
          <option value="">Tất cả kết quả</option>
          <option value="Parasitized">Parasitized</option>
          <option value="Uninfected">Uninfected</option>
        </select>

        <input
          type="date"
          value={filters.date_from}
          onChange={(e) =>
            update("date_from", e.target.value)
          }
        />

        <input
          type="date"
          value={filters.date_to}
          onChange={(e) =>
            update("date_to", e.target.value)
          }
        />

        <select
          value={filters.sort}
          onChange={(e) =>
            update("sort", e.target.value)
          }
        >
          <option value="desc">Mới nhất</option>
          <option value="asc">Cũ nhất</option>
        </select>

        <button
          className="history-v2-secondary"
          onClick={() => { setFilters(initialFilters); load(); }}
        >
          <RotateCcw size={16} />
          Đặt lại
        </button>
      </div>

      {/* THÔNG BÁO */}

      {error && (
        <div className="history-v2-error" role="alert">
          {error}
        </div>
      )}

      {success && !detailLoading && !detail && (
        <div
          className="history-v2-success"
          role="status"
        >
          <CheckCircle2 size={18} />
          <span>{success}</span>
        </div>
      )}

      {/* BẢNG LỊCH SỬ */}

      <div className="history-v2-table-wrap">

        <table className="history-v2-table">

          <thead>
            <tr>
              <th>STT</th>
              <th>Mã phân tích</th>
              <th>Ảnh</th>
              <th>Kết quả</th>
              <th>Độ tin cậy của mô hình</th>
              <th>Ngày phân tích</th>
              <th>Người thực hiện</th>
              <th>Thao tác</th>
            </tr>
          </thead>

          <tbody>
            {loading ? (
              <tr>
                <td colSpan="8" className="history-v2-empty">Đang tải...</td>
              </tr>
            ) : data.history.length === 0 ? (
              <tr>
                <td colSpan="8" className="history-v2-empty">Không có dữ liệu phù hợp</td>
              </tr>
            ) : (
              data.history.map((row, index) => (
                <tr key={row.analysis_id}>
                  <td>{(filters.page - 1) * filters.page_size + index + 1}</td>
                  <td>#{row.analysis_id}</td>
                  <td><div className="history-v2-thumb"><ImageIcon size={18} /></div></td>
                  <td>
                    <span className={`history-v2-badge ${row.prediction === "Parasitized" ? "parasitized" : "uninfected"}`}>
                      {row.prediction || "—"}
                    </span>
                  </td>
                  <td>{formatPercent(row.confidence)}</td>
                  <td>{formatDate(row.created_at)}</td>
                  <td>{row.performed_by || "—"}</td>
                  <td>
                    <div className="history-v2-actions">
                      <button className="history-v2-detail" onClick={() => openDetail(row.analysis_id)} title="Xem chi tiết" aria-label={`Xem chi tiết ${row.analysis_id}`}>
                        <Eye size={17} />
                      </button>
                      <button className="history-v2-pdf" onClick={() => handleDownloadPdf(row.analysis_id)} disabled={downloadingId !== null} title="Tải báo cáo PDF" aria-label={`Tải PDF ${row.analysis_id}`}>
                        {downloadingId === row.analysis_id ? <LoaderCircle size={17} className="spin-icon" /> : <FileDown size={17} />}
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>

        </table>

      </div>

      {/* PHÂN TRANG */}

      <div className="history-v2-pagination">

        <button
          disabled={filters.page <= 1}
          onClick={() =>
            update("page", filters.page - 1)
          }
        >
          Trước
        </button>

        <span>
          Trang {filters.page}/{data.pages || 1}
        </span>

        <button
          disabled={
            filters.page >= (data.pages || 1)
          }
          onClick={() =>
            update("page", filters.page + 1)
          }
        >
          Sau
        </button>

        <select
          value={filters.page_size}
          onChange={(e) =>
            update("page_size", Number(e.target.value))
          }
        >
          <option value="10">10 dòng</option>
          <option value="20">20 dòng</option>
          <option value="50">50 dòng</option>
        </select>

      </div>

      {/* CỬA SỔ CHI TIẾT */}

      {(detailLoading || detail) && (

        <div
          className="history-v2-modal-backdrop"
          onClick={closeDetail}
        >

          <div
            className="history-v2-detail-modal"
            onClick={(e) => e.stopPropagation()}
          >

            <div className="history-v2-detail-head">

              <div>

                <button onClick={closeDetail}>
                  <ArrowLeft size={17} />
                  Quay lại lịch sử
                </button>

                <h2>
                  Chi tiết phân tích #
                  {detail?.analysis_id || ""}
                </h2>

              </div>

              {detail && (

                <div className="history-v2-detail-actions">

                  <button
                    className="history-v2-export-pdf"
                    disabled={downloadingId !== null}
                    onClick={() =>
                      handleDownloadPdf(detail.analysis_id)
                    }
                  >

                    {downloadingId === detail.analysis_id ? (
                      <LoaderCircle
                        size={18}
                        className="spin-icon"
                      />
                    ) : (
                      <FileDown size={18} />
                    )}

                    {downloadingId === detail.analysis_id
                      ? "Đang tạo PDF..."
                      : "Xuất báo cáo PDF"}

                  </button>

                  <button
                    className="history-v2-preview-pdf"
                    onClick={() => setReviewOpen(true)}
                  >
                    Yêu cầu bác sĩ xem xét
                  </button>

                  <button
                    className="history-v2-preview-pdf"
                    onClick={() =>
                      handlePreviewPdf(detail.analysis_id)
                    }
                    disabled={previewLoading}
                  >
                    {previewLoading ? (
                      <LoaderCircle size={18} className="spin-icon" />
                    ) : (
                      <Printer size={18} />
                    )}
                    {previewLoading ? "Đang chuẩn bị..." : "In báo cáo"}
                  </button>

                </div>

              )}

            </div>

            {pdfError && (
              <div
                className="history-v2-error"
                role="alert"
              >
                {pdfError}
              </div>
            )}

            {success && (
              <div
                className="history-v2-success"
                role="status"
              >
                <CheckCircle2 size={18} />
                {success}
              </div>
            )}

            {detailLoading ? (

              <p>Đang tải chi tiết...</p>

            ) : detail && (

              <>

                <div className="history-v2-detail-grid">

                  {/* HÌNH ẢNH */}

                  <div className="history-v2-detail-image">

                    {imageUrl ? (

                      <img
                        src={imageUrl}
                        alt="Ảnh tế bào máu"
                      />

                    ) : (

                      <div>
                        <ImageIcon size={36} />

                        <span>
                          Ảnh cũ không còn hoặc không khả dụng
                        </span>
                      </div>

                    )}

                  </div>

                  {/* THÔNG TIN */}

                  <div className="history-v2-detail-info">

                    <h3>Kết quả phân tích</h3>

                    <h3>Kết quả MobileNetV2</h3>

                    <p>
                      <b>Mô hình:</b>{" "}
                      {detail.model_name} — phiên bản{" "}
                      {detail.model_version}
                    </p>

                    <p>
                      <b>Kết quả:</b>{" "}

                      <span
                        className={`history-v2-badge ${
                          detail.prediction === "Parasitized"
                            ? "parasitized"
                            : "uninfected"
                        }`}
                      >
                        {detail.prediction}
                      </span>

                    </p>

                    <p>
                      <b>Độ tin cậy của mô hình:</b>{" "}
                      {formatPercent(detail.confidence)}
                    </p>

                    <div className="history-v2-score">

                      <span>
                        Parasitized{" "}
                        {formatPercent(
                          detail.parasitized_probability
                        )}
                      </span>

                      <div>
                        <i
                          style={{
                            width: scoreWidth(
                              detail.parasitized_probability
                            ),
                          }}
                        />
                      </div>

                    </div>

                    <div className="history-v2-score">

                      <span>
                        Uninfected{" "}
                        {formatPercent(
                          detail.uninfected_probability
                        )}
                      </span>

                      <div>
                        <i
                          className="green"
                          style={{
                            width: scoreWidth(
                              detail.uninfected_probability
                            ),
                          }}
                        />
                      </div>

                    </div>

                    <p>
                      <b>Ngày giờ phân tích:</b>{" "}
                      {formatDate(detail.created_at)}
                    </p>

                    <p>
                      <b>Người thực hiện:</b>{" "}
                      {detail.performed_by || "—"}
                    </p>

                  </div>

                </div>

                <AnalysisAssessment assessment={detail.assessment} />

                {/* GRAD-CAM */}

                <div className="history-v2-gradcam">

                  <h3>Phân tích Grad-CAM</h3>

                  <GradCAM
                    analysisId={detail.analysis_id}
                    compact
                  />

                </div>

                {/* LƯU Ý */}

                <div className="history-v2-disclaimer">

                  Kết quả AI chỉ phục vụ nghiên cứu và học tập,
                  không thay thế xét nghiệm, chẩn đoán hoặc
                  quyết định điều trị của nhân viên y tế.

                </div>

              </>

            )}

          </div>

        </div>

      )}

      {/* FORM YÊU CẦU XEM XÉT */}

      {reviewOpen && detail?.analysis_id && (
        <ReviewRequestForm
          analysisId={detail.analysis_id}
          onClose={() => setReviewOpen(false)}
          onCreated={() => setSuccess("Đã gửi yêu cầu xem xét cho bác sĩ.")}
        />
      )}

      {/* XEM TRƯỚC PDF */}

      {previewPdfUrl && (

        <div
          className="history-v2-preview-backdrop"
          onClick={closePreviewPdf}
        >

          <div className="history-v2-preview-container">

            <div className="history-v2-preview-header">

              <h3>Xem trước báo cáo PDF</h3>

              <div className="history-v2-preview-actions">
                <button
                  className="history-v2-preview-print"
                  onClick={() => previewIframeRef.current?.contentWindow?.print?.()}
                  disabled={!previewPdfUrl}
                >
                  <Printer size={18} />
                  In / Lưu thành PDF
                </button>

                <button
                  className="history-v2-preview-close"
                  onClick={closePreviewPdf}
                  title="Đóng"
                  aria-label="Đóng xem trước PDF"
                >
                  <X size={18} />
                </button>
              </div>

            </div>

            <div className="history-v2-preview-body">

              <iframe
                ref={previewIframeRef}
                src={previewPdfUrl}
                frameBorder="0"
                className="history-v2-preview-iframe"
                title="Xem trước báo cáo PDF"
              />

            </div>

          </div>

        </div>

      )}

    </div>
  );
}
