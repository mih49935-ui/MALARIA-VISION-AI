# Chỉ mục đề xuất hình, bảng và phụ lục báo cáo

Đây là chỉ mục biên tập để dựng báo cáo; không khẳng định các hình StarUML đã được tạo. `sysdiagrams` là bảng hỗ trợ Database Diagram, không đưa vào mô hình nghiệp vụ.

| ID | Tiêu đề/caption đề xuất | Nguồn nội dung |
|---|---|---|
| Hình 1 | Sơ đồ ngữ cảnh MALARIA VISION AI và các hệ thống ngoài | `SYSTEM_ARCHITECTURE_SPEC.md` |
| Hình 2 | Kiến trúc triển khai React, FastAPI, SQL Server, model artifacts | `SYSTEM_ARCHITECTURE_SPEC.md` |
| Hình 3 | BFD phân rã chức năng User, Doctor, Admin | `BFD_SPEC.md` |
| Hình 4 | Use Case toàn hệ thống | `USE_CASE_SPEC.md` |
| Hình 5–8 | Use Case theo actor: User, Doctor, Admin, hệ thống/AI liên quan | `USE_CASE_SPEC.md` |
| Hình 9–23 | Sequence flows SD-01…SD-15 | `SEQUENCE_DIAGRAM_SPEC.md` |
| Hình 24 | Class/package diagram: code thực tế và miền khái niệm tách biệt | `CLASS_DIAGRAM_SPEC.md` |
| Hình 25 | ER/database diagram gồm đúng 16 bảng nghiệp vụ | `DATABASE_DICTIONARY.md` |
| Hình 26 | Pipeline MobileNetV2 preprocessing → prediction → history | `AI_MODEL_SPEC.md` |
| Hình 27 | Grad-CAM generation and access flow | `AI_MODEL_SPEC.md`, `SEQUENCE_DIAGRAM_SPEC.md` |
| Hình 28 | Luồng Gemini education-only, privacy boundary và mock testing | `AI_MODEL_SPEC.md` |
| Bảng 1 | Thành phần và phiên bản runtime | `SYSTEM_ARCHITECTURE_SPEC.md` |
| Bảng 2 | Đặc tả use case và quyền | `USE_CASE_SPEC.md` |
| Bảng 3 | Data dictionary 16 bảng/179 cột | `DATABASE_DICTIONARY.md` |
| Bảng 4 | Chỉ số model và confusion matrix | `AI_MODEL_SPEC.md` |
| Bảng 5 | Ma trận kiểm thử PASS/FAIL/NOT TESTED | `TESTING_SUMMARY.md` |
| Phụ lục A | SQL metadata: PK/FK/index/check/default/type | `DATABASE_DICTIONARY.md` |
| Phụ lục B | Hạn chế và kết quả kiểm thử hồi quy | `TESTING_SUMMARY.md` |

Quy ước: sơ đồ DB nghiệp vụ chỉ có 16 bảng và 179 cột. Có thể ghi chú riêng rằng database vật lý có thêm `dbo.sysdiagrams` (1 bảng/5 cột) do SQL Server Database Diagrams; không liệt kê nó như entity nghiệp vụ hoặc đưa vào Class Diagram.

Khi dựng hình User, dùng 13 mục của UserLayout.jsx. Chỉ thể hiện Patients và PatientID trên sơ đồ vật lý, ghi chú dữ liệu cũ. Bảng 5 dùng [kết quả 21.5.1A](STEP_21_5_1A_REMOVE_PATIENT_MANAGEMENT_REPORT.md).
