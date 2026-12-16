# Đặc tả kiến trúc hệ thống — MALARIA VISION AI

## 1. Phạm vi và cách xác minh

Đây là mô tả workspace cục bộ ngày 14/12/2026, lấy từ mã ứng dụng, cấu hình dependency, SQL catalog chỉ đọc và báo cáo nghiệm thu 21.4.3–21.4.5. Khi có khác biệt, metadata `MalariaAI_DB` và hành vi source hiện tại được ưu tiên hơn tài liệu lịch sử. Không truy vấn dữ liệu bệnh nhân.

Đề tài: **“Xây dựng website ứng dụng trí tuệ nhân tạo hỗ trợ phát hiện ký sinh trùng sốt rét qua ảnh hiển vi”.** Phạm vi thực tế là phân loại ảnh đầu vào thành `Parasitized` hoặc `Uninfected`; không phát hiện nhiều tế bào, đếm ký sinh trùng, phân vùng tiêu bản hay chẩn đoán lâm sàng.

## 2. Kiến trúc triển khai

```text
Người dùng / Bác sĩ / Admin
          │ HTTPS/local HTTP, JSON + multipart, Bearer JWT
          ▼
React SPA (Vite) ─────── gọi REST ───────► FastAPI (backend/main.py)
                                                │
                  ┌─────────────────────────────┼───────────────────────┐
                  ▼                             ▼                       ▼
       SQL Server qua pyodbc        MobileNetV2/Keras cục bộ    Thư mục upload riêng
       dbo, 16 bảng nghiệp vụ       checkpoint .keras           ảnh gốc / heatmap
                  │
                  └─────────────────────────────────────────────

FastAPI ── chỉ khi có key, consent và câu hỏi khớp allowlist ──►
          Gemini Developer API / generateContent (ngoại hệ thống)
```

- **Presentation:** React SPA, role layout User/Doctor/Admin, service modules dùng `fetch`, JWT Bearer lưu/quản lý ở frontend. Ở development, Vite phục vụ giao diện; bản build được FastAPI phục vụ từ `frontend/dist` nếu tồn tại. `frontend/src/App.jsx`, `frontend/src/layouts/*`, `frontend/src/services/*`.
- **API/application:** FastAPI, routers theo phân hệ; request validation bằng Pydantic; dependency JWT/RBAC ở `backend/security.py`; giới hạn request bằng ASGI middleware `RequestBodyLimit`.
- **Business services:** module Python theo nghiệp vụ (`auth.py`, `doctor.py`, `user_portal.py`, `professional_reviews.py`, `messaging.py`, `ai_inference.py`, `gradcam_service.py`, `reports.py`, `statistics.py`, `model_evaluation.py`). Module `patients.py` đã bị tháo khỏi ứng dụng; không có router quản lý hồ sơ được đăng ký.
- **Persistence:** `backend/db.py` và các repository/service truy cập SQL Server bằng `pyodbc`, SQL parameterized. SQL schema nghiệp vụ 16 bảng/179 cột. `dbo.sysdiagrams` là bảng công cụ Database Diagrams, không phải thực thể ứng dụng.
- **File store:** ảnh upload chuẩn hóa thành RGB/PNG trong thư mục riêng backend; đường dẫn nội bộ được kiểm tra trước khi trả file. Grad-CAM lưu heatmap/overlay riêng. Database lưu path và metadata; không dùng static public upload route.
- **AI nội bộ:** Keras `MobileNetV2` checkpoint `ai_training/models/malaria_mobilenetv2.keras`; load lazy và cache trong tiến trình. `main.lifespan` đăng ký/đảm bảo model DB bằng `ensure_mobilenetv2_model()`; API phân tích lấy ID bằng `get_mobilenetv2_model_id()`.
- **AI bên ngoài:** Gemini tùy chọn. Backend chỉ chuyển prompt do server chọn từ allowlist giáo dục; user question thô, `share_analysis`, ảnh, hồ sơ và kết quả phân tích không được đưa vào prompt gửi SDK. Không gọi API thật trong phạm vi kiểm thử 21.4.5.

## 3. Công nghệ và phiên bản quan sát được

| Tầng | Công nghệ / phiên bản |
|---|---|
| Backend runtime | Python venv 3.11.9; FastAPI 0.162.7; Uvicorn 0.54.0; Pydantic 2.14.3; Starlette 1.10.0 |
| SQL access | Microsoft SQL Server Developer 16.0.1000.6; ODBC Driver 17 theo source local; `pyodbc` 5.5.0 |
| Backend packages | TensorFlow 2.20.0; NumPy 2.2.6; Pillow 13.0.0; `google-genai` 1.75.0; PyJWT 2.15.1; pwdlib 0.4.2; python-dotenv 1.2.4; openpyxl 3.1.5; ReportLab 5.1.3; python-multipart 0.0.34 |
| Frontend runtime | Node.js 26.13.1; npm 11.20.0 |
| Frontend packages | React/React DOM 19.3.1; Vite 8.3.8; `@vitejs/plugin-react` 6.3.0; React Router không phải dependency khai báo (định tuyến trong `App.jsx`); Recharts 3.11.3; lucide-react 1.73.0; react-markdown 10.1.0; Playwright 1.65.2; oxlint 1.93.0 |
| Huấn luyện/đánh giá | Training venv Python 3.11.9; TensorFlow 2.20.0; TFDS 4.9.10; NumPy 2.2.6; scikit-learn 1.9.1; Matplotlib 3.11.2; seaborn 0.13.2; pandas 3.1.1 |

