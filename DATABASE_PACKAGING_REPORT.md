# MALARIA VISION AI — 21.3 · Chuẩn hóa và đóng gói SQL Server

Ngày 14/12/2026 · `mih49935-ui/MALARIA-VISION-AI` · Workspace: thư mục dự án cục bộ

**Đạt nghiệm thu gói cài sạch trên SQL Server cục bộ. Có thể chuyển sang 21.4 sau khi được xác nhận.** Chưa chạy trên Azure SQL Database và chưa triển khai website. Giảng viên sẽ dùng đường link sau khi hệ thống đã được triển khai. Gói SQL dành cho người cài đặt máy chủ.

## 1. Gói bàn giao và thứ tự chạy

[MALARIA_VISION_AI_SQL_21.3.zip](MALARIA_VISION_AI_SQL_21.3.zip) · 10.015 byte · SHA-256 `4c88174a064bdb424e28f77504792c1d0b6e3b38a59d615bd6f7781acd1a9e79`.

ZIP gồm đúng bốn tệp SQL và [README.md](database/README.md). Kiểm tra CRC và đối chiếu từng byte với tệp nguồn đều đạt. ZIP bị .gitignore bỏ qua, chỉ có tại workspace. Không chứa bản sao dữ liệu, file cấu hình, login dùng chung, mật khẩu, hash mật khẩu, JWT, ảnh hay mô hình. PasswordHash trong DDL là tên cột trống.

| Bước | Tệp nguồn | Cách dùng |
|---|---|---|
| 1 | [init_local.sql](database/init_local.sql) | Chỉ SQL Server cục bộ. Kết nối master, autocommit, tạo MalariaAI_Package nếu chưa có. Không tự chuyển DB. Trên Azure bỏ bước này. |
| 2 | [schema.sql](database/schema.sql) | Kết nối thẳng đến DB trống đã lựa chọn. Dùng công cụ hỗ trợ GO, UTF-8 và dừng nếu lỗi. Chạy toàn bộ tệp. Không có lệnh USE thực thi. |
| 3 | [runtime.sql](database/runtime.sql) | DBA cấp user riêng malaria_backend_runtime trong DB đích qua kênh an toàn trước. Chạy script bằng danh tính cài đặt để cấp CONNECT và gán role malaria_backend_role. Không dùng login chính để chạy demo. |
| 4 | [seed_demo.sql](database/seed_demo.sql) | Tùy chọn. Người quản lý demo đăng ký User lecturer.demo@example.com với mật khẩu riêng qua Backend trước khi mở truy cập. Chỉ chạy trên MalariaAI_Package hoặc MalariaAI_Package_… sau khi xác nhận tài khoản. |

Bước 4 tạo hai hồ sơ tổng hợp DEMO-213-A, DEMO-213-B và một thông báo. Dùng quy trình đăng ký của ứng dụng để tạo hash và phiên hợp lệ. Không tạo sẵn Admin, bác sĩ được xác minh hoặc kết quả phân tích giả. Có thể cài cấu trúc SQL và quyền trước khi có checkpoint.

Gói dùng schema hiện có làm nguồn duy nhất cho cấu trúc cài mới. Các script migration, dọn phiên và đăng ký model cũ không nằm trong ZIP. Không chạy gói như công cụ nâng cấp DB cũ. Khi chạy lại, các đối tượng cùng tên đã tồn tại không tự được sửa nếu cấu trúc khác.

## 2. Đối chiếu database chính và Backend

Chỉ truy vấn catalog và trạng thái trên MalariaAI_DB. So sánh kiểu dữ liệu, độ dài, precision, scale, NULL, identity và bước tăng, cột tính toán, collation, biểu thức mặc định, CHECK, cặp cột FK, hành vi khi cập nhật/xóa, trạng thái kích hoạt và tin cậy của ràng buộc, loại chỉ mục, thứ tự khóa, chiều sắp xếp, cột INCLUDE, tính duy nhất và bộ lọc. Tên tự sinh của constraint và vị trí vật lý của cột không dùng làm tiêu chí đồng nhất.

