# Báo cáo nghiệm thu bước 21.4.5 — Tích hợp hệ thống và kiểm thử bảo mật

Ngày thực hiện: 14/12/2026  
Workspace: thư mục dự án cục bộ  
Phạm vi kết luận: kiểm thử cục bộ trên workspace hiện tại.

## Kết luận

**PASS trong phạm vi cục bộ.** Backend khởi động với lifespan đầy đủ trên SQL database tạm biệt lập; các luồng nghiệp vụ chính, kiểm tra phân quyền, ảnh riêng tư, MobileNetV2, Grad-CAM, trao đổi User–Doctor, báo cáo, quản lý/đánh giá model và tương thích Chromium đều có kết quả PASS. Quét dependency hiện tại báo không có lỗ hổng đã biết. Database chính chỉ được truy vấn metadata; cấu trúc và 94 quyền grant hiện hữu giữ nguyên. Tất cả database/login thử được xác nhận đã dọn.

Các giới hạn còn lại được ghi riêng: không gọi Gemini thật; không chạy kiểm tra SQL execution plan vì runtime thiếu `SHOWPLAN`; không thực hiện benchmark tải nhiều worker. Vì vậy PASS không xác nhận dịch vụ Gemini trực tuyến, hiệu năng ở tải production, hay query plan.

## Bằng chứng môi trường và bảo toàn dữ liệu

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Workspace | PASS | Không chuyển, dựng lại hoặc reset workspace. Không sửa giao diện trong bước này. Các thay đổi trước đó trong worktree được giữ nguyên. |
| Backend lifespan và SQL trên DB tạm | PASS | Log `Application startup complete`; API loopback chạy; `/api/test-db` hoạt động; kiểm tra quyền trên fixture xác nhận 94 grant áp dụng trên 179 cột nghiệp vụ. Dùng `MalariaAI_Package_<UUID>` và login `doctor_test_<UUID>`. |
| Khởi tạo/truy vấn MobileNetV2 | PASS | `/api/ai/model-info` xác nhận model/checkpoint sẵn sàng; phân tích hai loại luồng `self`/`other` trả kết quả; benchmark xác nhận ba dự đoán đồng thời sai khác tối đa `1e-6` so với `model.predict` trực tiếp. Không huấn luyện lại. |
| Database chính `MalariaAI_DB` | PASS | Truy vấn metadata chỉ đọc: 16 bảng/179 cột nghiệp vụ; `dbo.sysdiagrams` có 5 cột và extended property hỗ trợ Database Diagrams bằng `1`; tổng vật lý 17 bảng/184 cột; `malaria_backend_role` có 94 grant. Không có thao tác ghi vào DB chính trong các runner. |
| Login và DB thử còn lại | PASS | Hậu kiểm `master`: 0 database tên `MalariaAI_Package_*`, 0 login `doctor_test_*`. Thư mục công cụ audit và runner tạm đã được xóa. |
| DEMO | PASS | Không chạy runner reset/tạo DEMO; các DB thử đặt tên khác và startup xác nhận `DEMO_MODE=False`, `DEMO_CLINICAL_ACCESS=False`. |
| Gemini thật và chi phí | NOT TESTED | Không gửi request tới Gemini Developer API, không dùng API key thật và không kiểm tra quota/billing trực tuyến. Không phát sinh thao tác có phí. |

Phân loại schema giữ nguyên: **16 bảng nghiệp vụ, 179 cột nghiệp vụ**; **1 bảng hỗ trợ Database Diagram, 5 cột**; tổng vật lý **17 bảng, 184 cột**. `sysdiagrams` không được đưa vào thực thể nghiệp vụ hay Class Diagram.

## Kết quả kiểm thử hồi quy

Các ca dưới đây chạy trên database ngẫu nhiên riêng, tài khoản và nội dung tổng hợp. Runner xóa database/login trong `finally`.

