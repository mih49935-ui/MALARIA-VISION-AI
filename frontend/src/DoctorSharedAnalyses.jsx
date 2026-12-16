import { useEffect, useState } from "react";
import { formatReviewDate, getDoctorSharedAnalyses } from "./services/doctorReviewApi.js";
import "./DoctorSharedAnalyses.css";

export default function DoctorSharedAnalyses({ onNavigate }) {
  const [result, setResult] = useState(null);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getDoctorSharedAnalyses(controller.signal).then((data) => {
      if (!controller.signal.aborted) setResult({ items: data.items });
    }, (error) => {
      if (!controller.signal.aborted) setResult({ error: error.message });
    });
    return () => controller.abort();
  }, [revision]);

  return <div className="role-foundation-page doctor-shares">
    <div className="page-header">
      <h1>Kết quả AI được chia sẻ</h1>
      <p>Chỉ hiển thị kết quả có quyền chia sẻ còn hiệu lực.</p>
    </div>
    <button className="doctor-refresh-btn" type="button" disabled={!result} onClick={() => {
      setResult(null);
      setRevision((previous) => previous + 1);
    }}>Làm mới</button>
    {!result ? <p role="status">Đang tải kết quả được chia sẻ…</p> : result.error ? <p role="alert">{result.error}</p>
      : result.items.length === 0 ? <p>Chưa có kết quả AI được chia sẻ.</p>
        : <ul className="doctor-share-list">
          {result.items.map((item) => <li className="doctor-detail-card" key={item.share_id}>
            <h2>Kết quả #{item.analysis_id}</h2>
            <p>{item.prediction} · {item.model_name || "AI"}</p>
            <p>Chia sẻ lúc {formatReviewDate(item.shared_at)}</p>
            {item.request_id && <button className="doctor-refresh-btn" type="button"
              onClick={() => onNavigate(`/doctor/reviews/${item.request_id}`)}>Xem chi tiết kết quả</button>}
          </li>)}
        </ul>}
  </div>;
}
