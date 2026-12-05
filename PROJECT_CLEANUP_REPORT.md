# BÁO CÁO DỌN DẸP VÀ TỐI ƯU — BƯỚC 17.2

Ngày: 05/12/2026

## 1. Phạm vi

Bước 17.2 chỉ thực hiện rà soát, code splitting, dọn artifact không nghiệp vụ, chuẩn bị .gitignore/.env.example và kiểm thử sau tối ưu.

Không thay đổi database, huấn luyện lại AI, thay checkpoint, tạo kết quả dự đoán giả, commit, push hoặc thay đổi lịch sử Git.

## 2. Kết quả tổng hợp

| Nhóm | PASS | FAIL | NOT TESTED |
|---|---:|---:|---:|
| Build và bundle | 5 | 0 | 0 |
| Backend/API | 5 | 0 | 1 |
| Giao diện browser | 3 | 0 | 0 |
| Bảo mật/Git | 3 | 0 | 2 |

## 3. Tối ưu bundle

| Kích thước | Trước 17.2 | Sau 17.2 |
|---|---:|---:|
| JavaScript chính | 982.74 KB | 265.92 KB |
| CSS chính | 95.46 KB | 33.37 KB |
| Cảnh báo chunk >500 KB | Có | Không |
| Chart chunk | Gộp trong bundle chính | 483.27 KB (lazy)
| AIChat chunk | Gộp trong bundle chính | 124.85 KB (lazy) |
| Dashboard chunk | Gộp trong bundle chính | 13.23 KB (lazy) |
| Patients chunk | Gộp trong bundle chính | 14.94 KB (lazy) |
| History chunk | Gộp trong bundle chính | 20.22 KB (lazy) |
| AdminDashboard chunk | Gộp trong bundle chính | 12.61 KB (lazy) |

JavaScript chính giảm khoảng 716.82 KB, tương đương 72.9%.

Đã dùng React lazy/Suspense cho các trang và component: AIChat, Settings, Dashboard, Patients, History, Grad-CAM, ModelEvaluation, StatisticsCharts và các tab Admin.

## 4. Rà soát backend

- Đã dùng context manager đóng kết nối SQL Server.
- MobileNetV2 giữ cache model trong bộ nhớ theo cơ chế `_model` hiện có; không thay checkpoint.
- Gemini đã có timeout, retry và phân loại lỗi timeout/quá tải/API key/model.
- Không phát hiện route `/api/history/{analysis_id}` trùng trong mã nguồn hiện hành.
- OpenAPI được kiểm tra: không phát hiện Duplicate Operation ID.
- Health và `/api/test-db` đều trả trạng thái thành công.

## 5. File đã sửa hoặc thêm

- `frontend/src/App.jsx` — lazy loading/Suspense.
- `frontend/src/AdminDashboard.jsx` — lazy loading các tab Admin.
- `.gitignore` — loại secret, môi trường, cache, backup, uploads và artifact.
- `backend/.env.example` — template cấu hình an toàn.
- `backend/_step17_2_cleanup_test_data.py` — script dọn dữ liệu Playwright riêng.
- `TEST_REPORT.md` — ghi kết quả Bước 17.2.

## 6. Danh sách file đã dọn

Đã xóa sau khi phân loại:
- `backend/main_step14_backup.py`
- Backup code `reports.py.step14_5.bak`, `reports.py.step14_6.bak`, `requirements.txt.step14_5.bak`
- Backup tài liệu `TEST_REPORT.md.step14_5.bak`, `TEST_REPORT.md.step14_6.bak`
- Backup History/History.css/historyApi ở bước 14.
- Log uvicorn, nếu không còn được tiến trình tạo.
- Screenshot kiểm thử `frontend/step12-*` và `frontend/step13-*`.

Không xóa:
- Toàn bộ backup SQL Server trong `backups/`.
- `ai_training/models/malaria_mobilenetv2.keras`.
- Dataset và `tfds_data/`.
- `backend/uploads/` và ảnh phân tích/Grad-CAM.
- Kết quả huấn luyện, JSON, CSV, biểu đồ đánh giá.
- Các script `_step16_*` và script kiểm thử còn hữu ích.

## 7. Phân loại GitHub

Loại khỏi phạm vi commit:
- `.env`, `.venv`, `venv`, `node_modules`, `dist`, `__pycache__`, cache và log.
- `backups/*.bak`, `backend/uploads/`, dữ liệu bệnh nhân và ảnh tải lên.
- `ai_training/tfds_data/` và dataset cache.
- Screenshot, Playwright report/test-results và file tạm.

Cần lưu trữ riêng:
- Database backup.
- Dataset huấn luyện và TFDS cache.
- Checkpoint MobileNetV2 nếu GitHub quá giới hạn lưu trữ; khuyến nghị GitHub Release hoặc artifact object storage.
- Ảnh bệnh nhân và kết quả phân tích thật.

Checkpoint hiện tại có kích thước 9,642,060 byte (xấp xỉ 9.20 MiB), có thể lưu kèm repository trong quy mô cá nhân nhưng không nên đặt backup database/dữ liệu bệnh nhân vào Git.

## 8. Kiểm thử sau tối ưu

PASS:
- Python compile toàn `backend` và `ai_training`.
- Vite build production thành công, không cảnh báo chunk >500 KB.
- Playwright desktop/tablet/mobile 3/3 pass.
- `/api/health` HTTP thành công.
- `/api/test-db` kết nối `MalariaAI_DB`.
- OpenAPI không có duplicate operation ID được phát hiện.
- Chỉ còn một backend FastAPI trên cổng 8000.
- Không thay đổi checkpoint.

NOT TESTED:
- Test tracked-by-Git đầy đủ vì workspace hiện không có Git repository `.git`.
- So sánh dữ liệu SQL thời điểm trước/sau toàn bộ tối ưu chưa thực hiện snapshot delta ngoài backup.
- Tải ảnh với nhãn Parasitized/Uninfected không được thêm vì yêu cầu không tạo dữ liệu giả.
- Revoke JWT đa tiến trình/load balancer chưa thay đổi.

## 9. Hạn chế

- Không có repository Git trong workspace hiện tại nên không thể liệt kê tracked files hoặc chạy `git rm --cached`.
- Không thay cấu trúc database hay dữ liệu thật.
- Không huấn luyện lại MobileNetV2.
- Không kết luận mô hình có giá trị chẩn đoán lâm sàng.
