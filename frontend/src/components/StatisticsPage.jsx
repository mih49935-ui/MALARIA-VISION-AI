import { lazy, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  CheckCircle2,
  Download,
  FileImage,
  Info,
  RefreshCw,
  Users,
} from "lucide-react";
import { downloadStatisticsReport, getAdvancedStatistics } from "../services/statisticsApi.js";
import { PageHeader, StatCard } from "./AnalysisPage.jsx";

const StatisticsCharts = lazy(() => import("../StatisticsCharts.jsx"));

export default function StatisticsPage() {
  const [range, setRange] = useState("all");
  const [timeMode, setTimeMode] = useState("day");
  const [statistics, setStatistics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState("");
  const [exportMessage, setExportMessage] = useState("");
  const [exportFailed, setExportFailed] = useState(false);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  useEffect(() => {
    let cancelled = false;

    const loadStatistics = async () => {
      setLoading(true);
      setError("");

      try {
        const data = await getAdvancedStatistics({ range, dateFrom, dateTo });
        if (!cancelled) setStatistics(data);
      } catch (loadError) {
        if (!cancelled) {
          setError(loadError.message || "Không thể tải thống kê nâng cao.");
          setStatistics(null);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    loadStatistics();
    const interval = setInterval(loadStatistics, 15000);

    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [range, dateFrom, dateTo]);

  const handleExportStatistics = async (format) => {
    if (exporting) return;
    setExporting(format);
    setExportMessage("");
    setExportFailed(false);
    try {
      const filename = await downloadStatisticsReport(format, { range, dateFrom, dateTo, timeMode });
      setExportMessage(`Đã tải báo cáo ${filename}`);
    } catch (exportError) {
      setExportMessage(exportError.message || "Không thể xuất báo cáo thống kê.");
      setExportFailed(true);
    } finally {
      setExporting("");
    }
  };

  const total = statistics?.total_analyses || 0;
  const parasitized = statistics?.parasitized || 0;
  const uninfected = statistics?.uninfected || 0;
  const parasitizedRate = statistics?.parasitized_rate || 0;
  const uninfectedRate = statistics?.uninfected_rate || 0;
  const averageConfidence = statistics?.average_confidence_percent;

  const rangeOptions = [
    ["today", "Hôm nay"],
    ["7d", "7 ngày"],
    ["30d", "30 ngày"],
    ["all", "Tất cả"],
  ];

  const timeOptions = [
    ["day", "Theo ngày"],
    ["month", "Theo tháng"],
    ["year", "Theo năm"],
  ];

  return (
    <>
      <PageHeader
        eyebrow="SYSTEM ANALYTICS"
        title="Thống kê hệ thống"
        description="Thống kê kết quả phân tích thực tế từ SQL Server theo tài khoản đang đăng nhập."
        actions={(
          <div className="statistics-export-actions">
            <button
              type="button"
              className="statistics-export-button"
              onClick={() => handleExportStatistics("pdf")}
              disabled={Boolean(exporting)}
            >
              <Download size={16} /> {exporting === "pdf" ? "Đang xuất PDF..." : "Xuất PDF"}
            </button>
            <button
              type="button"
              className="statistics-export-button excel"
              onClick={() => handleExportStatistics("excel")}
              disabled={Boolean(exporting)}
            >
              <Download size={16} /> {exporting === "excel" ? "Đang xuất Excel..." : "Xuất Excel"}
            </button>
          </div>
        )}
      />
      {exportMessage && (
        <div className={`statistics-export-message ${exportFailed ? "error" : ""}`}>
          {exportFailed ? <Info size={17} /> : <CheckCircle2 size={17} />} <span>{exportMessage}</span>
        </div>
      )}

      <div className="statistics-toolbar">
        <div>
          <strong>Bộ lọc khoảng thời gian</strong>
          <p>Dữ liệu chỉ thuộc tài khoản đang đăng nhập</p>
        </div>
        <div className="statistics-range-buttons">
          {rangeOptions.map(([value, label]) => (
            <button
              key={value}
              type="button"
              className={range === value ? "active" : ""}
              onClick={() => setRange(value)}
              disabled={loading}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="statistics-time-toolbar">
        <div>
          <strong>Chế độ hiển thị</strong>
        </div>
        <div className="statistics-range-buttons" role="tablist" aria-label="Chế độ thống kê theo thời gian">
          {timeOptions.map(([value, label]) => (
            <button
              key={value}
              type="button"
              role="tab"
              aria-selected={timeMode === value}
              className={timeMode === value ? "active" : ""}
              onClick={() => setTimeMode(value)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="statistics-custom-dates">
        <label>
          {" "}
          Từ ngày
          <input
            type="date"
            value={dateFrom}
            onChange={(event) => {
              setRange("all");
              setDateFrom(event.target.value);
            }}
          />
        </label>
        <label>
          {" "}
          Đến ngày
          <input
            type="date"
            value={dateTo}
            onChange={(event) => {
              setRange("all");
              setDateTo(event.target.value);
            }}
          />
        </label>
        {(dateFrom || dateTo) && (
          <button
            type="button"
            className="statistics-date-clear"
            onClick={() => {
              setDateFrom("");
              setDateTo("");
            }}
          >
            Xóa ngày
          </button>
        )}
      </div>

      {error ? (
        <div className="panel statistics-empty">
          <Info size={42} />
          <h3>Không thể tải thống kê</h3>
          <p>{error}</p>
        </div>
      ) : loading && !statistics ? (
        <div className="panel statistics-empty">
          <RefreshCw size={42} className="spin-icon" />
          <h3>Đang tải thống kê...</h3>
        </div>
      ) : (
        <>
          <div className="stats-grid statistics-summary-grid">
            <StatCard
              icon={FileImage}
              label="Tổng lượt phân tích"
              value={String(total)}
              detail={total ? "Dữ liệu thật" : "Chưa có dữ liệu"}
            />
            <StatCard
              icon={Activity}
              label="Parasitized"
              value={String(parasitized)}
              detail={`${parasitizedRate.toFixed(2)}% kết quả mô hình`}
              tone="red"
            />
            <StatCard
              icon={CheckCircle2}
              label="Uninfected"
              value={String(uninfected)}
              detail={`${uninfectedRate.toFixed(2)}% kết quả mô hình`}
              tone="green"
            />
            <StatCard
              icon={BarChart3}
              label="Độ tin cậy trung bình của mô hình"
              value={averageConfidence == null ? "—" : `${averageConfidence.toFixed(2)}%`}
              detail="Trên các kết quả có độ tin cậy"
              tone="blue"
            />
            <StatCard
              icon={Users}
              label="Tỷ lệ kết quả dự đoán"
              value={`${parasitizedRate.toFixed(2)}% / ${uninfectedRate.toFixed(2)}%`}
              detail="Parasitized / Uninfected; không phải tỷ lệ bệnh thực tế"
              tone="red"
            />
          </div>

          {total === 0 ? (
            <div className="panel statistics-empty">
              <BarChart3 size={55} />
              <h3>Chưa có dữ liệu thống kê</h3>
              <p>Chưa có lượt phân tích thành công thuộc tài khoản trong khoảng thời gian đã chọn.</p>
            </div>
          ) : (
            <StatisticsCharts statistics={statistics} timeMode={timeMode} />
          )}

          {statistics?.disclaimer && (
            <div className="statistics-disclaimer">
              <Info size={18} />
              <span>{statistics.disclaimer}</span>
            </div>
          )}
        </>
      )}
    </>
  );
}
