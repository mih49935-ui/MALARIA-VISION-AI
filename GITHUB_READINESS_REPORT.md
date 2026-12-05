# BÁO CÁO SẴN SÀNG ĐƯA LÊN GITHUB — BƯỚC 17.4.2

Ngày rà soát: 05/12/2026
Repository dự kiến: `https://github.com/mih49935-ui/MALARIA-VISION-AI.git`
Trạng thái repository: Private (theo thông tin người dùng)

## 1. Tóm tắt

| Nhóm kiểm tra | PASS | FAIL | NOT TESTED |
|---|---:|---:|---:|
| Git/status/ignore | 8 | 0 | 1 |
| Secret và dữ liệu nhạy cảm | 7 | 0 | 2 |
| `_step*.py` và script kiểm thử | 4 | 0 | 0 |
| Schema/database | 4 | 0 | 0 |
| Model/dung lượng | 5 | 0 | 1 |

Không phát hiện FAIL cần dừng GitHub upload. Một số lịch sử Git và giấy phép phân phối mô hình/dataset cần xác nhận lại trước công khai.

## 2. Trạng thái Git

- Workspace đã có Git và nhánh `main`.
- Không có commit nào trong repository hiện tại.
- Không có file nào đang ở trạng thái staged.
- Không thực hiện `git add`, `git commit`, `git push`.
- Repository Private chưa được thay đổi hoặc công khai.

## 3. File dự kiến được Git theo dõi

Danh sách candidate hiện tại sau `.gitignore`:

- Tài liệu: `README.md`, `SETUP_GUIDE.md`, `TEST_REPORT.md`, `PACKAGING_REPORT.md`, `PROJECT_CLEANUP_REPORT.md`, `GITHUB_READINESS_REPORT.md`.
- Backend: mã nguồn FastAPI, requirements và `.env.example`.
- Frontend: mã nguồn React/Vite, package manifests, Playwright spec và assets giao diện.
- AI: checkpoint chính, script prepare/train/evaluate và kết quả đánh giá đã có.
- Database: `database/schema.sql` và các migration hiện có.

Không phát hiện file `.env` thật trong candidate Git. Không phát hiện `.venv`, `node_modules`, `dist`, backup `.bak`, `.mdf`, `.ldf`, dữ liệu upload hoặc TFDS cache trong candidate.

## 4. Cập nhật `.gitignore`

Đã bổ sung/rà soát các quy tắc:

- `.env`, `.env.*`, trừ `.env.example`.
- `.venv/`, `venv/`, `node_modules/`, `dist/` và cache Python/Node.
- `*.log`, `*.tmp`, `*.temp`, `*.bak`, `*.mdf`, `*.ldf`.
- `backups/`, `backend/uploads/`, `ai_training/tfds_data/`.
- Screenshot `frontend/step*-*.png`.
- Internal helper `backend/_*.py`.
- Trial checkpoint `ai_training/outputs/*.keras`.

Checkpoint chính `ai_training/models/malaria_mobilenetv2.keras` không bị ignore.

## 5. Rà soát bí mật và dữ liệu nhạy cảm

PASS:

- `.env` thật tồn tại tại workspace nhưng không nằm trong candidate Git và đã bị `.gitignore`.
- `.env.example` chỉ chứa placeholder an toàn.
- Không phát hiện email thật trong candidate Git.
- Không phát hiện tiền tố JWT trong candidate Git.
- Không phát hiện database backup trong candidate Git.
- Không phát hiện screenshot `step10-*` trong candidate Git.
- Không phát hiện thư mục patient upload trong candidate Git.
- Không phát hiện `node_modules`, `.venv`, `dist`, log hoặc TFDS cache trong candidate Git.

NOT TESTED:

- Nội dung lịch sử Git cũ: repository hiện chưa có commit.
- Giấy phép/quyền phân phối dataset NIH và checkpoint: cần xác nhận license/citation trước công khai.

## 6. Script `_step*.py`

Các file `backend/_step*.py` và helper `backend/_*.py` được giữ nguyên trên workspace nhưng đã được ignore khỏi phạm vi upload. Lý do:

- Một số script có email tài khoản thật hoặc đường dẫn/migration/workspace nội bộ.
- Một số script tạo hoặc xác minh backup SQL Server.
- Một số script thay đổi dữ liệu/schema trong lần kiểm thử trước.

File không bị xóa. Không upload:

- `backend/_step10_schema_verify.py`
- Các script `backend/_step16*.py`
- Các script `backend/_step17*.py`
- Script helper `backend/_github_readiness_scan.py`

Script Playwright `frontend/step10-patient-full.spec.cjs` được giữ vì chỉ dùng email và mật khẩu test tự sinh; không chứa tài khoản hoặc bí mật thật.

## 7. Schema SQL

PASS:

- `database/schema.sql` tạo `MalariaAI_DB` nếu chưa tồn tại.
- Không có `DROP DATABASE` hoặc `DROP TABLE` trong schema hiện có.
- Không có `INSERT INTO` dữ liệu bệnh nhân trong schema.
- Không chứa PasswordHash thật.
- Không chứa tài khoản thật.
- Không chứa khóa API, JWT secret hoặc mật khẩu SQL.

