export const DEMO_APPROVED_LABEL = "Đã phê duyệt hồ sơ demo";

const badges = {
  VERIFIED: { label: "Đã xác minh chuyên môn", tone: "verified" },
  PENDING: { label: "Chờ Admin xác minh", tone: "pending" },
  REJECTED: { label: "Hồ sơ bị từ chối", tone: "locked" },
  REVOKED: { label: "Đã thu hồi xác minh", tone: "locked" },
  UNVERIFIED: { label: "Chưa xác minh chuyên môn", tone: "pending" },
};

export function getDoctorVerification(verification) {
  const status = verification?.verification_status;
  const isApproved = status === "VERIFIED";
  const isDemo = verification?.is_demo === true;
  const canAccess = isApproved && verification.is_active === true &&
    verification.can_access_clinical_features === true;
  const badge = isApproved && isDemo
    ? { label: DEMO_APPROVED_LABEL, tone: "verified" }
    : badges[status] || { label: "Đang kiểm tra trạng thái", tone: "pending" };
  let lockReason = "Hồ sơ cần được Admin xác minh chuyên môn để sử dụng nghiệp vụ.";
  if (!status) lockReason = "Chưa xác nhận được quyền truy cập.";
  else if (isDemo && status === "PENDING") lockReason = "Hồ sơ demo đang chờ Admin xét duyệt.";
  else if (isDemo && status === "REVOKED") lockReason = "Phê duyệt hồ sơ demo đã bị thu hồi.";
  else if (isApproved) lockReason = isDemo
    ? "Nghiệp vụ mô phỏng chỉ được mở trong môi trường DEMO đủ điều kiện."
    : "Tài khoản bác sĩ hiện không có quyền truy cập nghiệp vụ.";
  if (verification?.is_active === false) {
    lockReason = "Tài khoản hoặc hồ sơ đang bị khóa.";
    return { label: "Đã khóa", tone: "locked", isApproved, isDemo, canAccess: false, lockReason };
  }
  if (!isDemo && (status === "REJECTED" || status === "REVOKED")) {
    lockReason = "Xem ghi chú của Admin và bổ sung hồ sơ để gửi lại xét duyệt.";
  }
  return { ...badge, isApproved, isDemo, canAccess, lockReason };
}