| Bảng | Cột | Chức năng sử dụng |
|---|---:|---|
| Users | 10 | Đăng ký có Phone, tài khoản, quản trị, phân quyền |
| AuthSessions | 5 | JWT, xác thực phiên, hết hạn, thu hồi |
| Patients | 12 | Hồ sơ, tìm kiếm, quyền sở hữu và lưu trữ |
| AIModels | 9 | Đăng ký checkpoint khi startup |
| AnalysisHistory | 21 | Phân tích cá nhân hoặc bệnh nhân, lịch sử, báo cáo, thống kê |
| GradCAMResults | 10 | Heatmap, overlay, thời gian xử lý |
| ModelEvaluations | 23 | Lưu chỉ số và cấu hình đánh giá |
| DoctorProfiles | 17 | Hồ sơ, xác minh, quyền bác sĩ |
| AnalysisShares | 9 | Chia sẻ có sự đồng ý và thu hồi |
| ReviewRequests | 16 | Yêu cầu bác sĩ và trạng thái xử lý |
| ReviewResponses | 12 | Phản hồi chuyên môn, bản nháp, thời điểm gửi |
| ConsultationMessages | 9 | Hội thoại, trạng thái đọc, chống gửi trùng theo ClientMessageID |
| Notifications | 9 | Thông báo và trạng thái đọc |
| ChatSessions | 5 | Quản lý cuộc trò chuyện AI |
| ChatMessages | 5 | Tin nhắn và xóa theo phiên |
| AuditLogs | 7 | Nhật ký bảo mật và quản trị |
| **Tổng** | **179** | **16 bảng dbo** |

**Kết quả cấu trúc.** 16 khóa chính, 27 khóa ngoại, 23 CHECK, 39 mặc định và 50 chỉ mục tính cả chỉ mục cho khóa. Có 27 chỉ mục duy nhất, trong đó 16 cho PK và 6 cho ràng buộc UNIQUE. Có 4 chỉ mục lọc. Tất cả khớp catalog theo các tiêu chí trên sau khi xét ngoại lệ thời gian bên dưới.

- Bổ sung CHECK cho Prediction và Confidence trong khoảng 0–1 cùng mặc định AnalyzedAt. Đồng bộ thứ tự khóa của các chỉ mục yêu cầu, phản hồi và thông báo. Dùng unique index cho ReviewResponses.RequestID như bản migration chuyên môn.
- Bỏ UNIQUE thừa trên cặp AIModels.ModelName và Version trong **mẫu cài mới**. Backend tra thêm ModelPath khi đăng ký model. Nếu đường dẫn đổi, khóa thừa có thể chặn startup. Giữ nguyên bảng chính.
- **Khác biệt chủ động** ở Users.CreatedAt, AIModels.CreatedAt và AnalysisHistory.AnalyzedAt. DB chính dùng SYSDATETIME(), gói dùng SYSUTCDATETIME() để đồng nhất với các lệnh ghi UTC và cách Backend quy đổi giờ Việt Nam. Không chuyển đổi dữ liệu hiện có.
- Duy trì các sửa đổi Phone, khóa lọc ClientMessageID, phản hồi chuyên môn, AuthSessions, khóa ngoại xóa phiên theo tài khoản và hai chỉ mục phục vụ hết hạn, thu hồi. Không áp dụng lại migration lên DB chính.
- Rà soát tham chiếu dbo trong mã Python. Luồng startup và API đang dùng AIModels. Còn một hàm cũ không tìm thấy nơi gọi, `backend/db.py::register_model_mobilenetv2`, tham chiếu dbo.Models không tồn tại. Không thêm bảng thứ 17 hoặc đổi nghiệp vụ để phục vụ hàm này. Nếu tái sử dụng cần chuyển sang AIModels với Version. Đối chiếu tĩnh không thay thế chạy mọi nhánh SQL động.

## 3. Quyền và kiểm thử