Schema hiện gồm 9 bảng: Users, AIModels, Patients, AnalysisHistory, GradCAMResults, ModelEvaluations, ChatSessions, ChatMessages và AuditLogs.

## 8. Mô hình MobileNetV2

Checkpoint giữ nguyên:

- `ai_training/models/malaria_mobilenetv2.keras`
- Dung lượng: 9,642,060 byte (xấp xỉ 9.20 MiB).
- SHA-256: đã ghi trong báo cáo đóng gói trước đó.
- Không huấn luyện lại hoặc thay checkpoint.

Trial checkpoint `ai_training/outputs/mobilenetv2_trial_best.keras` không nằm trong candidate Git và vẫn giữ nguyên trong workspace.

Phân phối đề xuất:

- Checkpoint có thể đính kèm repository nếu dung lượng và giới hạn GitHub cho phép.
- Khi công khai, nên thêm citation và xác nhận license cho checkpoint/dataset.
- Không upload thư mục `ai_training/tfds_data`.

## 9. Dung lượng candidate Git

- Số candidate: 113 file.
- Tổng dung lượng: 11,245,480 byte (xấp xỉ 10.72 MiB).
- Không có file candidate riêng lẻ từ 10 MiB trở lên.

Giới hạn chính là checkpoint dưới 10 MiB và số lượng file, không phát hiện candidate quá lớn trong lần rà soát này.

## 10. File được giữ/loại

### Giữ trong workspace và dự kiến Git

- Mã nguồn frontend/backend/ai_training.
- `README.md`, `SETUP_GUIDE.md`, reporting và packaging report.
- `schema.sql` và migration.
- Checkpoint chính MobileNetV2.
- Package manifests và lockfile.
- `backend/.env.example`.
- Các kết quả đánh giá công khai không chứa dữ liệu bệnh nhân.

### Loại khỏi candidate Git

- `backend/.env`.
- `.venv`, `venv`, `node_modules`, `dist`.
- `backups/*.bak`, `*.mdf`, `*.ldf`.
- `backend/uploads/`.
- `ai_training/tfds_data/`.
- Screenshot kiểm thử.
- Log/cache/temp/Python cache.
- Trial checkpoint trong thư mục output.
- Toàn bộ `backend/_*.py` helper nội bộ.

### Giữ riêng ngoài Git

- Database backup.
- Dữ liệu/ảnh bệnh nhân thật.
- TFDS dataset/cache.
- Môi trường Python và Node.
- Log uvicorn và kết quả chạy nội bộ.

## 11. Vấn đề chưa xử lý trước khi upload

1. Repository chưa có commit; cần commit lần đầu sau khi git add thủ công.
2. Không có giấy phép repository; chưa xác nhận license cho checkpoint/dataset/training output.
3. Cần chạy lại `git add -n`/dry-run trước commit nếu repository được khởi tạo trong tương lai.
4. Cần kiểm tra lịch sử commit sau mỗi commit đầu; repository hiện không có lịch sử.
5. Không công khai repository cho đến khi người nộp xác nhận `.env`, `.bak`, upload và helper `_step*` đều không nằm trong staged files.

## 12. Xác nhận bước 17.4.2

- Không chạy `git add`.
- Không chạy `git commit`.
- Không chạy `git push`.
- Không thay đổi database hoặc checkpoint.
- Không huấn luyện lại AI.
- Không thay đổi chức năng hoặc giao diện ứng dụng.

## 13. Kết quả thực tế — Bước 17.4.3

Ngày thực hiện: 05/12/2026

### Tình trạng staging

- Đã chạy `git add -A` để stage các file an toàn.
- Đã unstage `test.txt` vì là file scratch không cần GitHub.
- Hiện có 111 staged files.
- Tổng dung lượng staged: 1,253,272 byte (khoảng 1.20 MiB).
- Không có staged file riêng lẻ đạt từ 10 MiB trở lên.
- Không stage checkpoint `.keras`, `.env`, `.bak`, `.mdf`, `.ldf`, helper `_*.py`, TFDS cache, uploads hoặc screenshot.

### Git identity và remote

- `git user.name` đã được cấu hình.
- `git user.email` đã được cấu hình.
- Đã cấu hình `origin` trỏ tới repository dự kiến; không chạy push.
- Repository hiện chưa có commit.

### Quyền phân phối

PASS — đã xác minh nguồn và cân nhắc quyền:

- NLM/NIH cung cấp trang Malaria Screener và dữ liệu de-identified 27,558 cell images. Tuy nhiên source mirror Kaggle ghi license là Unknown; repository không upload dataset và không stage dữ liệu raw.
- TensorFlow Models ghi MobileNetV2/pretrained implementation trong nguồn có Apache License 2.0 cho implementation/models; quyền riêng của checkpoint huấn luyện sau đó chưa được xác minh bằng license cụ thể.
- Theo nguyên tắc thận trọng, `ai_training/models/malaria_mobilenetv2.keras` đã được loại khỏi staged/Git và file gốc được giữ nguyên.

