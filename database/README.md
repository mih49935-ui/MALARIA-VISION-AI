# MALARIA VISION AI · Gói SQL 21.3

Dùng cho bản cài sạch, không áp dụng lên database chính hoặc DEMO đang dùng. Gói chỉ gồm bốn script bên dưới và hướng dẫn này. Chạy bằng danh tính cài đặt riêng. Dùng SSMS hoặc sqlcmd hiểu GO, đọc UTF-8 và dừng khi có lỗi. Không chạy hàng loạt tất cả tệp trong thư mục mã nguồn.

## Trình tự cài đặt

1. **init_local.sql** — Chỉ SQL Server cục bộ. Trong master, bật autocommit. Tạo `MalariaAI_Package` nếu chưa tồn tại. Nếu tên đã tồn tại, kiểm tra đó đúng là bản cài của mình trước khi tiếp tục. Script không chuyển database. Để đặt tên riêng, gọi `EXEC sys.sp_set_session_context @key=N'package_database', @value=N'MalariaAI_Package_Lab';` trong cùng phiên trước khi chạy. Trên Azure SQL Database, bỏ bước này và kết nối trực tiếp đến database trống được cấp sẵn.
2. **schema.sql** — Mở kết nối mới tới database đích, kiểm tra `SELECT DB_NAME();` rồi chạy toàn bộ script. Nên chọn collation SQL_Latin1_General_CP1_CI_AS để khớp môi trường kiểm thử. Nếu script chặn database được bảo vệ, đóng phiên đó. Gói tạo 17 bảng (bao gồm `dbo.AuthSessions` và `dbo.PasswordResetTokens`), khóa, chỉ mục và ràng buộc. Không cần chạy lại các migration lịch sử. Cài lại trên cùng phiên bản được hỗ trợ. Schema cũ khác cấu trúc cần được đánh giá riêng.
3. **runtime.sql** — Trước khi chạy, DBA cấp riêng một user SQL tên `malaria_backend_runtime` trong database đích. Trên máy cục bộ, dùng một login mới không có quyền ở database chính. Với login chuyên dụng đã cấp, lệnh ánh xạ ví dụ là `CREATE USER [malaria_backend_runtime] FOR LOGIN [malaria_package_login];`. Dùng đúng tên login trong DB_USER khi chạy local. Trên Azure SQL Database, cấp contained SQL user có mật khẩu thông qua kênh quản trị bảo mật. Không lưu mật khẩu vào script. Chạy runtime.sql để tạo role, cấp 100 quyền (bao gồm quyền tối thiểu trên `dbo.PasswordResetTokens`) và thêm user vào role. Không cấp sysadmin, db_owner, db_datareader hay db_datawriter. Nếu phát hiện quyền thừa, dừng và rà soát danh tính đã cấp.
4. **seed_demo.sql** — Tùy chọn, chỉ trong database `MalariaAI_Package` hoặc tên có tiền tố `MalariaAI_Package_`. Trước khi mở truy cập, chủ demo đăng ký User `lecturer.demo@example.com` với mật khẩu riêng qua ứng dụng trong môi trường cô lập. Xác nhận chủ tài khoản rồi chạy script bằng danh tính cài đặt. Hai hồ sơ mô phỏng và một thông báo sẽ hiện trong tài khoản này. Chạy lại không ghi đè hồ sơ đã sửa còn giữ mã mẫu. Không có tài khoản mặc định, kết quả chẩn đoán, ảnh hoặc checkpoint trong gói. Bước này có thể hoãn tới khi ứng dụng được phép chạy.

Ví dụ thực hiện hai bước đầu trong PowerShell từ thư mục chứa các script, với SQL Server mặc định trên máy cục bộ và Windows Authentication.

```powershell
sqlcmd -S localhost -E -d master -b -f 65001 -i init_local.sql
if ($LASTEXITCODE -ne 0) { throw "init_local.sql failed" }
sqlcmd -S localhost -E -d MalariaAI_Package -b -f 65001 -i schema.sql
if ($LASTEXITCODE -ne 0) { throw "schema.sql failed" }
```

Sau khi cấp user, dùng lệnh thứ hai với `-i runtime.sql`. Khi đã đăng ký tài khoản mẫu, dùng `-i seed_demo.sql` nếu cần.

## Kiểm tra

Chạy bằng danh tính cài đặt trên đúng database đích. Kết quả mong đợi lần lượt là 17, 188, 100.

```sql
SELECT COUNT(*) FROM sys.tables WHERE schema_id=SCHEMA_ID('dbo');
SELECT COUNT(*) FROM sys.columns c JOIN sys.tables t ON t.object_id=c.object_id
WHERE t.schema_id=SCHEMA_ID('dbo');
SELECT COUNT(*) FROM sys.database_permissions
WHERE grantee_principal_id=USER_ID('malaria_backend_role') AND class=1 AND state='G';
```

Kết nối mới bằng tài khoản ứng dụng và kiểm tra đúng database, user, role. `IS_MEMBER('malaria_backend_role')` phải bằng 1, `IS_MEMBER('db_owner')` và `HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','CREATE TABLE')` phải bằng 0.

## Cấu hình máy chủ

Với Backend production hiện tại, cấp qua môi trường tiến trình `APP_ENV=production`, `DB_SERVER` là FQDN SQL, `DB_NAME` là tên DB đích và `DB_USER=malaria_backend_runtime`. Cấp DB_PASSWORD và JWT_SECRET_KEY riêng qua kho bí mật. Cần ODBC Driver 18 và chứng thư tin cậy. Luôn dùng Encrypt=yes, TrustServerCertificate=no. Không chuyển DPAPI hoặc .env máy cá nhân lên máy chủ. Gói SQL không tự triển khai website.
## Cảnh báo kiểm thử 21.5.1C

Đợt hồi quy dùng init_local.sql, schema.sql và runtime.sql qua backend/test_regression_2151c.py, kiểm tra catalog và login tạm. Không chạy toàn bộ thư mục. Bảy tệp cũ có lệnh USE chuyển sang MalariaAI_DB, kể cả khi bắt đầu từ kết nối thử.

- ai_model_registration.sql
- chat_assistant_migration.sql
- sql_server_additive_migration.sql
- sql_server_step16_5_audit_logs_migration.sql
- sql_server_step16_role_migration.sql
- sql_server_step18_2_three_roles_migration.sql
- sql_server_step18_3_review_system_migration.sql

Các script này được giữ nguyên để đối chiếu lịch sử. Không chạy hoặc chuyển đổi sang database khác khi chưa xét riêng mục đích, phạm vi ghi và điều kiện phục hồi. Các script không có USE vẫn phụ thuộc vào catalog hiện tại.