| Ca kiểm thử | Trạng thái | Kết quả thực tế |
|---|---|---|
| Đăng ký, đăng nhập, đăng xuất, JWT | PASS | Tạo User tổng hợp, login, logout, token hết hiệu lực sau logout; JWT giả/sai bị từ chối; kiểm tra login mới và health SQL. |
| User/Doctor/Admin và RBAC | PASS | User/Doctor đăng ký; Admin không tự đăng ký; chặn route sai role, IDOR và truy cập chéo; khóa/mở khóa và thu hồi quyền Doctor; đăng nhập Admin và workflow xét duyệt trong bộ tích hợp. |
| Xét duyệt hồ sơ bác sĩ | PASS | Rejection, sửa/resubmit, duyệt, stale revision, revoke, profile sau gán role, audit/notification và giới hạn quyền clinical của hồ sơ mô phỏng. |
| Hồ sơ bệnh nhân | PASS | Tạo, validate dữ liệu, chống trùng, cập nhật, lọc, chi tiết, phân quyền sở hữu, archive/restore và giữ snapshot lịch sử. |
| MobileNetV2 | PASS | Phân tích ảnh fixture tổng hợp và lưu lịch sử cho luồng cá nhân/liên kết hồ sơ; dữ liệu trả khớp model trực tiếp trong benchmark đồng thời. |
| Grad-CAM | PASS | Tạo overlay, đọc ảnh, kiểm tra hash nhất quán khi xử lý đồng thời và chặn truy cập chéo. |
| Lịch sử phân tích | PASS | Chi tiết/ảnh, quyền sở hữu, snapshot hồ sơ và archive/restore được kiểm tra; danh sách/lịch sử hiển thị trên Chromium. |
| Yêu cầu bác sĩ xem xét | PASS | Tạo yêu cầu, Doctor tiếp nhận, trả professional review, thu hồi chia sẻ và xác minh Doctor mất quyền đọc nội dung/ảnh sau thu hồi. |
| Tin nhắn User–Doctor | PASS | Gửi/đọc hai chiều, kiểm tra quyền theo yêu cầu và trạng thái chia sẻ. |
| Thống kê và PDF/Excel | PASS | API thống kê, đối soát ngày UTC+7; PDF có chữ ký `%PDF`; XLSX có chữ ký ZIP `PK`; lịch sử và báo cáo thống kê được tải. |
| Quản lý/đánh giá model | PASS | `/api/ai/model-info`, evaluation latest/history/detail, biểu đồ; các đường dẫn filesystem nhạy cảm không xuất hiện trong response. Không có hoạt động huấn luyện. |
| Gemini mock | PASS | SDK/provider được mock; luồng mock thành công, consent, allowlist giáo dục, giới hạn tần suất, timeout/lỗi/model không khả dụng đã được kiểm tra trong hồi quy 21.4.4. Không có request mạng Gemini thật. |
| Frontend/Backend Chromium | PASS | Suite tích hợp chạy Chromium desktop và viewport 360px; form, lọc, bệnh nhân, lịch sử/Grad-CAM, thao tác Admin duyệt và trạng thái Doctor hoạt động. Kết quả này cũng được ghi trong báo cáo 21.4.4; bước 21.4.5 không sửa giao diện. |
| Ảnh và đường dẫn riêng tư | PASS | MIME/đuôi, byte, kích thước/pixel, ảnh lỗi, tên/path traversal, metadata, private cache, không public upload, dọn file nếu SQL persistence lỗi, chặn đường dẫn DB ngoài thư mục ảnh riêng; role, khóa tài khoản, xác minh và thu hồi share đều được kiểm tra. |
| Bảo mật tài khoản/API | PASS | Argon2id, chính sách mật khẩu, chuẩn hóa email, duplicate registration, Admin registration cấm, login đồng nhất, lockout, quota login/analysis/review/chat, forwarding spoof, SQL parameterization, ownership, CORS, security headers, redaction lỗi và giới hạn request. |
| Gemini loại nội dung không phù hợp | PASS | Câu hỏi ngoài allowlist bị từ chối trước provider; câu hỏi giáo dục hợp lệ đi qua provider mock; consent theo request và loại bỏ dữ liệu phân tích/bệnh nhân khỏi context được xác minh. |
| Frontend security pages 19.2/19.3 | NOT TESTED riêng ở lượt 21.4.5 | API security suites chạy trong lượt này; Playwright desktop/360px đã chạy ở suite tích hợp 21.4.4. Không chạy lại riêng `_security192_playwright.mjs`/`_data193_playwright.mjs` trong lượt này. |

### Điều chỉnh harness và lần chạy không thành công

- Runner cũ 19.2 có chuỗi test lồng 18.12 dùng payload Doctor profile/verify đã không còn đủ trường theo API hiện tại. Khi chạy nguyên bản, assertion nhận `422`/`400` thay vì kỳ vọng cũ. Chuỗi 18.12 không được tính là PASS của lượt này; các chức năng tương ứng đã được kiểm thử riêng trong suite 21.4.4.
- Cùng runner có prompt Gemini `"Fixture"`, không thuộc chủ đề giáo dục được cho phép và vì vậy API trả `400` trước provider. Chạy lại các ca account-security cụ thể bằng một prompt giáo dục hợp lệ, tạo analysis tổng hợp còn thiếu, giữ nguyên mã ứng dụng; các ca quota/CORS/validation/IDOR/mock và privacy đều PASS.
- Suite ảnh ban đầu thử UPDATE `ImagePath` bằng runtime principal và bị SQL từ chối vì không có quyền UPDATE cột đó. Không cấp quyền. Chạy lại suite với kết nối fixture có quyền chỉ trong database `MalariaAI_Package_*` để tạo tình huống path traversal; các kiểm tra API/runtime tiếp tục dùng login runtime và PASS. Không thay đổi quyền runtime.
- Hai lần dừng sớm trên đều chạy cleanup; hậu kiểm xác nhận không còn database/login thử.