Phiên bản lấy từ môi trường hiện có (`pip` metadata, `npm ls`) ngày 14/12/2026, không suy ra từ dấu `>=` trong file requirements. Trên workspace có Python hệ thống 3.14.7 nhưng ứng dụng sử dụng Python 3.11.9 trong venv.

## 4. Phân hệ và endpoint chính

| Phân hệ | API thực tế | Quyền chính | Thành phần |
|---|---|---|---|
| Sức khỏe/xác thực | `GET /api/health`, `GET /api/test-db`, `/api/auth/{register,login,me,profile,change-password,logout}` | Health công khai; test DB và auth yêu cầu JWT phù hợp | `main.py`, `auth.py`, `security.py` |
| Schema hồ sơ legacy | `dbo.Patients` và cột snapshot vẫn tồn tại để giữ dữ liệu; `/api/patients` không được đăng ký trong app hiện tại | Không có endpoint CRUD đang hoạt động; không có migration | `DATABASE_DICTIONARY.md`; schema hiện hữu |
| Phân tích AI | `POST /api/ai/predict`, `GET /api/ai/status`, `/model-info` | User/Admin; Doctor bị chặn | `main.py`, `ai_inference.py`, `db.py` |
| Lịch sử/ảnh | `/api/history`, `/api/history/{id}`, `/image`, DELETE history | User/Admin nhưng query theo tài khoản đang đăng nhập | `main.py`, `db.py` |
| Grad-CAM | `POST/GET /api/gradcam/{analysis_id}`, `/image` | User/Admin và kiểm tra quyền sở hữu | `gradcam.py`, `gradcam_service.py`, `gradcam_repository.py` |
| Thống kê/xuất | `/api/statistics`, `/detailed`, `/advanced`; `/api/reports/history/{excel,csv}`, `/statistics/{pdf,excel}`, `/statistics/advanced/{excel,csv}`, `/analysis/{id}/pdf` | User/Admin theo scope tài khoản | `statistics.py`, `reports.py`, `pdf_service.py`, `excel_service.py` |
| Yêu cầu Doctor | `/api/user/doctors`, `/api/user/review-requests` và subroutes | Chỉ User | `user_portal.py` |
| Doctor | `/api/doctor/*`, `/api/doctor/professional-reviews/*` | Doctor; thao tác clinical yêu cầu `require_verified_doctor` và share hợp lệ | `doctor.py`, `professional_reviews.py` |
| Trao đổi | `/api/user/consultations/*`, `/api/doctor/consultations/*` | User sở hữu request; Doctor phải được xác minh và là Doctor được chỉ định | `messaging.py` |
| Thông báo | `/api/{user,doctor,admin}/notifications/*` | Dependency riêng từng role | `notifications.py`, `notification_service.py` |
| Gemini giáo dục | `/api/chat`, `/sessions*`, `/status`, `/test` | User/Admin; cần key, consent, question phù hợp allowlist | `ai_chat.py` |
| Đánh giá mô hình | `/api/model-evaluation/{latest,history,charts/*,{id}}` | Bất kỳ JWT hợp lệ (theo `get_current_user`) | `model_evaluation.py`, repository |
| Admin | `/api/admin/*`, `/api/admin/doctors/*` | Chỉ Admin | `admin.py`, `admin_doctors.py`, `admin_monitoring.py` |

Các route notification và consultation được tạo động theo `role`; ví dụ `/api/user/consultations/{request_id}/messages`. Chi tiết route nguồn: `backend/main.py`, `auth.py`, `doctor.py`, `user_portal.py`, `admin.py`, `admin_doctors.py`, `professional_reviews.py`, `messaging.py`, `notifications.py`, `reports.py`, `statistics.py`, `model_evaluation.py`.

## 5. Luồng dữ liệu nghiệp vụ

