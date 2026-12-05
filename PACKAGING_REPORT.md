# BÁO CÁO ĐÓNG GÓI — BƯỚC 17.3.1

Ngày: 05/12/2026

## 1. Phạm vi

Bước 17.3.1 chuẩn bị tài liệu, schema SQL, cấu hình và danh sách kiểm tra trước khi tạo repository GitHub duy nhất.

Chưa thực hiện: tạo GitHub repository, git init/commit/push, công khai mã nguồn, Word, UML hoặc Bước 18.

## 2. Kết quả tổng hợp

| Nhóm | PASS | FAIL | NOT TESTED |
|---|---:|---:|---:|
| Tài liệu đóng gói | 2 | 0 | 0 |
| Schema SQL | 3 | 0 | 0 |
| Model/config | 4 | 0 | 0 |
| Build/runtime | 6 | 0 | 0 |
| Git/bảo mật | 2 | 0 | 3 |

Không có FAIL phát sinh trong bước đóng gói.

## 3. File đã tạo hoặc chỉnh sửa

### Tài liệu

- `README.md` — tài liệu chuyên nghiệp bằng tiếng Việt.
- `SETUP_GUIDE.md` — hướng dẫn cài đặt Windows, SQL, Python, Node.js, Gemini và backend.
- `database/README.md` — mô tả thư mục database và giới hạn dữ liệu.

### Database

- `database/schema.sql` — schema tạo `MalariaAI_DB` mới với 9 bảng, khóa chính, khóa ngoại, constraint, index và không dữ liệu mẫu.

### Script kiểm thử nội bộ

- `backend/_step17_3_cleanup_test_db.py`
- `backend/_step17_3_verify_cleanup.py`

## 4. Schema SQL

Bảng trong schema:

1. Users
2. AIModels
3. Patients
4. AnalysisHistory
5. GradCAMResults
6. ModelEvaluations
7. ChatSessions
8. ChatMessages
9. AuditLogs

Schema không:

- Chứa PasswordHash thật.
- Chứa tài khoản thật hoặc bệnh nhân thật.
- Chứa API key, JWT secret hoặc mật khẩu SQL.
- Chạy `DROP DATABASE`.
- Xóa dữ liệu trong `MalariaAI_DB` hiện tại.

Đã tạo và chạy schema trên database thử nghiệm riêng `MalariaAI_DB_SCHEMA_TEST`, xác nhận 9 bảng, sau đó dọn database thử nghiệm. Database chính vẫn là `MalariaAI_DB`.

## 5. MobileNetV2

Checkpoint: `ai_training/models/malaria_mobilenetv2.keras`
Dung lượng: 9,642,060 byte (xấp xỉ 9.20 MiB).
SHA-256: `550C19053A39FDD0A3DBC19E2FD75BF69BF371400C7FB594EFA7DEE67402AFFF`

Đã load checkpoint bằng TensorFlow; kết quả load thành công và không huấn luyện lại.

Nhãn:

- `Parasitized`
- `Uninfected`

Đầu vào:

- `224×224×3`
- RGB
- Ngưỡng `0.5`
- Sigmoid output `>=0.5` là `Uninfected`, ngược lại là `Parasitized`

Metric thực tế đã có trong báo cáo đánh giá:

- Accuracy: 92.7207%
- Parasitized precision: 95.3854%
- Parasitized recall: 89.5177%
- Parasitized F1: 92.3585%
- Test samples: 4,135

Checkpoint khoảng 9.20 MiB có thể đính kèm vào repository nếu GitHub còn giới hạn lưu trữ cho lộ trình này. Nếu vượt giới hạn, phát hành qua GitHub Releases hoặc lưu trữ artifact riêng.

## 6. Cấu hình và bảo mật

- `backend/.env.example` có giá trị placeholder an toàn.
- `.gitignore` loại `.env`, `.venv`, `venv`, `node_modules`, `dist`, cache, backup SQL, uploads và dữ liệu bệnh nhân.
- Không ghi giá trị bí mật thật vào tài liệu mới.
- Không tải `.env` hoặc dữ liệu bệnh nhân lên repository.
- Không commit hoặc push.

Workspace hiện không có thư mục Git `.git`, nên chưa thể kiểm tra toàn bộ file đang tracked hoặc lịch sử Git. Việc này phải kiểm tra lại ngay sau khi tạo repository.

## 7. Kiểm thử cuối

| Mã | Kiểm tra | Kết quả | Trạng thái |
|---|---|---|---|
| P17.3.1-01 | Python compile | Backend và ai_training compile thành công | PASS |
| P17.3.1-02 | npm build | Vite build thành công | PASS |
| P17.3.1-03 | SQL Server | `MalariaAI_DB` kết nối thành công | PASS |
| P17.3.1-04 | API health | HTTP trả status ok | PASS |
| P17.3.1-05 | Model load | TensorFlow load checkpoint thành công | PASS |
| P17.3.1-06 | Schema thử nghiệm | Tạo riêng 9 bảng và dọn thành công | PASS |
| P17.3.1-07 | Backend duy nhất | Một listener trên cổng 8000 | PASS |
| P17.3.1-08 | Tính nhạy cảm tài liệu | Tài liệu mới dùng placeholder, không chứa giá trị bí mật | PASS |
| P17.3.1-09 | Git tracked/history | Không có Git repository trong workspace | NOT TESTED |
| P17.3.1-10 | Quét secret toàn workspace | Không quét được file `.env`/secret thật theo hướng không hiển thị secret; chưa có Git history | NOT TESTED |
| P17.3.1-11 | Dữ liệu bệnh nhân/backup | Đã loại khỏi phạm vi commit bằng `.gitignore`, không chạy restore hoặc dọn dữ liệu thật | NOT TESTED |

## 8. Dung lượng dự kiến repository

Ước tính file ứng dụng không nằm trong thư mục loại trừ: khoảng 20.18 MiB.

Ước tính này chưa phải kích thước Git cuối cùng vì:

- Không có Git repository để tính tracked size và .gitignore resolution.
- Có thể cần loại hoặc lưu riêng checkpoint/dataset theo quy tắc GitHub.
- Không tính file trong `.venv`, `node_modules`, `dist`, backup SQL, upload và TFDS cache theo phạm vi loại trừ.

## 9. Danh sách file/ thư mục không đưa lên GitHub

- `backend/.env`
- `backend/.venv/`, `.venv/`
- `frontend/node_modules/`
- `frontend/dist/`
- `backups/*.bak`
- `backend/uploads/`
- `ai_training/tfds_data/`
- `__pycache__/`, cache, log, file tạm
- Dataset đầy đủ và ảnh bệnh nhân thật

## 10. Vấn đề cần xử lý trước push

1. Khởi tạo Git repository nếu chọn một repository duy nhất.
2. Kiểm tra `git status`, `git ls-files` và lịch sử Git trước commit.
3. Xác nhận không có `.env` hoặc secret trong tracked files.
4. Quyết định checkpoint qua repository hay GitHub Releases.
5. Loại toàn bộ backup database và dữ liệu upload khỏi repository.
6. Kiểm tra lại dung lượng Git sau lần commit đầu.
7. Không push cho tới khi người nộp xác nhận xong bước 17.3.1.

## 11. Hạn chế

- Không khẳng định giá trị chẩn đoán lâm sàng.
- Không đưa toàn bộ dataset lên GitHub.
- Không thay database thật.
- Không huấn luyện lại AI.
- Không tạo repository, commit, push hoặc công khai mã nguồn.