## Đo hiệu năng cục bộ

Đo bằng một fixture và API loopback; thời gian gồm xử lý backend, SQL cục bộ và truyền HTTP. Đây không phải SLA hay benchmark tải production.

| API / thao tác | Thời gian đo |
|---|---:|
| Phân tích MobileNetV2, lần lạnh đầu tiên | 11,962 ms (gồm nạp model) |
| Phân tích MobileNetV2, 4 request ấm | 97–115 ms; median 113 ms |
| Grad-CAM, 5 lần | 782–1,576 ms; median 1,550 ms |
| Tạo overlay Grad-CAM, service | 731–1,531 ms; median 1,505 ms |
| Đọc ảnh Grad-CAM, 5 lần | 39–59 ms; median 44 ms |
| Đọc lịch sử chi tiết, 2 lần | 39–41 ms |
| PDF phân tích, 2 lần | 152–171 ms |
| Thống kê chi tiết, 2 lần | 31–35 ms |
| MobileNetV2 đồng thời | 3 request đồng thời PASS; kết quả sai khác không quá `1e-6`; Grad-CAM overlay hash giống nhau. |
| SQL execution plan | NOT TESTED — SQL Server trả `SHOWPLAN permission denied` trên DB fixture vì runtime không có quyền đó. Không cấp thêm quyền. |
| Nhiều worker/load test | NOT TESTED — không nằm trong lượt đo một fixture này. |

## Quét dependency

| Phạm vi | Trạng thái | Công cụ/kết quả |
|---|---|---|
| Backend Python dependency khai báo | PASS | `pip-audit 2.10.1`, quét `backend/requirements.txt` qua dữ liệu advisory online: `No known vulnerabilities found`. Công cụ cài trong thư mục `%TEMP%` tạm, đã xóa; không sửa `.venv`, requirements hoặc package. [Tài liệu pip-audit](https://github.com/pypa/pip-audit). |
| Frontend dependency lockfile | PASS | `npm audit --audit-level=low` truy vấn registry online: `found 0 vulnerabilities`. Chạy thêm offline cũng báo 0; không chạy `npm audit fix` và không thay đổi lockfile. [Tài liệu npm audit](https://docs.npmjs.com/cli/commands/npm-audit/). |

## Tệp và thay đổi

- Đã tạo: `STEP_21_4_5_ACCEPTANCE_REPORT.md`.
- Không thay đổi source Backend/Frontend, schema SQL, quyền SQL, dữ liệu DB chính, cấu hình Gemini/API key, MobileNetV2/checkpoint/dataset hoặc dependency manifest trong bước này.
- Các runner tạm phục vụ kết nối bộ test cũ với harness SQL biệt lập đã xóa sau chạy.
- Không commit, push hoặc triển khai.

## Danh sách tồn đọng và trạng thái nghiệm thu

| Hạng mục | Trạng thái |
|---|---|
| Luồng nghiệp vụ chính trên DB test biệt lập | PASS |
| Phân quyền và kiểm tra bảo mật API/ảnh | PASS |
| Chromium desktop và 360px | PASS |
| Python/npm dependency audit | PASS |
| 16/179 bảng/cột nghiệp vụ, `sysdiagrams` tách riêng; quyền 94 grant | PASS |
| Cleanup DB/login test | PASS |
| Gemini API thật | NOT TESTED — chủ ý không gọi; chỉ Gemini mock PASS |
| SQL execution plan và benchmark tải production | NOT TESTED — runtime không có SHOWPLAN; không thay đổi grant |
| Assertion trong runner 19.2 nguyên bản | FAIL do fixture/kỳ vọng cũ; các ca account-security hiện hành chạy với fixture hợp lệ đều PASS; không phải lỗi nghiệp vụ tái hiện được |

**Kết luận nghiệm thu: PASS trong phạm vi cục bộ** cho các luồng và bảo mật đã kiểm thử. Các mục NOT TESTED ở trên không được hiểu là đã xác nhận. Dừng tại bước 21.4.5 và chờ người dùng xác nhận trước khi chuyển bước tiếp theo.
