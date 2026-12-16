import { apiFetch } from "./services/apiFetch.js";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  UserRound,
  ShieldCheck,
  Save,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  BriefcaseMedical,
  GraduationCap,
  Building2,
} from "lucide-react";

import { API_BASE } from "./roleUtils.js";
import { getDoctorVerification } from "./doctorVerification.js";
import "./DoctorProfile.css";

const initialForm = {
  full_name: "",
  specialization: "",
  qualification: "",
  workplace: "",
  years_of_experience: 0,
  biography: "",
};

async function requestProfile(method = "GET", payload, signal) {
  const token = localStorage.getItem("malaria_ai_token");

  if (!token) {
    throw new Error("Phiên đăng nhập không hợp lệ.");
  }

  const response = await apiFetch(
    `${API_BASE}/api/doctor/profile`,
    {
      method,
      signal,
      cache: "no-store",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      ...(payload
        ? { body: JSON.stringify(payload) }
        : {}),
    }
  );

  if (response.status === 401) {

    throw new Error("Phiên đăng nhập đã hết hạn.");
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const detail = data?.detail;

    throw new Error(
      Array.isArray(detail)
        ? detail.map((item) => item.msg).join("; ")
        : typeof detail === "string"
          ? detail
          : `Không thể xử lý hồ sơ. HTTP ${response.status}`
    );
  }

  return data;
}