Chạy `backend\.venv\Scripts\python.exe -B -u backend/test_deployment_21242.py` với Windows Authentication cục bộ. Bộ chạy dùng [test_sql_package.py](backend/test_sql_package.py) và bộ tích hợp hiện hữu. Tạo DB MalariaAI_Package_<UUID> và login ngẫu nhiên riêng, dùng user DB đúng tên runtime. Mọi ghi nghiệp vụ dùng dữ liệu tổng hợp trong DB tạm. Không dùng dữ liệu chính làm fixture.

| Phép thử | Kết quả |
|---|---|
| Khởi tạo | Chạy init_local hai lần giữ nguyên DB_ID. Từ 0 bảng lên 16 bảng, 179 cột. So sánh metadata trước và sau kiểm thử đều đạt. |
| Quyền | Khớp 94 GRANT đối tượng/cột theo role chính. SELECT và INSERT trên 16 bảng, UPDATE đúng 59/179 cột, DELETE chỉ tại AnalysisHistory, GradCAMResults, ChatSessions. Không có ALTER, CONTROL bảng hoặc CREATE TABLE. SQL login thử không có sysadmin, db_owner, db_datawriter hoặc quyền truy cập DB chính. |
| Nghiệp vụ | Startup DEMO đầy đủ. Đạt đăng ký, xác thực, JWT, thu hồi, phân vai, quản lý bệnh nhân, phân tích ảnh tổng hợp cho hai đối tượng, Grad-CAM, lịch sử, phân quyền ảnh, hỏi đáp bác sĩ hai chiều, thu hồi chia sẻ, thống kê, PDF và mở lại ba workbook Excel. Gemini dùng SDK giả lập. |
| Chạy lại | Trên DB có dữ liệu, chạy lại schema, runtime và seed. Vẫn có đúng 2 hồ sơ mẫu, 1 thông báo mẫu, tổng 5 tài khoản và 2 bản ghi phân tích do bộ thử tạo. Kiểm tra lại metadata và quyền vẫn khớp. |
| Toàn vẹn | Từ chối Confidence ngoài miền, nhãn không hợp lệ, FK bệnh nhân sai, trùng mã bệnh nhân cùng chủ và trùng ClientMessageID trong cùng yêu cầu/người gửi. DBCC CHECKCONSTRAINTS trên DB thử sạch. |
| Lần nghiệm thu trước khi gỡ DEMO | Bộ tích hợp trả mã 0. Không còn DB hoặc login tạm, không có giao dịch mở. Khi đó MalariaAI_DB và MalariaAI_DB_DEMO đều ONLINE. Trạng thái sau khi gỡ được ghi ở mục 6. |

Lượt khảo sát đầu có kết nối còn giữ DB thử. Sau khi phiên đóng đã dọn đúng DB tạm đó. Bộ chạy chính tắt pooling, dọn đúng tên ngẫu nhiên trong finally. Không xóa hoặc phục hồi đè bất kỳ DB, backup, dataset hay checkpoint có sẵn. Không kiểm thử tải, trình duyệt hoặc chạy toàn bộ các bộ hồi quy lịch sử.

## 4. Azure SQL Database và production

