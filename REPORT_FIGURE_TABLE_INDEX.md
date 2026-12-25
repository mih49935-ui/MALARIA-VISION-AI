# Chỉ mục đề xuất hình, bảng và phụ lục báo cáo

Đây là chỉ mục biên tập để dựng báo cáo Chương 3/Chương 4 và vẽ sơ đồ StarUML; không khẳng định các file `.mdj` StarUML đã được dựng sẵn. `dbo.sysdiagrams` là bảng hỗ trợ Database Diagrams, không đưa vào mô hình nghiệp vụ.

| ID | Tiêu đề/caption đề xuất | Nguồn nội dung |
|---|---|---|
| Hình 1 | Sơ đồ ngữ cảnh MALARIA VISION AI và các hệ thống ngoài (Gemini API, SMTP Mail Server) | `SYSTEM_ARCHITECTURE_SPEC.md` |
| Hình 2 | Kiến trúc triển khai React (36 mục theo 3 vai trò), FastAPI (113 API), SQL Server, model artifacts | `SYSTEM_ARCHITECTURE_SPEC.md` |
| Hình 3 | BFD phân rã chức năng cổng chung + 13 mục User, 10 mục Doctor, 13 mục Admin | `BFD_SPEC.md` |
| Hình 4 | Use Case toàn hệ thống (`UC-01`…`UC-24`, bỏ `UC-04`) | `USE_CASE_SPEC.md` |
| Hình 5–8 | Use Case theo actor: User, Doctor, Admin và hệ thống ngoài (Gemini, SMTP) | `USE_CASE_SPEC.md` |
| Hình 9–25 | Sequence flows `SD-01`…`SD-17` (bao gồm `SD-16` Quên mật khẩu OTP và `SD-17` Admin Operations) | `SEQUENCE_DIAGRAM_SPEC.md` |
| Hình 26 | Class/package diagram: lớp Python thực tế và 17 thực thể miền tách biệt | `CLASS_DIAGRAM_SPEC.md` |
| Hình 27 | ER/database diagram 17 bảng nghiệp vụ (`schema.sql` / `MalariaAI_DB_DEMO`; ghi chú `MalariaAI_DB` 16 bảng) | `DATABASE_DICTIONARY.md` |
| Hình 28 | Pipeline MobileNetV2 preprocessing → prediction → lưu lịch sử theo `UserID` | `AI_MODEL_SPEC.md` |
| Hình 29 | Grad-CAM (`Conv_1`, `gradcam-v1`) generation and private access flow | `AI_MODEL_SPEC.md`, `SEQUENCE_DIAGRAM_SPEC.md` |
| Hình 30 | Luồng Gemini education-only, privacy boundary và mock testing | `AI_MODEL_SPEC.md` |
| Bảng 1 | Thành phần công nghệ và phiên bản runtime thực tế | `SYSTEM_ARCHITECTURE_SPEC.md` |
| Bảng 2 | Đặc tả Use Case, Actor và quyền RBAC | `USE_CASE_SPEC.md` |
| Bảng 3 | Data dictionary: 17 bảng / 188 cột (`MalariaAI_DB_DEMO` & `schema.sql`) và đối chiếu `MalariaAI_DB` (16/179) | `DATABASE_DICTIONARY.md` |
| Bảng 4 | Chỉ số đánh giá MobileNetV2 và confusion matrix | `AI_MODEL_SPEC.md` |
| Bảng 5 | Ma trận kiểm thử PASS / FAIL / NOT TESTED tổng hợp | `TESTING_SUMMARY.md`, `FINAL_RELEASE_REVIEW_REPORT.md` |
| Phụ lục A | SQL metadata: PK / FK / index / CHECK / DEFAULT / bội số quan hệ | `DATABASE_DICTIONARY.md`, `CLASS_DIAGRAM_SPEC.md` |
| Phụ lục B | Hạn chế, đối chiếu phạm vi và kết quả kiểm thử hồi quy | `TESTING_SUMMARY.md`, `PASSWORD_RESET_REPORT.md` |

## Quy ước quan trọng khi dựng hình báo cáo

- **Vai trò & menu:** User gồm 13 mục (`UserLayout.jsx`), Doctor gồm 10 mục (`DoctorLayout.jsx`), Admin gồm 13 mục (`AdminLayout.jsx`). Giao diện `/login` đã loại bỏ nút *"Quên mật khẩu?"* (chỉ giữ Email, Mật khẩu, nút hiện/ẩn mật khẩu), trong khi `PasswordRecovery`, route `/forgot-password` và API OTP vẫn được giữ nguyên trong mã nguồn.
- **Không còn quản lý bệnh nhân độc lập:** Bảng `dbo.Patients` và các cột `Patient*` trên `dbo.AnalysisHistory` chỉ thể hiện trên sơ đồ vật lý kèm ghi chú `{legacy schema — không còn API hoạt động}`.
- **Phân biệt Database:** Ghi rõ `MalariaAI_DB` chính (16 bảng / 179 cột + `sysdiagrams` 5 cột, giữ nguyên) và `MalariaAI_DB_DEMO` / gói `MalariaAI_Package` (17 bảng / 188 cột, bổ sung `dbo.PasswordResetTokens`).
- **Tác nhân ngoài:** Gemini API và Gmail SMTP được ghi nhận trạng thái `NOT TESTED` ở môi trường thật (chỉ kiểm thử mock/fixture).
