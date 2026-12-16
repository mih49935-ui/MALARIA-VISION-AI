# Báo cáo bước 21.5 — Chuẩn bị phát hành mã nguồn lên GitHub

Ngày: 15/12/2026  
Workspace giữ nguyên tại thư mục dự án hiện hành.  
Phạm vi: kiểm tra chỉ đọc và chuẩn bị danh sách phát hành. Không stage, commit, push, đổi quyền repository, triển khai hay chạy cài đặt/test.

## Kết luận

**BLOCKED — chưa đủ điều kiện phê duyệt commit.** Đã xác minh read-only qua GitHub API rằng repository đúng chủ sở hữu và đang ở chế độ Private. Remote push URL vẫn bị đặt thành `disabled://push-blocked`; không thay đổi trạng thái này.

Danh sách tệp ở mục “Đề xuất commit” là đề xuất để người dùng duyệt, chưa được stage. Không thực hiện commit hoặc push. Không có database truy cập hay thay đổi trong bước này.

## 1. Git và remote

| Kiểm tra | Kết quả |
|---|---|
| Branch | `main` |
| HEAD | `61f0288` — `Initial release of MALARIA VISION AI` |
| Remote fetch | `https://github.com/mih49935-ui/MALARIA-VISION-AI.git`, khớp URL đích. |
| Repository tồn tại / visibility | PASS — GitHub API chỉ đọc trả đúng `mih49935-ui/MALARIA-VISION-AI`, `private=true`. Không đổi visibility. |
| Remote push | `disabled://push-blocked`; không thể push từ cấu hình hiện tại. |
| Tracking | `git ls-remote origin HEAD` trả `61f0288`, khớp HEAD và `origin/main`. Remote hiện tại đã được đối chiếu qua kết nối đọc. |
| Lịch sử `main` | Một commit reachable từ `main`; không có merge/rebase/reset/rewrite được thực hiện. |
| Staging | Trống trước và sau rà soát. |
| Working tree | 61 tệp tracked bị sửa và nhiều tệp untracked; kiểm kê hiện tại có 307 tệp được Git liệt kê (tracked + untracked), tổt?t?t?ng 1,245,856 bytes. Con số này không phải manifest commit. `git diff --cached` không có nội dung. |
| Độ sạch diff | `git diff --check` phát hiện một dòng trống cuối file trong CSV training; không chỉnh sửa CSV. Có cảnh báo line-ending CRLF/LF ở một số tệp Windows. |

Có bốn refs nội bộ `refs/codex/...` cùng các Git objects không reachable từ `main`. GitHub hiện chỉ trả một remote ref là `refs/heads/main`; không có remote tags/branches khác. Không dọn objects/refs theo yêu cầu không xóa và không viết lại lịch sử. Các objects local ngoài main sẽ không được push khi chỉ push `main`, nhưng vẫn còn trong local object database.

## 2. Quyền repository và kết nối GitHub

- Remote URL đúng tên `mih49935-ui/MALARIA-VISION-AI`.
- Kết nối mặc định ban đầu bị chặn; sau đó truy vấn read-only được cho phép và thành công. GitHub API xác nhận repository đúng đích, `private=true`; `git ls-remote` xác nhận HEAD từ remote khớp `61f0288`.
- Visibility **PASS**. Không đổi quyền. Push URL vẫn bị chặn cấu hình `disabled://push-blocked`.
- Không có thao tác gửi dữ liệu lên mạng hoặc phát sinh chi phí.

## 3. Bí mật, dữ liệu và lịch sử

Không có giá trị bí mật nào được in ra báo cáo hoặc đầu ra kiểm tra.