**Đã rà soát tĩnh, chưa nghiệm thu trên Azure.** Không tạo tài nguyên, không phát sinh phí. Không dùng .bak của DB chính, không cần xuất BACPAC chứa dữ liệu. Ba tệp dùng cho DB đích không tạo login máy chủ, không chuyển database và không yêu cầu đường dẫn Windows. Tệp schema giữ dòng chú thích tương thích bộ đọc DEMO cũ. [SET NOEXEC](https://learn.microsoft.com/en-us/sql/t-sql/statements/set-noexec-transact-sql) được dùng để chặn các batch sau nếu chọn nhầm DB được bảo vệ.

1. Khi có phê duyệt, dùng database trống tách biệt. Kết nối trực tiếp tới DB đích, chỉ chạy schema và quyền, thêm seed nếu đúng phạm vi demo. Theo [Microsoft CREATE USER](https://learn.microsoft.com/en-us/sql/t-sql/statements/create-user-transact-sql), có thể dùng contained SQL user với bí mật riêng. Kiểm tra [ALTER ROLE](https://learn.microsoft.com/en-us/sql/t-sql/statements/alter-role-transact-sql) và [GRANT cấp đối tượng, cột](https://learn.microsoft.com/en-us/sql/t-sql/statements/grant-object-permissions-transact-sql) sau khi cấp. Không gán role rộng để khắc phục lỗi.
2. Backend hiện hỗ trợ APP_ENV=production, DB_SERVER là FQDN, DB_NAME riêng, DB_USER=malaria_backend_runtime. Cấp DB_PASSWORD và JWT_SECRET_KEY riêng bằng [Key Vault references](https://learn.microsoft.com/en-us/azure/app-service/app-service-key-vault-references). Dùng [ODBC Driver 18](https://learn.microsoft.com/en-us/sql/connect/odbc/dsn-connection-string-attribute) với Encrypt=yes và TrustServerCertificate=no. Không dùng DPAPI hoặc .env cá nhân. Chưa có mã kết nối SQL bằng managed identity.
3. Nghiệm thu trên đích còn cần kiểm tra TLS, firewall, collation, quyền thực tế, khóa ứng dụng, giới hạn kết nối, lưu tệp riêng tư, font PDF, startup và các luồng trình duyệt qua HTTPS. Kiểm tra quyền hiệu lực cả ở máy chủ và schema khi dùng danh tính đã có sẵn. Không coi số GRANT là bằng chứng duy nhất.

## 5. Điều kiện trước khi có đường link

Gói SQL không giải quyết quyền triển khai MobileNetV2 hoặc ảnh NLM. Backend đầy đủ vẫn yêu cầu checkpoint lúc startup. Chưa đưa bất kỳ tệp AI hoặc ảnh mẫu nào lên cloud. Cần duyệt phạm vi bản demo, quyền sử dụng tài sản, nơi lưu trữ, giới hạn truy cập, bí mật và ngân sách theo [báo cáo sẵn sàng triển khai](FINAL_DEPLOYMENT_READINESS_REPORT.md).

## 6. Gỡ môi trường DEMO và nghiệm thu cuối ngày 14/12/2026

**Đã xóa đúng MalariaAI_DB_DEMO và SQL login malaria_demo_app sau khi hoàn tất các kiểm tra được yêu cầu.** DB_ID và SUSER_ID tương ứng đều trả NULL. Thư mục .demo và ba script vận hành đã được dọn trong lượt trước. Không khôi phục DEMO thường trực. Giữ nguyên mã nguồn dùng chung và bộ thử biệt lập.

### Bằng chứng phục hồi và ảnh

- Bản đầy đủ SQL Server tại `backups/demo_retired_20261214/sql_213/MalariaAI_DB_DEMO_full_213.bak`, hoàn tất 10:58:32 theo đồng hồ SQL Server. Bộ số 1, 10.576.384 byte, COPY_ONLY, CHECKSUM, is_damaged = 0. SHA-256 `f2df4197d8ff4449fe1fa2b4fd812c972752352671fd2007a49f0e365a76c084`. VERIFYONLY WITH CHECKSUM đạt cả trước và sau khi xóa. Đã thu hẹp quyền dịch vụ SQL trên thư mục mới xuống đọc và thực thi. Tệp nằm ngoài gói phát hành và được Git bỏ qua.
- RESTORE WITH MOVE, CHECKSUM, RESTRICTED_USER vào `MV213_Restore_5a4b336a58814f52b212bc36cfe218d5` với data và log riêng. DBCC CHECKDB không báo lỗi. So sánh EXCEPT hai chiều cho toàn bộ 16 bảng không có sai khác. Đã dọn bản phục hồi tạm sau khi kiểm thử.
- Bản lưu tệp `backups/demo_retired_20261214/demo_files.zip.dpapi` có SHA-256 `922825c7f6d2fca5c3a03be115bd787c18771fe57586eb7ae5f79371407ca003`. Đã giải mã trong bộ nhớ, kiểm tra CRC 18 mục và đọc thành công 7 PNG. Đối chiếu đủ 6 đường dẫn khác nhau gồm 2 ảnh gốc, 2 heatmap và 2 overlay trong DB phục hồi và DB nguồn. Giữ cả thư mục sao lưu cũ `cleanup_18_9_4_1`.
- Bản .bak không chứa ảnh ngoài SQL hoặc login cấp máy chủ. Nếu cần phục hồi sau này, phải giữ riêng cả bản DPAPI và hồ sơ Windows có khóa CurrentUser. Không phát hành hoặc tải các bản lưu này lên cloud. Nếu cần kết nối lại phải cấp và ánh xạ danh tính SQL riêng.

### Đối chiếu phụ thuộc trước khi xóa

- Kiểm tra 20 database online ngoài DEMO, gồm cả DB hệ thống. Không thấy SID hoặc user DEMO, phụ thuộc liên DB, synonym, module SQL tham chiếu DEMO, module không đọc được định nghĩa hoặc tham chiếu tương ứng trong nguồn dữ liệu ngoài và thông tin xác thực cấp DB.
- DB offline duy nhất là `MalariaAI_DB_AuthRestore_37738abccbe0`. Dịch vụ SQL sao chép riêng MDF/LDF vào thư mục hạn chế. Gắn bản sao dưới tên tạm, kiểm tra catalog và dọn bản sao. Không phát hiện phụ thuộc. Bản gốc vẫn OFFLINE / RESTRICTED_USER, kích thước và thời điểm ghi của hai tệp không đổi. Windows từ chối đọc trực tiếp để băm, nên không có đối chiếu SHA-256 của MDF/LDF gốc.
- 22 kiểm tra cấp máy chủ không phát hiện phụ thuộc bên ngoài cần giữ, gồm quyền và vai trò, chủ sở hữu, login mặc định, credential, linked server, SQL Agent, phiên, snapshot, mirroring, replication và log shipping. Trong DEMO chỉ có một user SQL ứng dụng cùng tên, thuộc db_datareader và db_datawriter. Không thấy dịch vụ Windows, tác vụ lên lịch có thể truy cập hoặc tiến trình cục bộ đang dùng DEMO. Không có tham chiếu DEMO trong cấu hình chính. Phạm vi xác minh là máy và SQL instance cục bộ, không bao gồm cấu hình máy khác.

### Kiểm tra sau khi dọn

| Hạng mục | Kết quả |
|---|---|
| SQL chính | MalariaAI_DB ONLINE / MULTI_USER, DBCC OPENTRAN không thấy giao dịch mở. Không còn DB hoặc login tạm của lượt thử. |
| Tài khoản | SID, trạng thái, DB mặc định và thời điểm sửa của sa và malaria_backend_runtime không đổi trước và sau lệnh xóa. Cả hai vẫn hoạt động. Role runtime còn 94 quyền. |
| Kết nối Backend thật | Truy vấn SELECT xác nhận đúng DB, login và user malaria_backend_runtime, membership role = 1, db_owner = 0 và sysadmin = 0. Hàm kiểm tra DB thành công. |
| Website chính | GET /api/health trả 200 và demo_mode=false. GET / trả HTML 200, 4/4 tài nguyên CSS/JS được tham chiếu trả 200. Chạy nội bộ qua ASGI, không chạy lifespan chính, chặn kết nối SQL và ghi audit trong phần HTTP. Không kiểm thử trình duyệt hoặc gọi Gemini thật. |
| Gói 21.3 | Đã chạy lại bộ tích hợp trước khi xóa DB thường trực, dùng DB và login UUID riêng sau khi thư mục .demo đã được dọn. Mã thoát 0. Đạt các phép thử ở mục 3, gồm chạy lại script, phân quyền và kiểm tra toàn vẹn. ZIP vẫn khớp SHA-256 mục 1, CRC và từng byte của 5 tệp nguồn. |

Các bài kiểm thử lịch sử yêu cầu .demo/.env hoặc DB DEMO thường trực không còn môi trường đó để chạy. Dùng bộ thử biệt lập ở mục 3 cho gói SQL. Không tự tạo lại DEMO để chạy các bài cũ.

## 7. Nghiệm thu lại sau khi gỡ DEMO — 14/12/2026

**Kết quả đạt trên SQL Server cục bộ.** Đã kiểm tra các tệp còn trong workspace sau gián đoạn. Chỉ cập nhật báo cáo trong lượt tiếp tục này. Không chạy lại thao tác xóa DEMO, không thay đổi bốn script, mã ứng dụng hoặc ZIP.

| Kiểm tra lại | Bằng chứng |
|---|---|
| Sao lưu | Đã tính lại và đối chiếu đủ 3/3 SHA-256 ở mục 1 và 6. Bản SQL tại `backups/demo_retired_20261214/sql_213/MalariaAI_DB_DEMO_full_213.bak` tiếp tục qua VERIFYONLY WITH CHECKSUM. Lịch sử msdb có một lần phục hồi đầy đủ đúng tên DB thử ở mục 6. Bản ảnh tại `backups/demo_retired_20261214/demo_files.zip.dpapi` giữ nguyên mã băm. Kết quả CHECKDB, so sánh dữ liệu và đối chiếu ảnh ở mục 6 thuộc lần phục hồi thử trước khi xóa. |
| Gói phát hành SQL | ZIP 10.015 byte, CRC đạt, đúng 4 script và README. Toàn bộ 5 tệp khớp từng byte với nguồn. Kiểm tra các mẫu bí mật thông dụng không phát hiện giá trị nhạy cảm. Các liên kết nội bộ trong báo cáo đều có đích. |
| Cài đặt từ trống | Chạy lại bộ `backend/test_deployment_21242.py` với phép so sánh metadata trước và sau. Chỉ ghi trên DB thử MalariaAI_Package có hậu tố UUID và dùng login tạm. Mã thoát 0. Khởi tạo hai lần, áp dụng lại schema, quyền và seed khi đã có dữ liệu. Kết quả giữ đúng hai hồ sơ mẫu và một thông báo mẫu. |
| Cấu trúc và quyền | Khớp 16 bảng, 179 cột, 39 mặc định sau khi xét ba khác biệt UTC đã nêu, 23 CHECK, 27 FK, 50 chỉ mục và 94 quyền. Đã kiểm tra quyền hiệu lực từng cột. Cả năm tình huống vi phạm bị từ chối và DBCC CHECKCONSTRAINTS trên bản thử không phát hiện lỗi. |
| Tích hợp | Đạt toàn bộ nhóm ở mục 3, gồm startup, đăng ký, JWT và phân quyền, quản lý bệnh nhân tổng hợp, hai luồng phân tích ảnh, Grad-CAM, hội thoại bác sĩ, lịch sử, thống kê, PDF, ba workbook Excel, từ chối ảnh lỗi và kiểm tra nội dung gửi tới SDK Gemini giả lập. |
| Bản chính | MalariaAI_DB ONLINE / MULTI_USER. So sánh trước và sau cho thấy metadata cấu trúc, quyền, thời điểm sửa cấu trúc từng bảng và số hàng theo sys.partitions giữ nguyên. Không đọc nội dung hồ sơ để so sánh từng hàng. Đây là kiểm tra metadata, không phải đối chiếu toàn bộ dữ liệu theo từng byte. |
| Sau khi dọn đối tượng thử | 0 DB thử hoặc DEMO, 0 login thử hoặc DEMO theo mẫu kiểm tra, 0 phiên người dùng có giao dịch mở. Kết nối thật bằng malaria_backend_runtime thành công, role đúng, sysadmin và db_owner đều bằng 0. Website chính trả HTTP 200 cho health, trang chủ HTML và 4/4 tài nguyên. demo_mode=false. Không chạy startup chính. |

**Phần còn mở.** Chưa chạy trực tiếp trên Azure SQL Database, chưa kiểm thử trình duyệt và tải trên máy chủ đích. Các giới hạn giấy phép, hạ tầng và hàm cũ tham chiếu dbo.Models vẫn như mục 2, 4 và 5. Chưa có đường link triển khai mới.

**Dừng tại 21.3.** Không sửa giao diện hoặc logic nghiệp vụ, không huấn luyện, không commit, push, tạo tài nguyên Azure hay triển khai. Chờ xác nhận trước 21.4.