NOT TESTED:

- License riêng của checkpoint huấn luyện sau fine-tuning, cần xác nhận người sở hữu dataset/checkpoint.
- License repository đầu nộp chưa được tạo và không có commit lịch sử.

### Kiểm tra staged

- `git diff --cached --name-only` đã được chạy.
- `git diff --cached --stat` đã được chạy.
- `git diff --cached` đã được rà các tài liệu và file cấu hình trọng yếu.
- Không phát hiện staged `.env` thật, `.bak`, `.mdf`, `.ldf`, `_step*.py`, `.venv`, `node_modules`, `dist`, `backend/uploads`, `ai_training/tfds_data`, log hoặc screenshot.
- `backend/.env.example` chỉ chứa placeholder an toàn.
- `database/schema.sql` không chứa dữ liệu bệnh nhân và không có DROP DATABASE/TABLE hoặc INSERT dữ liệu thật.
- Staged secret scan không phát hiện API key/token/hash/khóa riêng thật; các tên biến trong tài liệu là placeholder hoặc tham chiếu cấu hình.

### Chưa thực hiện

- Không chạy `git commit`.
- Không chạy `git push`.
- Không công khai repository.
- Không thay database, giao diện, checkpoint hoặc huấn luyện lại AI.

Người dùng cần xác nhận staged list trước commit. Sau xác nhận mới thực hiện Bước 17.5 hoặc bước commit riêng.

## 14. Kết quả lần kiểm tra cuối — Bước 17.4.4

Ngày kiểm tra: 05/12/2026

### Whitespace và CSV

- `git -c core.whitespace=cr-at-eol diff --cached --check` trả PASS sau staged CSV được chuẩn hóa.
- CSV `mobilenetv2_full_training.csv` không chứa API/model giả hoặc giá trị thay đổi; staged blob giữ nguyên các giá trị số huấn luyện đã có.
- Cảnh báo trước đó không phải trailing whitespace theo không gian; staged blob có dòng trống cuối EOF từ line ending của file nguồn.
- CSV staged hiện đã loại blank line EOF. File worktree vẫn có trạng thái khác staged về line ending và cần người dùng xem lại trước commit; không tự thêm hoặc thay giá trị.

### Script quản trị nội bộ

- `backend/grant_admin_local.py` đã được unstage bằng `git rm --cached --ignore-unmatch`.
- File gốc vẫn được giữ trên máy.
- `.gitignore` đã loại `backend/grant_admin_local.py` khỏi Git.
- Không thay SQL Server, quyền Admin/User hay dữ liệu tài khoản.

### Rà soát staged bảo mật

PASS:

- Không staged `.env` thật.
- Không staged database backup `.bak`, `.mdf` hoặc `.ldf`.
- Không staged checkpoint `.keras` hoặc trial checkpoint.
- Không staged dataset cache, uploads, node_modules, `.venv`, dist hoặc log.
- Không staged grant script hoặc script `_step*.py` quản trị.
- Không phát hiện Gemini API key, GitHub token, JWT token hoặc private key trong staged diff.
- Không phát hiện email gmail/outlook/hotmail/yahoo hoặc thông tin tài khoản thật trong staged diff.
- `backend/.env.example` chỉ giữ placeholder an toàn.
- `backend/db.py` dùng biến môi trường cho SQL Server và không chứa mật khẩu thật trong staged diff.
- `backend/security.py` đọc JWT secret từ môi trường và không staged giá trị thật.
- `frontend/step10-patient-full.spec.cjs` dùng email `example.com` và mật khẩu test sinh riêng.

NOT TESTED:

- Không quét được secret trong file nhị phân ảnh/model bằng regex text; các file nhị phân đã thuộc danh sách loại trừ staged.
- Không xác nhận license riêng của checkpoint fine-tuned.
- Không quét Git lịch sử vì repository chưa có commit.

### Kiểm thử hệ thống

- Python compile: PASS.
- React `npm run build`: PASS.
- `/api/health`: PASS.
- `/api/test-db`: PASS, database `MalariaAI_DB`.
- Một backend FastAPI duy nhất chạy cổng 8000: PASS.
- Không tạo tài khoản, bệnh nhân hoặc dữ liệu thử nghiệm mới trong bước này: PASS.

### Trạng thái staged cuối

- Số staged files: 110.
- Tổng dung lượng staged: 1,253,272 byte (khoảng 1.20 MiB).
- Không có staged file riêng lẻ >=10 MiB.
- Origin: repository Private dự kiến đã được cấu hình.
- Không thực hiện commit hoặc push.

### Danh sách công việc còn lại

- Người dùng xác nhận staged list trước commit.
- Xác nhận license checkpoint fine-tuned/dataset trước công khai.
- Kiểm tra worktree CSV line ending nếu muốn synchronized với staged content; không thay giá trị dữ liệu.