export default function DoctorProfile({
  account,
  verification,
  onRefresh,
}) {
  const [form, setForm] = useState(initialForm);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const status = getDoctorVerification(verification);
  const profileLocked = verification?.is_active === false || status.isApproved || (!verification && profile?.verification_status === "VERIFIED");

  const accountName = account?.name;
  const profileRequest = useRef(null);
  const loadProfile = useCallback(async () => {
    profileRequest.current?.abort();
    const controller = new AbortController();
    profileRequest.current = controller;
    const { signal } = controller;
    setLoading(true);
    setError("");

    try {
      const data = await requestProfile("GET", undefined, signal);
      if (signal.aborted) return false;
      const currentProfile = data?.profile || null;

      setProfile(currentProfile);

      setForm({
        full_name:
          currentProfile?.full_name ||
          accountName ||
          "",
        specialization:
          currentProfile?.specialization || "",
        qualification:
          currentProfile?.qualification || "",
        workplace:
          currentProfile?.workplace || "",
        years_of_experience:
          currentProfile?.years_of_experience ?? 0,
        biography:
          currentProfile?.biography || "",
      });

      return true;
    } catch (err) {
      if (!signal.aborted) setError(err.message);
      return false;
    } finally {
      if (profileRequest.current === controller) {
        profileRequest.current = null;
        setLoading(false);
      }
    }
  }, [accountName]);

  useEffect(() => {
    const timer = setTimeout(loadProfile, 0);
    return () => { clearTimeout(timer); profileRequest.current?.abort(); profileRequest.current = null; };
  }, [loadProfile]);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));

    setSuccess("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (saving || loading || profileLocked) return;

    setError("");
    setSuccess("");

    const experience = Number(
      form.years_of_experience
    );

    if (!form.full_name.trim()) {
      setError("Vui lòng nhập họ và tên.");
      return;
    }

    if (!form.specialization.trim()) {
      setError("Vui lòng nhập chuyên khoa.");
      return;
    }

    if (
      !Number.isInteger(experience) ||
      experience < 0 ||
      experience > 80
    ) {
      setError(
        "Số năm kinh nghiệm phải từ 0 đến 80."
      );
      return;
    }

    const payload = {
      full_name: form.full_name.trim(),
      specialization: form.specialization.trim(),
      qualification:
        form.qualification.trim() || null,
      workplace:
        form.workplace.trim() || null,
      years_of_experience: experience,
      biography:
        form.biography.trim() || null,
    };

    setSaving(true);

    try {
      await requestProfile(
        profile ? "PUT" : "POST",
        payload
      );

      const refreshed = await loadProfile();

      if (refreshed) {
        setSuccess(
          "Đã lưu hồ sơ chuyên môn thành công."
        );
      } else {
        setSuccess(
          "Đã lưu hồ sơ nhưng chưa tải lại được dữ liệu."
        );
      }

      if (onRefresh) {
        await onRefresh();
      }
    } catch (err) {
      setError(
        err.message ||
          "Không thể lưu hồ sơ chuyên môn."
      );
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="doctor-profile-loading">
        <RefreshCw
          size={30}
          className="spin-icon"
        />
        <h3>Đang tải hồ sơ chuyên môn...</h3>
      </div>
    );
  }

  return (
    <div className="doctor-profile-page">

      <div className="page-header">
        <div>
          <span className="page-eyebrow">
            DOCTOR PROFILE
          </span>

          <h1>Hồ sơ chuyên môn</h1>

          <p>
            Quản lý thông tin chuyên môn và
            đăng ký xác minh tài khoản bác sĩ.
          </p>
        </div>
      </div>

      <section className="dp-account-card">

        <div className="dp-avatar">
          <UserRound size={32} />
        </div>

        <div className="dp-account-info">
          <h2>
            {profile?.full_name ||
              accountName ||
              "Tài khoản bác sĩ"}
          </h2>

          <p>{account?.email}</p>
          <span>Không gian làm việc bác sĩ</span>
        </div>

        <div
          className={`dp-status ${
            status.canAccess
              ? "dp-verified"
              : "dp-pending"
          }`}
        >
          <ShieldCheck size={17} />

          {status.label}
        </div>

      </section>

      <section className="dp-notice">
        <ShieldCheck size={23} />

        <div>
          <strong>
            {status.isDemo ? "Quy trình xét duyệt hồ sơ demo" : "Quy trình xác minh chuyên môn"}
          </strong>

          {status.isDemo ? <p>{status.canAccess ? "Hồ sơ được phép thực hiện nghiệp vụ mô phỏng trong DEMO." : status.lockReason}</p> : <p>
            Hồ sơ cần được Admin kiểm tra và
            xác minh trước khi tài khoản được
            phép sử dụng các nghiệp vụ chuyên môn.
            Việc lưu hồ sơ không đồng nghĩa với
            việc đã được xác minh.
          </p>}
        </div>
      </section>

      {error && (
        <div className="dp-error" role="alert">
          <AlertCircle size={20} />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="dp-success" role="status">
          <CheckCircle2 size={20} />
          <span>{success}</span>
        </div>
      )}

      {verification?.verification_note && (
        <section className="dp-notice">
          <AlertCircle size={22} />

          <div>
            <strong>{status.isDemo ? "Ghi chú xét duyệt" : "Ghi chú xác minh"}</strong>
            <p>
              {verification.verification_note}
            </p>
          </div>
        </section>
      )}

      <form
        className="dp-form-card"
        onSubmit={handleSubmit}
      >
        <div className="dp-section-heading">

          <BriefcaseMedical size={25} />

          <div>
            <h2>Thông tin chuyên môn</h2>
            <p>
              Vui lòng cung cấp thông tin
              chính xác và đầy đủ.
            </p>
          </div>

        </div>

        {profileLocked && (
          <div className="dp-notice">
            {status.label}. Liên hệ Admin nếu cần thay đổi thông tin chuyên môn.
          </div>
        )}

        <fieldset
          className="dp-fieldset"
          disabled={saving || profileLocked}
        >
          <div className="dp-form-grid">

            <div className="dp-field">
              <label htmlFor="dp-full-name">
                <UserRound size={17} />
                Họ và tên *
              </label>

              <input
                id="dp-full-name"
                name="full_name"
                value={form.full_name}
                onChange={handleChange}
                placeholder="Nhập họ và tên"
                maxLength={150}
                required
              />
            </div>

            <div className="dp-field">
              <label htmlFor="dp-specialization">
                <BriefcaseMedical size={17} />
                Chuyên khoa *
              </label>

              <input
                id="dp-specialization"
                name="specialization"
                value={form.specialization}
                onChange={handleChange}
                placeholder="Nhập chuyên khoa"
                maxLength={200}
                required
              />
            </div>

            <div className="dp-field">
              <label htmlFor="dp-qualification">
                <GraduationCap size={17} />
                Bằng cấp / Chứng chỉ
              </label>

              <input
                id="dp-qualification" required
                name="qualification"
                value={form.qualification}
                onChange={handleChange}
                placeholder="Nhập trình độ chuyên môn"
                maxLength={200}
              />
            </div>

            <div className="dp-field">
              <label htmlFor="dp-workplace">
                <Building2 size={17} />
                Đơn vị công tác
              </label>

              <input
                id="dp-workplace" required
                name="workplace"
                value={form.workplace}
                onChange={handleChange}
                placeholder="Tên cơ sở y tế"
                maxLength={250}
              />
            </div>

            <div className="dp-field">
              <label htmlFor="dp-experience">
                Số năm kinh nghiệm
              </label>

              <input
                id="dp-experience"
                type="number"
                name="years_of_experience"
                min="0"
                max="80"
                step="1"
                value={form.years_of_experience}
                onChange={handleChange}
                required
              />
            </div>

            <div className="dp-field dp-full-width">
              <label htmlFor="dp-biography">
                Giới thiệu chuyên môn
              </label>

              <textarea
                id="dp-biography" required maxLength={5000}
                name="biography"
                rows={6}
                value={form.biography}
                onChange={handleChange}
                placeholder="Giới thiệu kinh nghiệm, lĩnh vực nghiên cứu và chuyên môn..."
              />
            </div>

          </div>
        </fieldset>

        <div className="dp-form-footer">

          <button
            type="button"
            className="dp-secondary-btn"
            onClick={loadProfile}
            disabled={saving}
          >
            <RefreshCw size={17} />
            Làm mới
          </button>

          {!profileLocked && (
            <button
              type="submit"
              className="dp-primary-btn"
              disabled={saving}
            >
              {saving ? (
                <RefreshCw
                  size={18}
                  className="spin-icon"
                />
              ) : (
                <Save size={18} />
              )}

              {saving
                ? "Đang lưu hồ sơ..."
                : profile
                  ? "Cập nhật và gửi lại xét duyệt"
                  : "Lưu và gửi xét duyệt"}
            </button>
          )}

        </div>

      </form>

      <section className="dp-disclaimer">
        <ShieldCheck size={18} />

        <p>
          MALARIA VISION AI là hệ thống hỗ trợ
          nghiên cứu và tham khảo. Kết quả phân
          tích AI không thay thế chẩn đoán y khoa.
        </p>
      </section>

    </div>
  );
}
