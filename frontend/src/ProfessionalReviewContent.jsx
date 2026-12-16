import { formatReviewDate, reviewResults } from "./services/doctorReviewApi.js";

export default function ProfessionalReviewContent({ review }) {
  return (
    <dl>
      {review.doctor_name && <div><dt>Bác sĩ nhận xét</dt><dd>{review.doctor_name}{review.specialization && ` · ${review.specialization}`}</dd></div>}
      <div><dt>Thời gian gửi</dt><dd>{formatReviewDate(review.sent_at)}</dd></div>
      <div><dt>Chất lượng hình ảnh</dt><dd>{review.image_quality || "—"}</dd></div>
      <div><dt>Đánh giá kết quả AI</dt><dd>{review.ai_assessment || "—"}</dd></div>
      <div><dt>Mức độ phù hợp</dt><dd>{reviewResults[review.review_result] || "—"}</dd></div>
      <div><dt>Nhận xét chuyên môn</dt><dd>{review.comments}</dd></div>
      <div><dt>Khuyến nghị kiểm tra bổ sung</dt><dd>{review.recommendation || "—"}</dd></div>
    </dl>
  );
}