1. User đăng ký/đăng nhập → `Users` và `AuthSessions`; JWT Bearer dùng `sub`, `jti`, `iat`, `exp`, `iss`, `aud`; từng request kiểm tra session, hạn và trạng thái tài khoản trong SQL.
2. User upload ảnh → giới hạn byte/MIME/đuôi/kích thước/pixel → EXIF transpose/RGB/resize 224×224/preprocess MobileNetV2 → sigmoid → hai xác suất/lớp → file ảnh được làm sạch → `AnalysisHistory` và audit. Khi lưu SQL thất bại, file vừa tạo được xóa.
3. Grad-CAM là request riêng sau phân tích, dùng ảnh và checkpoint cục bộ, ghi metadata `GradCAMResults`, trả overlay qua route có ownership guard.
4. User chọn Doctor và đồng ý chia sẻ → transaction tạo `AnalysisShares`/`ReviewRequests`; Doctor tiếp nhận/từ chối, tạo nháp/gửi `ReviewResponses`; thông báo/audit phát sinh theo từng workflow.
5. Trao đổi chỉ mở khi request được nhận và chia sẻ còn hiệu lực; tin nhắn lưu `ConsultationMessages`; việc đọc cập nhật `IsRead/ReadAt` và thông báo tương ứng.
6. Xuất báo cáo dựng trên dữ liệu truy vấn theo tài khoản; PDF/Excel/CSV được trả trực tiếp, không ghi report vào DB.

## 6. Điều kiện truy cập và ranh giới trust

- **User:** quản lý tài khoản cá nhân (xem, cập nhật tên, đổi mật khẩu), phân tích ảnh cho chính tài khoản đang đăng nhập, xem/xuất lịch sử, gửi yêu cầu bác sĩ, trò chuyện giáo dục và trao đổi khi review hợp lệ.
- **Doctor:** phải có role Doctor; xem profile/trạng thái có thể trước xác minh, nhưng clinical review, ảnh chia sẻ và consultation cần trạng thái VERIFIED, account/profile hoạt động, chia sẻ còn hiệu lực và đúng Doctor được chỉ định. Hồ sơ `IsDemo` không mở clinical access trong runtime non-DEMO.
- **Admin:** quản lý tài khoản/role, xét duyệt Doctor, dashboard/audit/security/thông báo. Admin không được đọc hội thoại, review private, ảnh hoặc PDF riêng của User chỉ vì có role Admin.
- **Gemini:** actor hệ thống bên ngoài duy nhất trong sơ đồ bối cảnh; không mặc định được gọi. SQL Server, checkpoint MobileNetV2 và hệ thống file là thành phần nội bộ, không phải Actor UML.
- **API legacy:** `POST /api/predict` tồn tại nhưng luôn trả `503` và hướng sang `/api/ai/predict`; không xem là luồng phân tích đang sử dụng.
- **Side effect cần ghi chú:** `GET /api/model-evaluation/latest` có thể insert snapshot vào `ModelEvaluations` (`model_evaluation.py:66–79`).

## 7. Những phần chưa triển khai hoặc chưa được xác nhận

- Không có đánh giá lâm sàng; dataset split theo ảnh, không chứng minh tách theo bệnh nhân; kết quả chỉ phục vụ học tập/nghiên cứu.
- Không có phát hiện/đếm ký sinh trùng hay phân tích toàn tiêu bản, không có model serving phân tán.
- Gemini trực tuyến chưa được gọi trong nghiệm thu 21.4.5; chỉ mock PASS.
- Chưa kiểm thử SQL execution plan do runtime thiếu `SHOWPLAN`; không thay quyền. Chưa chạy benchmark nhiều worker/tải production, Safari/Firefox hoặc thiết bị vật lý.
- Full training request tối đa 10 epoch nhưng log hiện tại ghi epoch 1 xong bị ngắt; lần resume cũng bị `KeyboardInterrupt`. Không ghi nhận đây là quá trình huấn luyện hoàn chỉnh.

## 8. Căn cứ source

- Backend lifespan/routers/security middleware: `backend/main.py:79`, `backend/main.py:90`, `backend/main.py:110`.
- Auth/RBAC/session: `backend/auth.py:95`, `backend/security.py:73`, `backend/security.py:121`, `backend/security.py:175`.
- SQL connection/model registration: `backend/db.py:19`, `backend/db.py:73`, `backend/db.py:315`, `backend/db.py:375`.
- Inference/image pipeline: `backend/ai_inference.py:39`, `backend/ai_inference.py:68`, `backend/ai_inference.py:115`, `backend/ai_inference.py:129`.
- Main client routes: `frontend/src/App.jsx:347`, `frontend/src/layouts/UserLayout.jsx:43`, `frontend/src/layouts/DoctorLayout.jsx:36`, `frontend/src/layouts/AdminLayout.jsx:24`.
- Database inventory: truy vấn catalog chỉ đọc, kết quả 16/179 + sysdiagrams 5; chi tiết tại [DATABASE_DICTIONARY.md](DATABASE_DICTIONARY.md).

Trong lịch sử, db.py lọc theo UserID và đọc trực tiếp AnalysisHistory cùng thông tin mô hình. Không cần JOIN Patients. Chia sẻ qua AnalysisShares và ReviewRequests vẫn phải kiểm tra quyền riêng.