| Khu vực | Kết quả |
|---|---|
| Working tree, staging và tệp cấu hình | `backend/.env` cục bộ có giá trị cấu hình không rỗng cho DB password, JWT secret và Gemini API key; đây là dữ liệu máy local, không được đưa vào commit. Git báo ignore đúng. `backend/.env.sql-runtime.dpapi` cũng bị ignore bởi `.env.*`. Staging rỗng. `.env.example` chỉ có biến mẫu trống. |
| `.gitignore` | Bao phủ `.env`, `.env.*` (ngoại lệ `.env.example`), DPAPI, uploads, backups, database files, logs, `.keras`, TFDS cache, screenshots và sample grid. Đã thêm `ai_training/outputs/*.png` để loại các biểu đồ/ảnh sinh từ dữ liệu; không xóa ảnh. |
| Nhánh `HEAD` | Quét 102 blob văn bản trong commit hiện hành theo các mẫu gán secret phổ biến: không có chuỗi gán credential literal được phát hiện. Danh sách tên tệp nhạy cảm trong commit chỉ có `.env.example` và mã nguồn có chữ “patient”; không có `.env`, ảnh, log, backup hay checkpoint. |
| Toàn bộ local Git object database | `git fsck` tìm 34 tree/21 blob unreachable. Hai blob có chuỗi dạng mật khẩu: phiên bản cũ của báo cáo sửa bảo mật SQL và bài test triển khai. Không ghi giá trị; chưa xác minh được là ví dụ hay credential từng dùng. Không reachable từ main/remote và không xóa/GC/rewrite. |
| Tệp candidate chưa commit | Quét heuristic báo một số chuỗi assignment trong test/demo harness; đối chiếu cho thấy là prompt nhập mật khẩu hoặc giá trị test được ghép ngẫu nhiên/thời gian. Các harness này được đề xuất loại khỏi commit hiện tại. |
| Remote `main` và lịch sử đã push | PASS có giới hạn: remote chỉ có `main`, hash khớp local HEAD; một commit reachable. Scan không thấy credential literal, dataset, checkpoint, backup, upload hoặc patient rows. Có `database/ai_model_registration.sql` chứa đường dẫn máy cục bộ và lệnh DML nhắm `MalariaAI_DB`; đây không phải credential hay hồ sơ bệnh nhân nhưng là thông tin vận hành và script có thể sửa DB nếu chạy. |
| Quét dữ liệu riêng | Không đọc nội dung `.env`, DPAPI, database backups hoặc uploads; các thư mục backups có quyền truy cập bị từ chối trong listing và đều bị ignore. Không thể xác nhận nội dung bên trong những vùng đó. |

Không đưa `.env`, `.env.sql-runtime.dpapi`, backup/log/upload, ảnh sinh, tệp database hoặc checkpoint vào danh sách commit đề xuất. Chưa phát hiện credential nào trong GitHub `main`, vì vậy không đề xuất rotate tự động. Nếu sau này xác định được credential từng bị chia sẻ ngoài branch này, chủ sở hữu cần revoke/rotate qua quy trình secret manager; không thay key/password trong lượt này. Khi lập staging sau này phải quét chính staged diff bằng secret scanner.

## 4. Dataset, checkpoint và giới hạn kích thước

### Nguồn gốc và quyền phân phối

- `ai_training/prepare_dataset.py` và `train_mobilenetv2.py` nạp TFDS dataset `malaria`; TFDS builder chính thức khai báo URL `https://data.lhncbc.nlm.nih.gov/public/Malaria/cell_images.zip`, hai lớp `Parasitized`/`Uninfected`, phiên bản 1.0.0. Danh mục NLM liệt kê chính `cell_images.zip`; trang LHNCBC mô tả bộ 27,558 cell crops từ thin blood smears, de-identified, cùng bài Rajaraman et al. 2018. [TFDS builder](https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/datasets/malaria/malaria_dataset_builder.py), [NLM download index](https://data.lhncbc.nlm.nih.gov/public/Malaria/index.html), [LHNCBC Malaria Screener data page](https://lhncbc.nlm.nih.gov/LHC-downloads/downloads.html).
- Danh mục TFDS/builder không gắn license phân phối cho chính ảnh ZIP. Chính sách NLM phân biệt nội dung do Chính phủ Hoa Kỳ tạo với nội dung bên thứ ba; người dùng chịu trách nhiệm xác định quyền. [NLM Copyright Information](https://www.nlm.nih.gov/copyright.html). Trang Mendeley của bên thứ ba cho bộ cùng tên ghi CC BY 4.0, nhưng không chứng minh người đăng có quyền cấp phép bản NLM hoặc rằng điều khoản đó áp dụng cho đúng tệp đã dùng. Không dựa vào bản đăng lại để phân phối.
- PDF “NLM Malaria Screener - Sudan Dataset” cho phép redistribution có điều kiện attribution, nhưng là bộ thu thập ở Sudan/đánh giá app khác, không phải cell_images.zip của bộ TFDS/Rajaraman 2018; không áp dụng license PDF đó cho tài nguyên hiện tại. [Sudan dataset agreement](https://data.lhncbc.nlm.nih.gov/public/Malaria/MalariaScreener/Data-License-Agreement.pdf).
- Do chưa có điều khoản cụ thể hoặc xác nhận bằng văn bản cho chính `cell_images.zip`, **quyền sao chép/phân phối tại GitHub chưa được xác minh**. Dataset/cache, ảnh mẫu và mọi hình dẫn xuất từ dataset bị loại khỏi manifest mới. Giữ lại nguyên trạng ở máy hiện tại. Không tải lại hoặc xóa.

### Checkpoint MobileNetV2

- `ai_training/models/malaria_mobilenetv2.keras` là model được tạo cục bộ bởi `ai_training/train_mobilenetv2.py`: code gọi Keras MobileNetV2 với `weights="imagenet"`, backbone đóng băng, thêm pooling/dropout/classifier và lưu qua ModelCheckpoint. Log hiện có ghi epoch 1/10 rồi gián đoạn; đây không phải một checkpoint tải sẵn từ nhà cung cấp và cũng không chứng minh hoàn tất 10 epoch.
- Model cục bộ vẫn bao gồm các tensor pretrained ImageNet từ Keras. Keras xác nhận API tải ImageNet weights và tự tải weight file; tài liệu/source không cung cấp cho lượt rà soát này một điều khoản riêng rõ ràng về redistribution của đúng H5 weights. Giấy phép Apache của mã Keras không tự xác nhận quyền phân phối mọi trọng số trong checkpoint. [Keras MobileNetV2 API](https://keras.io/api/applications/mobilenet/), [Keras implementation](https://github.com/keras-team/keras/blob/master/keras/src/applications/mobilenet_v2.py), [Keras license](https://github.com/keras-team/keras/blob/master/LICENSE).
- `ai_training/outputs/mobilenetv2_trial_best.keras` là artifact thử nghiệm cục bộ khác, không phải file tải bên ngoài. Quyền đối với dataset/weights cấu thành cả hai checkpoint vẫn chưa xác minh. Cả hai checkpoint bị loại khỏi commit mới nhưng giữ nguyên tại workspace. Kích thước lần lượt 9,642,060 và 9,642,038 bytes, dưới giới hạn chặn 100 MiB của GitHub.
- Phương án bàn giao: giữ checkpoint ở nơi lưu trữ riêng có quyền truy cập giới hạn, checksum SHA-256, chủ sở hữu và điều kiện license đi kèm; chỉ cấp bản sao hoặc URL tải có thời hạn sau khi có quyền bằng văn bản. Git LFS/Private Releases không giải quyết quyền phân phối. Nếu chưa được cấp phép, chỉ chủ máy hiện tại cung cấp checkpoint được phép dùng; không gửi checkpoint cho người nhận repo. Không tạo kho mới ở bước này.

### Ảnh và kích thước Git

- `ai_training/outputs/malaria_sample_grid.png` được code tạo từ 8 ảnh lấy trực tiếp từ TFDS; đây là ảnh dữ liệu nghiên cứu, không phải ảnh tự tạo. Grad-CAM/overlay từ ảnh mẫu sẽ kế thừa quyền của ảnh nguồn.
- `frontend/src/assets/hero.png` là hình minh họa đồ họa, không phải ảnh bệnh nhân. HEAD hiện tại đã track hình này và 7 PNG biểu đồ/evaluation trong `ai_training/outputs/`; các chart là đầu ra số liệu nhưng vẫn liên quan tới dataset. Không đề xuất thêm ảnh nào vào commit mới. Quy tắc `.gitignore` mới không tự untrack những ảnh đã có trong HEAD; không xóa hoặc viết lại lịch sử.
- Workspace có 110 PNG và 1 JPG trong các thư mục/outputs. Không có dataset image, checkpoint, `.env`, backup hay upload trong danh sách file của HEAD theo inventory. Thư mục backup/uploads/TFDS cache không được đọc; chúng bị ignore. Có 15 `.bak` cục bộ, khoảng 41.9 MB; giữ nguyên.
- Kiểm kê cuối working tree: 307 tệp tracked+untracked, tổng 2,963,240 bytes; lớn nhất `frontend/package-lock.json` 108,483 bytes. Không có file candidate nào gần giới hạn 100 MiB. Tệp riêng lẻ nhỏ không đồng nghĩa có quyền đưa lên Git.

## 5. README, setup, cấu hình và gói SQL

- `README.md` và `SETUP_GUIDE.md` mô tả cài mới lên database package riêng `MalariaAI_Package`, không áp dụng trên `MalariaAI_DB` chính. Hướng dẫn địa phương yêu cầu SQL Server/ODBC Driver 17; `backend/db.py` chọn Driver 17 cho local và Driver 18 cho production — nhất quán với hướng dẫn.
- `.env.example` có `DB_PASSWORD`, `JWT_SECRET_KEY`, `GEMINI_API_KEY` để trống và model Gemini mặc định; không có secret. Không thay API key hoặc gọi Gemini.
- `frontend/package-lock.json` có cùng tên/phiên bản gốc, direct dependencies và devDependencies với `package.json`. Lockfile hiện đã tracked và không đổi. Không chạy `npm ci` hoặc build.
- `backend/requirements.txt` chủ yếu dùng version ranges, không có lock/snapshot đầy đủ; môi trường Python chưa được xác nhận tái lập chính xác chỉ từ repository. `SETUP_GUIDE.md` yêu cầu Python 3.11 và checkpoint/evaluation JSON cung cấp riêng.
- `database/schema.sql` chứa 16 câu lệnh tạo bảng, không có `INSERT`, `DROP DATABASE` hay `DROP TABLE`. `init_local.sql` tạo DB mới có tiền tố package; `runtime.sql` cấu hình role/grants cho DB package mới. Không chạy các script. Không phải thao tác trên DB chính.
- `database/seed_demo.sql` chèn hồ sơ/thông báo mô phỏng. Dù không chứa dữ liệu bệnh nhân thật, loại khỏi commit đề xuất để không đóng gói luồng seed DEMO trong lần này.
- `database/sql_server_step19_1_prune_auth_sessions.sql` xóa theo batch các session hết hạn; loại khỏi commit đề xuất cho tới khi DBA duyệt mục đích và quy trình chạy. Các migration còn lại cần được giữ theo thứ tự và review trước khi dùng.
- Không truy cập database trong bước 21.5. Trạng thái mới nhất đã nghiệm thu trước đó: database chính 16 bảng/179 cột nghiệp vụ, `sysdiagrams` riêng 5 cột, 94 grants. Bước này không kiểm tra lại, ghi hoặc thay đổi chúng.

## 6. Nhất quán tài liệu và mã nguồn

- 10 tài liệu bước 21.4.6 đã được rà danh sách và hiện diện: `SYSTEM_ARCHITECTURE_SPEC.md`, `BFD_SPEC.md`, `USE_CASE_SPEC.md`, `SEQUENCE_DIAGRAM_SPEC.md`, `CLASS_DIAGRAM_SPEC.md`, `DATABASE_DICTIONARY.md`, `AI_MODEL_SPEC.md`, `TESTING_SUMMARY.md`, `REPORT_FIGURE_TABLE_INDEX.md`, `STEP_21_4_6_ACCEPTANCE_REPORT.md`.
- Dictionary và báo cáo phân tách rõ 16 bảng/179 cột nghiệp vụ, `sysdiagrams` 1 bảng/5 cột, tổng vật lý 17/184; không xếp `sysdiagrams` vào domain/class diagram.
- Kết quả test trong tài liệu 21.4.6 được ghi là kế thừa 21.4.4/21.4.5; Gemini mock PASS, API thật NOT TESTED. Không chạy lại test trong bước hiện tại.
- `GITHUB_READINESS_REPORT.md` có nội dung lịch sử không còn khớp trạng thái Git hiện tại (ghi hash/trạng thái repository cũ) và mô tả quyền đưa checkpoint khác với báo cáo quyền mới hơn. Không đề xuất commit báo cáo này; cần thay bằng báo cáo hiện hành sau khi người dùng duyệt.
- Không có LICENSE gốc ở thư mục gốc được tìm thấy trong danh sách hiện hành; chưa xác nhận quyền phát hành mã do nhóm/trường sở hữu. Không tự tạo license.
- `README.md` ghi rõ chưa triển khai trực tuyến và DEMO thường trực đã gỡ. Nội dung phù hợp với phạm vi hiện tại. Tuy nhiên hướng dẫn setup có bước seed DEMO tùy chọn; script đó được loại khỏi danh sách commit đề xuất.

## 7. Khả năng tái lập

Từ repository có thể cài Frontend bằng lockfile (`npm ci`) và Backend theo `requirements.txt`, nhưng chưa xác minh được cài đặt sạch trong lượt này. Cần nguồn cung cấp riêng:

1. SQL Server và ODBC driver tương ứng; database trống riêng được phép tạo bằng gói SQL, không phải DB chính.
2. Checkpoint đã được xác minh quyền sử dụng/phân phối, cùng các evaluation JSON mà startup yêu cầu.
3. Dữ liệu Malaria từ nguồn được phép nếu tái huấn luyện/đánh giá; không đưa dữ liệu vào Git khi quyền chưa rõ.
4. `.env` tạo riêng cho từng máy; secrets phải truyền ngoài Git.
5. Gemini API key chỉ khi được phép bật tính năng; không cần cho các luồng còn lại và không gửi trong repo.
6. Phông chữ tiếng Việt nếu cần kết xuất PDF theo hướng dẫn.

Không huấn luyện, tải dataset, tạo DB, gọi Gemini, build hay cài package trong lượt này.

## 8. Danh sách tệp đề xuất cho commit sau khi được duyệt

Danh sách đường dẫn cụ thể, trạng thái, kích thước, mục đích, kiểm tra bảo mật và quyền phân phối nằm trong [GIT_COMMIT_MANIFEST.md](GIT_COMMIT_MANIFEST.md). Manifest là allowlist đề xuất, chưa phải staging manifest; không chạy stage trước khi người dùng phê duyệt. `GIT_COMMIT_MANIFEST.md` là tài liệu duyệt nên tự nó không nằm trong allowlist commit. Các hạng mục có thể cần loại trừ dù là mã nguồn vẫn đang chờ rà soát thủ công hoặc review tác dụng phụ SQL.

Nhóm loại trừ quan trọng gồm secrets/cấu hình máy, dữ liệu/ảnh/checkpoint và backups; `database/seed_demo.sql`; migration chưa được duyệt; SQL prune auth session; test/harness cần DB/login hoặc quyền host; và báo cáo cũ có trạng thái không còn đúng. Chi tiết theo từng đường dẫn có trong manifest.
## 9. Commit message đề xuất

`Prepare MALARIA VISION AI source and project documentation`

Chỉ dùng sau khi người dùng duyệt manifest cụ thể và tất cả điều kiện phát hành đạt.

## 10. Điều kiện chặn trước khi commit/push

1. Repository đích và `private=true` đã được xác minh read-only; push vẫn bị khóa bởi push URL sentinel. Không thay đổi cấu hình đó trong bước chuẩn bị.
2. Xác nhận người dùng duyệt danh sách đường dẫn cuối; không stage/commit nếu chưa có xác nhận đó.
3. Chạy secret scanner trên chính staging sau khi stage; xác minh không có `.env`, thông tin cá nhân, ảnh/dữ liệu, backup hoặc local test harness.
4. Giữ dataset, checkpoint và ảnh ngoài Git đến khi có văn bản quyền phù hợp.
5. Review thứ tự/tác dụng của migration và chốt `requirements.txt`/quy trình cài tái lập nếu cần.
6. Cân nhắc làm sạch hoặc cô lập refs/objects cục bộ chỉ bằng quy trình riêng được duyệt; không push chúng, không xóa/reset/rewrite trong bước này.
7. Xác minh lại trạng thái 16/179, `sysdiagrams` và 94 grants chỉ bằng truy vấn metadata đọc nếu cần; tuyệt đối không chạy SQL setup trên DB chính.
8. Thay remote push sentinel chỉ khi môi trường được cấp quyền push an toàn và người dùng cho phép bước commit/push riêng.

## Kết quả từng hạng mục

| Hạng mục | Kết quả |
|---|---|
| Git status/branch/remote/history và thay đổi chưa commit | PASS — đã kiểm kê; nhiều thay đổi chưa commit, staging trống. |
| Đích remote khớp URL | PASS — fetch URL khớp chính xác. |
| Repository Private | PASS — GitHub API chỉ đọc xác nhận `private=true`; không đổi visibility. |
| Rà soát toàn bộ source trước commit | BLOCKED — đã kiểm kê thay đổi, kiểm tra bí mật, cấu hình/SQL và đối chiếu với báo cáo rà soát 21.1 cùng regression 21.4.4/21.4.5; chưa review thủ công từng diff của toàn bộ module hiện hành. Không coi source đã được duyệt phát hành. |
| Rà soát 10 tài liệu 21.4.6 và consistency chính | PASS — hiện diện và nhất quán về schema/AI/test caveats; còn báo cáo lịch sử cũ cần loại. |
| Ignore secrets/private data | PASS có giới hạn — quy tắc bao phủ tài nguyên đã biết; `.gitignore` bổ sung ảnh outputs; thư mục backups bị giới hạn quyền nên không đọc nội dung. |
| Bí mật working tree/staging/history | PASS cho nhánh HEAD/remote main theo scan trước đó; BLOCKED xác minh hiệu lực hai chuỗi dạng mật khẩu trong object local unreachable. Chúng không reachable từ main; xem phần bổ sung. |
| Quyền dataset/checkpoint/ảnh | BLOCKED — quyền phân phối chưa được chứng minh; các tài nguyên bị loại khỏi manifest. |
| Kích thước tệp/GitHub limit | PASS cho candidate hiện có — lớn nhất khoảng 108 KB; model dưới 100 MiB nhưng bị loại do quyền chưa rõ. |
| README/setup/env/requirements/lockfile | PASS với tồn tại — manifest Frontend khớp; Python requirements không khóa chính xác phiên bản. |
| SQL init/schema package | PASS về nội dung tĩnh; NOT TESTED thực thi — không có DML trong schema; không chạy SQL. |
| Database chính/schema/runtime grants | NOT TESTED trong bước này — không truy cập DB; các giá trị 16/179 + sysdiagrams + 94 grants được kế thừa báo cáo 21.4.5. |
| Tái lập môi trường | PARTIAL — hướng dẫn có, nhưng checkpoint, SQL Server/ODBC, secrets và quyền dataset cần cung cấp riêng; backend dependency không lock. |
| Đề xuất manifest và commit message | PASS — mục 8–9; chưa stage. |
| Commit/push/triển khai/chi phí | NOT PERFORMED — theo yêu cầu. |

**Dừng ở bước chuẩn bị. Chờ người dùng phê duyệt manifest tệp và xử lý các điều kiện chặn trước khi stage hoặc tạo commit.**


## Bổ sung rà soát cuối theo yêu cầu

### Review từng tệp

Manifest hiện có 147 tệp đề xuất: 92 Added, 55 Modified, 0 Deleted; tổng 1,244,729 bytes. Trong lượt này đã review giới hạn 5 tài liệu vừa được chỉnh sửa: `DATASET_MODEL_LICENSE_REPORT.md`, `DATABASE_PACKAGING_REPORT.md`, `STEP_21_4_5_ACCEPTANCE_REPORT.md`, `STEP_21_4_6_ACCEPTANCE_REPORT.md`, `STEP_21_5_ACCEPTANCE_REPORT.md`. Đã đối chiếu nội dung, đường dẫn và các tuyên bố về quyền; báo cáo không tuyên bố cài đặt mới thành công. 142/147 tệp còn lại chưa được review thủ công từng tệp; không đánh dấu PASS. Kết quả theo từng đường dẫn nằm trong manifest.

### Git objects chưa reachable

`git fsck --full --no-reflogs --unreachable` báo 34 tree và 21 blob (287,372 bytes). Hai blob dạng văn bản (24,197 và 9,036 bytes): object `57351d595cb6` thuộc phiên bản `SQL_SERVER_SECURITY_FIX_REPORT.md`, object `64436baf6a82` thuộc `backend/test_deployment_21242.py` và bản root-level cùng tên. Cả hai có chuỗi dạng mật khẩu; blob test còn có dữ liệu liên hệ dạng test. Không ghi lại giá trị. Chưa xác minh được chúng là credential giả lập hay từng có hiệu lực. Chúng không reachable từ `main`, `origin/main` hoặc ref remote đã quan sát; push chỉ `main` không gửi các blob này. Nếu chủ sở hữu xác nhận từng dùng thật, cần thu hồi/thay mới qua quy trình quản lý secret. Không xóa/GC/rewrite object và không push refs `refs/codex/*`.

Quét path lịch sử reachable không tìm thấy dataset/cache hoặc checkpoint `.keras/.h5/.tflite`; có 7 PNG biểu đồ train/evaluation và `frontend/src/assets/hero.png` đã nằm trong lịch sử/remote. Quyền phân phối các biểu đồ sinh từ dữ liệu chưa xác minh. Không thêm ảnh mới; việc xử lý ảnh đã có trong lịch sử cần quyết định riêng, không viết lại lịch sử trong bước này.

### Kết luận cập nhật

**BLOCKED** — 142 tệp chưa review thủ công; hai blob cục bộ chứa chuỗi giống mật khẩu chưa phân loại được là ví dụ hay credential thật; quyền phân phối dataset/checkpoint và chart đã có trong lịch sử chưa được xác minh. Các điều kiện này phải được đóng trước khi phê duyệt commit. Staging vẫn trống; không commit/push/triển khai.
