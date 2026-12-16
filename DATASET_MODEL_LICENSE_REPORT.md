# MALARIA VISION AI — 21.2.3 | Quyền sử dụng dữ liệu, mô hình và thư viện

Ngày rà soát 13/12/2026 · Workspace: thư mục dự án cục bộ · Database chính theo cấu hình dự án `MalariaAI_DB` (không truy cập SQL ở bước này).

**Kết luận cho buổi chấm trực tuyến:** Chưa đủ căn cứ để phát hành toàn bộ đồ án kèm ảnh và checkpoint. Có thể chuẩn bị phương án demo giới hạn bằng tài khoản giảng viên, dữ liệu giả lập và tài nguyên có quyền sử dụng rõ ràng. Chỉ bật từng chức năng khi đạt điều kiện tương ứng dưới đây. Chưa triển khai, chưa cấp giấy phép cho đồ án. Báo cáo là đánh giá kỹ thuật dựa trên bằng chứng hiện có, không thay thế xác nhận của chủ thể quyền.

| Thành phần | Học tập, nghiên cứu | Máy chủ trực tuyến | GitHub, gói nộp hoặc tải xuống |
|---|---|---|---|
| Ảnh Malaria, ZIP, TFRecord | Có nguồn nghiên cứu công khai. Chưa thấy giấy phép riêng cho ảnh | Không cần đưa tập huấn luyện lên máy chủ suy luận. Chưa xác nhận quyền hiển thị ảnh mẫu | Chỉ dẫn nguồn và cách tải từ NLM. Tạm giữ riêng ảnh và bản chuyển đổi |
| MobileNetV2, Grad-CAM | Có thể trình bày phương pháp kèm trích dẫn | Mã thư viện có thể dùng theo giấy phép tương ứng. Xét riêng trọng số | Giữ thông báo và điều kiện của mã thực sự sử dụng |
| Trọng số và checkpoint | Keras có hướng dẫn sử dụng cho suy luận và học chuyển giao | Chưa xác minh quyền sao chép lên cloud và phục vụ suy luận cho bên khác | Chưa xác minh quyền phân phối. Không đưa vào repo, Release, Docker công khai hay ZIP |
| Gemini | Chỉ cân nhắc giáo dục chung trong phạm vi điều khoản | Chưa đạt yêu cầu bảo đảm không truyền dữ liệu cá nhân với ô nhập tự do | Không chia sẻ khóa, hội thoại hoặc dữ liệu người dùng |
| Mã tự viết | Xác nhận quyền của tác giả, đồng tác giả và trường | Có thể chuẩn bị máy chủ riêng sau khi giải quyết các phụ thuộc | Chưa chọn giấy phép. Giữ repo riêng |

“Chưa xác minh” không đồng nghĩa với cấm. Giới hạn người xem giảm rủi ro lộ dữ liệu nhưng không tự tạo quyền sao chép, phân phối hoặc sử dụng dịch vụ.

## 1. Dataset Malaria

### 1.1. Chuỗi nguồn gốc

- `ai_training/prepare_dataset.py` và `train_mobilenetv2.py` dùng TensorFlow Datasets. Bản cục bộ `ai_training/tfds_data/malaria/1.0.0/dataset_info.json` ghi TFDS malaria 1.0.0, một split train gồm bốn shard. [Danh mục TFDS](https://www.tensorflow.org/datasets/catalog/malaria) xác nhận 27.558 ảnh.
- [Thư mục NLM/LHNCBC](https://data.lhncbc.nlm.nih.gov/public/Malaria/index.html) liệt kê [cell_images.zip](https://data.lhncbc.nlm.nih.gov/public/Malaria/cell_images.zip) kích thước 353.452.851 byte. URL và kích thước khớp tệp .INFO cùng `tensorflow_datasets/datasets/malaria/checksums.tsv` trong môi trường AI. SHA-256 tính lại từ ZIP khớp cả hai bản ghi, không tải lại dữ liệu.
- SHA-256 ZIP `0a949556b2414159b5100192609805376654c4266d8d187be9b1922fad43c668`. Đếm trực tiếp được 13.779 PNG Parasitized và 13.779 PNG Uninfected. Hai tệp khác là Thumbs.db. Không có LICENSE hoặc README trong ZIP.
- [Nhóm nghiên cứu mô tả quá trình thu thập](https://pmc.ncbi.nlm.nih.gov/articles/PMC6050500/) tại Chittagong Medical College Hospital, Bangladesh, từ tiêu bản máu mỏng của 150 người nhiễm P. falciparum và 50 người khỏe mạnh. Chuyên gia tại MORU, Bangkok gán nhãn. NLM lưu ảnh đã loại thông tin định danh. NLM là bên cung cấp bộ tải xuống. Danh sách tác giả bài báo chưa chứng minh ai sở hữu từng ảnh.

### 1.2. Quyền và cách trích dẫn

[Chính sách NLM, mục Copyright](https://www.nlm.nih.gov/web_policies.html#copyright) phân biệt tác phẩm Chính phủ Mỹ tại Mỹ với tài liệu của bên thứ ba. Chưa chứng minh toàn bộ ảnh thuộc loại thứ nhất hoặc được phép sử dụng trên toàn thế giới. Giấy phép nội dung trang TFDS, mã TFDS và bài báo không tự áp dụng cho ZIP. Không gắn nhãn CC0, CC BY, Apache hoặc public domain cho ảnh. Không dùng giấy phép của bản đăng lại trên Kaggle làm căn cứ.

Đồ án có thể mô tả nguồn, phương pháp, số liệu tổng hợp và dẫn liên kết gốc. Với việc dùng ảnh trong bài nộp, seminar, nghiên cứu tiếp theo hay trên web, cần làm rõ phạm vi quyền hoặc ngoại lệ áp dụng với trường. Giữ riêng cả `ai_training/outputs/malaria_sample_grid.png`, ảnh chụp màn hình có mẫu, ảnh Grad-CAM chồng ảnh gốc và bảng ánh xạ người bệnh. Không đưa dữ liệu người bệnh thật vào demo.

**Đoạn đề xuất trong báo cáo đồ án**

> Đồ án sử dụng bộ Malaria 1.0.0 qua TensorFlow Datasets, gồm 27.558 ảnh tế bào từ tiêu bản máu mỏng, chia đều giữa hai nhãn Parasitized và Uninfected. Source: National Library of Medicine. Dữ liệu do LHNCBC/NLM cung cấp qua cell_images.zip. Nguồn phương pháp và dữ liệu được trích theo Rajaraman và cộng sự (2018).

Rajaraman S., Antani S. K., Poostchi M., Silamut K., Hossain M. A., Maude R. J., Jaeger S., Thoma G. R. (2018). [Pre-trained convolutional neural networks as feature extractors toward improved malaria parasite detection in thin blood smear images](https://doi.org/10.7717/peerj.4568). PeerJ 6:e4568. Kèm URL TFDS, URL NLM, phiên bản, ngày đối chiếu và SHA-256 ở trên. Không ghi ngày rà soát là ngày tải.

**Bằng chứng cần bổ sung:** Gửi [NLM Support Center](https://support.nlm.nih.gov/) tên ZIP và checksum, hỏi ai có quyền cấp phép và xin văn bản về nghiên cứu tại Việt Nam, in ảnh trong luận văn, hiển thị mẫu cho giảng viên, chia sẻ bản chuyển đổi, huấn luyện, cung cấp suy luận và phân phối checkpoint. Tách quyền sử dụng ảnh khỏi quyền đối với mô hình. Chưa gửi yêu cầu ra ngoài.

## 2. MobileNetV2 và Grad-CAM

### 2.1. Mã, phương pháp và trọng số

- Trích [Sandler, Howard, Zhu, Zhmoginov và Chen, MobileNetV2: Inverted Residuals and Linear Bottlenecks, CVPR 2018](https://arxiv.org/abs/1801.04381). Bài báo mô tả kiến trúc. Bản triển khai dùng TensorFlow 2.20.0 và Keras 3.15.1 theo [TensorFlow LICENSE](https://github.com/tensorflow/tensorflow/blob/master/LICENSE) và [Keras LICENSE](https://github.com/keras-team/keras/blob/master/LICENSE), Apache-2.0. Quyền đối với hình minh họa của bài báo cần xét riêng.
- [Keras Applications](https://keras.io/api/applications/) mô tả tải weights và sử dụng để dự đoán, trích đặc trưng, tinh chỉnh. `train_mobilenetv2.py:28–34` dùng weights imagenet, include_top=False, đóng băng backbone. Theo [mã Keras](https://github.com/keras-team/keras/blob/master/keras/src/applications/mobilenet_v2.py) và bản cài trong môi trường AI, tên tệp dự kiến cho alpha 1.0 và ảnh 224 là [mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5](https://storage.googleapis.com/tensorflow/keras-applications/mobilenet_v2/mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5).
- Chưa có manifest xác thực SHA-256 tệp H5 đã dùng lúc huấn luyện. Không truy cập cache ngoài workspace. Chưa xác định văn bản cấp phép riêng cho đúng tệp này. Không suy quyền từ giấy phép mã Keras, điều khoản ảnh ImageNet hay weights của nguồn khác. Cần xác nhận từ nhà phát hành weights về lưu trữ cloud, suy luận từ xa và phát hành bản có backbone đóng băng. Việc đóng băng vẫn giữ trọng số trong mô hình lưu.
- Trích [Selvaraju và cộng sự, Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization, ICCV 2017](https://arxiv.org/abs/1610.02391). `backend/gradcam.py` gọi `gradcam_service.py`, dùng TensorFlow GradientTape và cùng checkpoint. Không thấy gói Grad-CAM hoặc trọng số độc lập trong luồng này. Chưa có hồ sơ xác nhận tác giả mọi đoạn mã. Nếu từng chuyển thể ví dụ, cần truy nguồn và giữ thông báo theo giấy phép ví dụ đó. Chỉ chia sẻ bản đồ nhiệt khi có quyền với ảnh đầu vào.

### 2.2. Đối chiếu trực tiếp với trọng số Keras

Ngày 13/12/2026, đã tải [bản H5 của Keras trên Google Storage](https://storage.googleapis.com/tensorflow/keras-applications/mobilenet_v2/mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5) vào bộ nhớ. Tên tệp khớp quy tắc chọn trọng số trong mã Keras nêu trên. [Tài liệu MobileNetV2](https://keras.io/api/applications/mobilenet/) mô tả cách chọn ImageNet và bỏ tầng phân loại gốc.

| Phép kiểm tra | Kết quả |
|---|---|
| Kích thước H5 tham chiếu | 9.406.464 byte |
| SHA-256 H5 tham chiếu | `f8aff69536bd77a692c594f559c798c19bf7f3f36668fc9fa00b21c6aab4797c` |
| Số tensor trong H5 và trong backbone cục bộ | 260 và 260 |
| Tensor khớp theo kiểu dữ liệu, kích thước và SHA-256 nội dung | **260/260**, kể cả số lần xuất hiện của giá trị trùng |

Để tái kiểm tra, mở H5 bằng h5py ở chế độ đọc. Trong tệp .keras, đọc `model.weights.h5` và chọn các dataset thuộc `layers/functional/layers/`. So sánh hai tập có đếm số lần xuất hiện của từng bộ (dtype, shape, SHA-256 của mảng theo thứ tự C). Loại phần Dense riêng của đồ án và trạng thái optimizer. Không tải checkpoint lên dịch vụ nào.

Kết quả xác nhận toàn bộ giá trị trọng số của backbone tương ứng với bản H5 tham chiếu. Phép so sánh không kiểm chứng ánh xạ tên từng lớp hoặc tệp tải gốc ngày huấn luyện. [Thảo luận về giấy phép weights trên kho Keras](https://github.com/keras-team/keras-applications/issues/140) là câu hỏi cộng đồng, không phải văn bản cấp quyền. Vẫn cần bằng chứng cho quyền triển khai và phân phối. Khi hỏi bên phát hành, gửi tên tệp, mã băm và mô tả hai trường hợp riêng gồm suy luận cho giảng viên qua tài khoản hạn chế và giao bản sao checkpoint cho người khác.

### 2.3. Checkpoint đang dùng

| Bằng chứng | Kết quả |
|---|---|
| Tệp được backend/ai_inference.py tham chiếu | `ai_training/models/malaria_mobilenetv2.keras` |
| SHA-256 tính trực tiếp | `550c19053a39fdd0a3dbc19e2fd75bf69bf371400c7fb594efa7dee67402afff` |
| metadata.json trong tệp | Keras 3.15.1, lưu ngày 20/11/2026 lúc 15:08:03 |
| config.json | mobilenetv2_1.00_224 đóng băng → GlobalAveragePooling2D → Dropout → Dense |
| Cơ chế lưu | ModelCheckpoint theo val_loss, save_best_only=True, lưu toàn mô hình |
| Đối chiếu | `ai_training/outputs/mobilenetv2_full_training.log` ghi epoch 1/10 đúng 15:08:03, sau đó KeyboardInterrupt lúc 15:44:09. CSV ghi epoch chỉ số 0. Báo cáo mobilenetv2_test_report.json trỏ đúng đường dẫn |

Bằng chứng phù hợp với checkpoint tạo cục bộ sau epoch đầu. Không khẳng định hoàn thành 10 epoch hoặc có chuỗi chứng thực mật mã từ H5 đến checkpoint. `outputs/mobilenetv2_trial_best.keras` là tệp khác. Chỉ đọc cấu trúc lưu và nhật ký, không huấn luyện hay ghi lại mô hình.

**Điều kiện đưa lên máy chủ:** Xác nhận quyền đối với weights, đầu ra huấn luyện và quyền của nhóm/trường. Nếu được phép suy luận nhưng không phân phối, chỉ lưu checkpoint trong vùng riêng phía backend ngoài web root, hạn chế quyền đọc, không trả tệp cho trình duyệt. Xác nhận riêng quyền cấp bản sao cho nhà cung cấp cloud. Nếu còn vướng, chỉ trình bày số liệu tổng hợp hoặc kết quả mô phỏng có nhãn rõ ràng. Không phát hành checkpoint trong lúc chờ.

## 3. Gemini API và bảo vệ dữ liệu

### Điều khoản và điều kiện sử dụng

[Gemini API Additional Terms](https://ai.google.dev/gemini-api/terms), bản ghi hiệu lực 23/03/2026, cùng [Google APIs Terms](https://developers.google.com/terms) chi phối dịch vụ. Giấy phép Apache-2.0 của SDK google-genai không cấp quyền sử dụng dịch vụ ngoài các điều khoản này.

- Google giới hạn cho nhà phát triển xây dựng ứng dụng phục vụ mục đích chuyên môn hoặc kinh doanh. Người dùng phải từ 18 tuổi và ứng dụng không được hướng tới hoặc có khả năng được người dưới 18 tuổi truy cập. Cần xác nhận phạm vi đánh giá học thuật chuyên môn với trường/Google nếu chưa rõ. Tài khoản giảng viên riêng và xác minh tuổi phù hợp hơn đường dẫn mở.
- Không dùng trong thực hành lâm sàng, cung cấp tư vấn y tế hay mục đích thuộc giám sát hoặc phê duyệt của cơ quan quản lý thiết bị y tế. Không dùng Gemini phân tích ca bệnh, giải thích kết quả cho cá nhân, chẩn đoán, kê đơn hoặc đề xuất điều trị. Cảnh báo trên giao diện không loại bỏ hạn chế này.
- Việt Nam có trong [danh sách vùng hỗ trợ](https://ai.google.dev/gemini-api/docs/available-regions). Kiểm tra cả vị trí người dùng và môi trường cung cấp. Nếu cung cấp cho người dùng EEA, Thụy Sĩ hoặc Anh, điều khoản yêu cầu Paid Services.
- Với dịch vụ miễn phí, Google có thể dùng nội dung để cải thiện sản phẩm và có người đánh giá. Không gửi nội dung nhạy cảm, bí mật hoặc cá nhân. Với dịch vụ trả phí, Google nêu không dùng prompt và phản hồi để cải thiện sản phẩm theo điều khoản này nhưng vẫn có lưu nhật ký giới hạn cho an toàn. Chưa xác nhận billing, điều khoản xử lý dữ liệu, quyền truy cập, hạn mức, cài đặt chia sẻ hay lưu giữ của dự án. Dù sử dụng gói nào, demo này chỉ dùng nội dung giả lập hoặc kiến thức chung.
- `backend/.env` đặt [gemini-3.5-flash-lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite). Mặc định mã là gemini-2.5-flash, được [Google ghi nhận ngừng khuyến nghị và chuyển tuyến](https://ai.google.dev/gemini-api/docs/deprecations). Biến môi trường máy chủ có thể khác. Không gọi API, không xác nhận hoạt động của khóa.

### Đường truyền thực tế và rủi ro còn lại

| Điểm kiểm tra | Phát hiện khi đọc mã |
|---|---|
| frontend/src/AIChat.jsx, sendQuestion | Hiện xác nhận trước khi gửi. Có thể chuyển share_analysis tới backend nếu người dùng chọn |
| backend/ai_chat.py:180–214 | Kiểm tra consent_to_gemini và lọc một số email, số điện thoại, nhãn định danh. Câu hỏi được lưu vào dbo.ChatMessages trước khi gọi nhà cung cấp |
| backend/ai_chat.py:88–111, 212–214 | Lời gọi thực tế `_gemini_response(question, [], None)` gửi chỉ dẫn hệ thống và câu hỏi hiện tại. Không tự kèm hồ sơ, ảnh, lịch sử hoặc share_analysis. Hàm trợ giúp vẫn có khả năng nhận thêm ngữ cảnh nếu cách gọi thay đổi |
| backend/ai_chat.py:369 | Kiểm tra kết nối dùng câu hỏi giáo dục cố định |

**Chưa thể bảo đảm tuyệt đối không gửi dữ liệu người thật.** Văn bản tự do có thể chứa tên không có nhãn, ngày sinh, mã hồ sơ viết khác mẫu, bệnh sử hay kết quả xét nghiệm. Hộp xác nhận và regex không đủ. Chưa kiểm tra nhật ký lịch sử, không kết luận về nội dung các lần gọi trước đây. Không gửi dữ liệu tới Gemini trong lần kiểm tra này.

**Phương án cho giảng viên sau khi được duyệt:** Giữ Gemini tắt nếu chưa có kiểm soát. Để trải nghiệm trực tiếp, giới hạn ở hướng dẫn thao tác và kiến thức chung đã duyệt. Cho máy chủ nhận mã câu hỏi, tự tra văn bản cố định, từ chối đầu vào khác trước khi ghi log hoặc gọi SDK. Không gửi văn bản tự do, tệp, mã người dùng, kết quả, lịch sử hay thông tin định danh. Giữ khóa ở backend, giới hạn lượt và chi phí, kiểm soát đầu ra, thông báo bên nhận và chính sách lưu giữ. Kiểm thử bằng SDK giả lập, dữ liệu giả, xác nhận payload đúng danh sách và mọi trường hợp sai bị chặn kể cả khi gọi API trực tiếp. Nếu chưa đáp ứng, có thể trình diễn hội thoại mẫu ghi rõ là mô phỏng. Đây là đề xuất, chưa sửa ứng dụng.

## 4. Thư viện và tài nguyên bên thứ ba

### 4.1. Kết quả đối chiếu

Nguồn tại chỗ gồm requirements.txt, metadata và LICENSE của các bản cài, frontend/package.json và package-lock.json. Phụ lục liệt kê cả phụ thuộc gián tiếp theo metadata, không chứng nhận mọi thư viện nhị phân nhúng trong wheel hoặc bundle. Phân biệt mã chạy trên máy chủ với JavaScript, SVG và tài liệu PDF chuyển đến trình duyệt.

| Nhóm | Bằng chứng và nghĩa vụ khi phát hành |
|---|---|
| Backend | FastAPI, PyJWT, pwdlib, argon2-cffi và openpyxl khai báo MIT. Uvicorn và python-dotenv BSD-3-Clause. python-multipart, TensorFlow, Keras và google-genai Apache-2.0. pyodbc MIT-0, email-validator Unlicense, Pillow MIT-CMU. ReportLab BSD. Đối chiếu điều khoản từng gói trước khi đóng gói |
| AI | TFDS và importlib-resources Apache-2.0. scikit-learn và pandas BSD-3-Clause. seaborn BSD. Matplotlib có giấy phép riêng. NumPy và SciPy có bản quyền và thông báo thành phần đi kèm, giữ toàn văn khi phát hành wheel |
| Frontend | React, React DOM, React Markdown, Recharts, Vite, oxlint và các gói types trực tiếp MIT. Playwright Apache-2.0. [Lucide](https://lucide.dev/license) ISC, giữ toàn bộ LICENSE đi kèm |
| Phụ thuộc npm | 198 mục ngoài root. 164 MIT, 14 ISC, 12 MPL-2.0 thuộc Lightning CSS và các bản theo nền tảng, 4 Apache-2.0, 2 BSD-3-Clause, 1 0BSD, 1 victory-vendor yêu cầu đồng thời MIT, ISC và BSD-3-Clause. Lockfile bao gồm công cụ build và bản cho nền tảng khác |

[MIT](https://opensource.org/license/mit), [ISC](https://opensource.org/license/isc-license-txt) và [BSD-3-Clause](https://opensource.org/license/bsd-3-clause) thường cho phép dùng, sửa và phân phối khi giữ các thông báo tương ứng. Với [Apache-2.0 §4](https://www.apache.org/licenses/LICENSE-2.0), cung cấp giấy phép, giữ thông báo áp dụng, ghi rõ tệp sửa và chuyển NOTICE nếu cần. [MPL-2.0](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) có nghĩa vụ ở cấp tệp khi phân phối mã thuộc MPL. Kiểm tra sản phẩm thực tế trước khi kết luận. Việc dùng trình build không tự buộc toàn bộ ứng dụng theo MPL.

Trước phát hành, lập danh sách thành phần thực được giao và gói thông báo bên thứ ba kèm frontend, image và ZIP nếu có. Kiểm tra thêm driver Microsoft ODBC và quyền sử dụng SQL Server của dịch vụ lưu trữ, tách biệt với giấy phép pyodbc. Chưa xác minh phiên bản/giấy phép SQL Server của máy chủ tương lai.

Trong bản cài, `frontend/node_modules/lucide-react/LICENSE` còn liệt kê biểu tượng có nguồn gốc Feather theo MIT. Giữ cả phần MIT và ISC. Phía Python có certifi theo MPL-2.0 và tqdm trong môi trường AI theo MPL-2.0 AND MIT. Nếu đóng gói lại, kiểm tra cả các tệp này và nghĩa vụ cung cấp mã nguồn tương ứng.

### 4.2. Hình ảnh, biểu tượng và font

- `frontend/index.html` tải `public/favicon.svg`. `public/icons.svg` chứa các biểu tượng như Bluesky, Discord và GitHub. `src/assets` có hero.png, react.svg, vite.svg. Chưa thấy chứng từ cấp quyền riêng cho từng tệp. Không suy quyền dùng logo từ giấy phép công cụ. Kiểm tra nguồn mẫu và hướng dẫn thương hiệu hoặc thay bằng tài nguyên tự tạo sau khi được duyệt. Tệp public có thể được phát cùng web dù JSX không tham chiếu.
- `frontend/src/index.css` và App.css gọi tên Inter, Segoe UI, Arial và sans-serif. Không thấy tệp font đóng gói ở public hoặc src. [Microsoft phân biệt CSS và phân phối tệp font](https://learn.microsoft.com/en-us/typography/fonts/font-faq). Nếu tự lưu Inter sau này, đối chiếu [OFL của Inter](https://github.com/rsms/inter/blob/master/LICENSE.txt) với đúng bản tải.
- `backend/pdf_service.py:54–64` yêu cầu arial.ttf và arialbd.ttf trong Fonts của Windows. **Rủi ro khi chuyển cloud:** Linux có thể thiếu font và lỗi xuất PDF. Không sao chép font Windows vào container khi chưa có quyền. Xác minh quyền nhúng PDF của bản font thực dùng và giấy phép máy chủ hoặc đề xuất font mở hỗ trợ tiếng Việt để kiểm thử riêng.
- Đồ thị trong `ai_training/outputs/model_evaluation_charts/` và đường học là tài nguyên kết quả dự án theo tên và luồng xử lý. Rà soát nội dung, nhãn, font và nguồn trước khi công bố. Không áp dụng kết luận này cho lưới ảnh, ảnh tải lên, Grad-CAM hoặc tài liệu chứa ca thật.

### 4.3. Lựa chọn giấy phép mã tự viết

Chưa có LICENSE ở gốc và chưa cấp giấy phép mới. Nếu chỉ nộp bài, ưu tiên giữ riêng và xác định quyền xem/chấm theo quy định trường. Nếu chủ thể quyền đồng ý mở mã sau này, cân nhắc MIT để đơn giản hóa tái sử dụng hoặc Apache-2.0 nếu cần điều khoản bằng sáng chế và ghi nhận sửa đổi. Xác định rõ phạm vi chỉ gồm mã thuộc quyền cấp phép của nhóm. Loại trừ dataset, weights, checkpoint, tài sản bên thứ ba, thương hiệu, dữ liệu, bí mật và dịch vụ.

## 5. Điều kiện trước khi chia sẻ đường link

1. Lưu văn bản xác nhận về ảnh, weights và checkpoint theo từng hình thức sử dụng. Không đưa training cache, backup hoặc dữ liệu SQL thật lên máy chủ demo.
2. Dùng cơ sở dữ liệu demo giả lập tách biệt và tài khoản hạn chế. Kiểm tra quyền với hình mẫu, tài nguyên trình duyệt và xuất PDF. Không yêu cầu giảng viên bật máy cá nhân của tác giả.
3. Kiểm tra điều khoản Gemini tại ngày triển khai. Chỉ bật khi kiểm soát được nội dung gửi đi và đối tượng sử dụng. Nếu chưa đạt, tách chatbot khỏi bản trình diễn trực tuyến.
4. Xác nhận phạm vi phát hành với trường, hoàn thành thông báo bản quyền, rà lại gói triển khai thực tế. Chưa phê duyệt công khai GitHub hoặc phát hành checkpoint.

**Điểm dừng:** Hoàn tất rà soát 21.2.3 với các quyền còn chờ xác nhận nêu trên. Chưa thực hiện 21.2.4.

## Phụ lục — Kiểm kê theo bản cài và lockfile

Tên nhóm giữ theo metadata. “Đọc LICENSE” chỉ các mục thiếu nhãn ngắn hoặc chứa điều khoản dài. Cần kiểm tra thủ công cả thành phần đi kèm. Danh sách này không thay thế thông báo bản quyền.

### backend/.venv (80 mục)

- **3-Clause BSD License** — `protobuf@7.36.2`
- **Apache 2.0** — `flatbuffers@25.12.19`, `google-auth@2.63.1`, `google-pasta@0.2.0`, `tenacity@9.1.4`, `tensorboard@2.20.0`, `tensorboard-data-server@0.7.2`, `tensorflow@2.20.0`
- **Apache License 2.0** — `keras@3.15.1`, `libclang@18.1.1`
- **Apache License, Version 2.0** — `distro@1.9.0`
- **Apache-2.0 OR BSD-2-Clause** — `packaging@26.3`
- **Apache-2.0 OR BSD-3-Clause** — `cryptography@50.0.2`
- **Apache-2.0** — `absl-py@2.5.1`, `google-genai@1.75.0`, `grpcio@1.85.3`, `ml_dtypes@0.7.0`, `opentelemetry-api@1.45.2`, `optree@0.20.0`, `pymongo@4.20.0`, `python-multipart@0.0.34`
- **Apache-2.0** — `requests@2.34.2`
- **BSD 3-Clause** — `gast@0.7.0`
- **BSD** — `astunparse@1.6.3`, `pyasn1_modules@0.4.2`
- **BSD-2-Clause** — `pyasn1@0.6.5`, `Pygments@2.21.0`, `wrapt@2.5.2`
- **BSD-3-Clause** — `click@8.5.1`, `h5py@3.16.0`, `httpcore@1.0.9`, `httpx@0.28.1`, `idna@3.20`, `Markdown@3.11.3`, `MarkupSafe@3.0.4`, `pycparser@3.12`
- **BSD-3-Clause** — `python-dotenv@1.2.4`, `starlette@1.10.0`, `uvicorn@0.54.0`, `websockets@16.1.1`, `Werkzeug@3.1.9`
- **Đọc LICENSE** — `namex@0.1.0`, `numpy@2.2.6`, `reportlab@5.1.3`
- **ISC** — `dnspython@2.9.2`
- **MIT License** — `markdown-it-py@4.3.0`, `mdurl@0.1.2`, `pwdlib@0.4.2`
- **MIT OR Apache-2.0** — `sniffio@1.3.1`
- **MIT** — `annotated-doc@0.0.6`, `annotated-types@0.8.0`, `anyio@4.16.0`, `argon2-cffi@25.1.0`, `argon2-cffi-bindings@26.2.0`, `charset-normalizer@3.5.2`, `et_xmlfile@2.0.0`, `fastapi@0.162.7`
- **MIT** — `h11@0.16.0`, `httptools@0.9.0`, `openpyxl@3.1.5`, `opt_einsum@3.4.0`, `pip@26.3`, `pydantic@2.14.3`, `pydantic_core@2.50.4`, `PyJWT@2.15.1`
- **MIT** — `PyYAML@6.0.3`, `rich@15.0.0`, `setuptools@84.2.1`, `six@1.17.0`, `termcolor@3.3.0`, `typing-inspection@0.4.5`, `urllib3@2.8.0`, `watchfiles@1.3.0`
- **MIT** — `wheel@0.48.0`
- **MIT-0** — `cffi@2.1.1`, `pyodbc@5.5.0`
- **MIT-CMU** — `pillow@13.0.0`
- **MPL-2.0** — `certifi@2026.11.20`
- **PSF-2.0** — `typing_extensions@4.16.0`
- **Unlicense** — `email-validator@2.4.0`

### ai_training/.venv (74 mục)

- **3-Clause BSD License** — `protobuf@7.36.2`
- **Apache 2.0** — `dm-tree@0.1.10`, `flatbuffers@25.12.19`, `google-pasta@0.2.0`, `tensorboard@2.20.0`, `tensorboard-data-server@0.7.2`, `tensorflow@2.20.0`, `tensorflow-datasets@4.9.10`, `tensorflow-metadata@1.21.0`
- **Apache License 2.0** — `keras@3.15.1`, `libclang@18.1.1`
- **Apache Software License** — `etils@1.15.0`
- **Apache-2.0 OR BSD-2-Clause** — `packaging@26.3`
- **Apache-2.0** — `absl-py@2.5.1`, `googleapis-common-protos@1.76.0`, `grpcio@1.85.3`, `importlib_resources@7.1.0`, `ml_dtypes@0.7.0`, `optree@0.20.0`, `pyarrow@26.0.1`, `requests@2.34.2`
- **Apache-2.0** — `tzdata@2026.6`
- **BSD 3-Clause** — `gast@0.7.0`
- **BSD License** — `colorama@0.4.6`, `seaborn@0.13.2`
- **BSD** — `astunparse@1.6.3`
- **BSD-2-Clause** — `Pygments@2.21.0`, `wrapt@2.5.2`
- **BSD-3-Clause** — `cloudpickle@3.1.3`, `fsspec@2026.9.0`, `h5py@3.16.0`, `idna@3.20`, `joblib@1.6.0`, `Markdown@3.11.3`, `MarkupSafe@3.0.4`, `pandas@3.1.1`
- **BSD-3-Clause** — `psutil@7.2.2`, `python-dateutil@4.0.0`, `scikit-learn@1.9.1`, `threadpoolctl@3.8.0`, `Werkzeug@3.1.9`
- **Đọc LICENSE** — `contourpy@1.3.3`, `cycler@0.12.1`, `kiwisolver@1.5.1`, `matplotlib@3.11.2`, `namex@0.1.0`, `numpy@2.2.6`, `scipy@1.17.1`, `simple-parsing@0.1.9`
- **MIT License** — `markdown-it-py@4.3.0`, `mdurl@0.1.2`
- **MIT** — `attrs@26.1.0`, `charset-normalizer@3.5.2`, `docstring_parser@0.18.0`, `einops@0.8.2`, `fonttools@4.68.0`, `immutabledict@4.3.1`, `narwhals@2.29.0`, `opt_einsum@3.4.0`
- **MIT** — `pip@26.3`, `promise@2.3`, `pyparsing@3.3.3`, `rich@15.0.0`, `setuptools@84.2.1`, `six@1.17.0`, `termcolor@3.3.0`, `toml@0.10.2`
- **MIT** — `urllib3@2.8.0`, `wheel@0.48.0`, `zipp@4.1.2`
- **MIT-CMU** — `pillow@13.0.0`
- **MPL-2.0 AND MIT** — `tqdm@4.70.1`
- **MPL-2.0** — `certifi@2026.10.23`
- **PSF-2.0** — `typing_extensions@4.16.0`

### frontend/package-lock.json (198 mục)

- **0BSD** — `tslib@2.9.1`
- **Apache-2.0** — `@playwright/test@1.65.2`, `detect-libc@2.1.2`, `playwright@1.65.2`, `playwright-core@1.65.2`
- **BSD-3-Clause** — `d3-ease@3.0.2`, `source-map-js@1.2.2`
- **ISC** — `@ungap/structured-clone@1.4.0`, `d3-array@3.2.5`, `d3-color@3.1.1`, `d3-format@3.1.3`, `d3-interpolate@3.0.2`, `d3-path@3.1.1`, `d3-scale@4.0.3`, `d3-shape@3.2.1`
- **ISC** — `d3-time@3.1.1`, `d3-time-format@4.1.1`, `d3-timer@3.0.2`, `internmap@2.0.3`, `lucide-react@1.73.0`, `picocolors@1.1.1`
- **MIT AND ISC AND BSD-3-Clause** — `victory-vendor@38.1.1`
- **MIT** — `@emnapi/core@2.0.0-beta.2`, `@emnapi/runtime@2.0.0-beta.2`, `@emnapi/wasi-threads@2.2.0`, `@napi-rs/wasm-runtime@1.2.6`, `@oxc-project/types@0.156.0`, `@oxlint/binding-android-arm-eabi@1.93.0`, `@oxlint/binding-android-arm64@1.93.0`, `@oxlint/binding-darwin-arm64@1.93.0`
- **MIT** — `@oxlint/binding-darwin-x64@1.93.0`, `@oxlint/binding-freebsd-x64@1.93.0`, `@oxlint/binding-linux-arm-gnueabihf@1.93.0`, `@oxlint/binding-linux-arm-musleabihf@1.93.0`, `@oxlint/binding-linux-arm64-gnu@1.93.0`, `@oxlint/binding-linux-arm64-musl@1.93.0`, `@oxlint/binding-linux-ppc64-gnu@1.93.0`, `@oxlint/binding-linux-riscv64-gnu@1.93.0`
- **MIT** — `@oxlint/binding-linux-riscv64-musl@1.93.0`, `@oxlint/binding-linux-s390x-gnu@1.93.0`, `@oxlint/binding-linux-x64-gnu@1.93.0`, `@oxlint/binding-linux-x64-musl@1.93.0`, `@oxlint/binding-openharmony-arm64@1.93.0`, `@oxlint/binding-win32-arm64-msvc@1.93.0`, `@oxlint/binding-win32-ia32-msvc@1.93.0`, `@oxlint/binding-win32-x64-msvc@1.93.0`
- **MIT** — `@reduxjs/toolkit@2.16.0`, `@rolldown/binding-android-arm-eabi@1.2.19`, `@rolldown/binding-android-arm64@1.2.19`, `@rolldown/binding-darwin-arm64@1.2.19`, `@rolldown/binding-darwin-x64@1.2.19`, `@rolldown/binding-freebsd-x64@1.2.19`, `@rolldown/binding-linux-arm-gnueabihf@1.2.19`, `@rolldown/binding-linux-arm64-gnu@1.2.19`
- **MIT** — `@rolldown/binding-linux-arm64-musl@1.2.19`, `@rolldown/binding-linux-ppc64-gnu@1.2.19`, `@rolldown/binding-linux-s390x-gnu@1.2.19`, `@rolldown/binding-linux-x64-gnu@1.2.19`, `@rolldown/binding-linux-x64-musl@1.2.19`, `@rolldown/binding-openharmony-arm64@1.2.19`, `@rolldown/binding-wasm32-wasi@1.2.19`, `@rolldown/binding-win32-arm64-msvc@1.2.19`
- **MIT** — `@rolldown/binding-win32-x64-msvc@1.2.19`, `@rolldown/pluginutils@1.1.0`, `@standard-schema/spec@1.1.0`, `@standard-schema/utils@0.3.0`, `@tybys/wasm-util@0.10.4`, `@types/d3-array@3.2.2`, `@types/d3-color@3.1.3`, `@types/d3-ease@3.0.2`
- **MIT** — `@types/d3-interpolate@3.0.4`, `@types/d3-path@3.1.1`, `@types/d3-scale@4.0.9`, `@types/d3-shape@3.2.0`, `@types/d3-time@3.0.4`, `@types/d3-timer@3.0.2`, `@types/debug@4.1.13`, `@types/estree@1.0.10`
- **MIT** — `@types/estree-jsx@1.0.5`, `@types/hast@3.0.5`, `@types/mdast@4.0.4`, `@types/ms@2.1.0`, `@types/react@19.3.0`, `@types/react-dom@19.3.0`, `@types/unist@3.0.3`, `@types/use-sync-external-store@0.0.6`
- **MIT** — `@vitejs/plugin-react@6.3.0`, `bail@2.0.2`, `ccount@2.0.1`, `character-entities@2.0.2`, `character-entities-html4@2.1.0`, `character-entities-legacy@3.0.0`, `character-reference-invalid@2.0.1`, `comma-separated-tokens@2.0.3`
- **MIT** — `csstype@3.2.3`, `debug@4.4.3`, `decimal.js-light@2.5.1`, `decode-named-character-reference@1.3.0`, `dequal@2.0.3`, `devlop@1.1.0`, `es-toolkit@1.53.2`, `estree-util-is-identifier-name@3.0.0`
- **MIT** — `eventemitter3@5.0.4`, `extend@3.0.2`, `fdir@6.5.0`, `fsevents@2.3.3`, `hast-util-to-jsx-runtime@2.3.7`, `hast-util-whitespace@3.0.0`, `html-url-attributes@3.0.1`, `immer@11.2.14`
- **MIT** — `inline-style-parser@0.2.9`, `is-alphabetical@2.0.1`, `is-alphanumerical@2.0.1`, `is-decimal@2.0.1`, `is-hexadecimal@2.0.1`, `is-plain-obj@4.1.0`, `longest-streak@3.1.0`, `mdast-util-from-markdown@2.1.0`
- **MIT** — `mdast-util-mdx-expression@2.0.1`, `mdast-util-mdx-jsx@3.2.2`, `mdast-util-mdxjs-esm@2.0.1`, `mdast-util-phrasing@4.1.0`, `mdast-util-to-hast@13.2.2`, `mdast-util-to-markdown@2.2.4`, `mdast-util-to-string@4.0.0`, `micromark@4.0.3`
- **MIT** — `micromark-core-commonmark@2.0.4`, `micromark-factory-destination@2.0.1`, `micromark-factory-label@2.0.1`, `micromark-factory-space@2.1.0`, `micromark-factory-title@2.0.1`, `micromark-factory-whitespace@2.0.1`, `micromark-util-character@2.1.1`, `micromark-util-chunked@2.0.1`
- **MIT** — `micromark-util-classify-character@2.0.1`, `micromark-util-combine-extensions@2.0.1`, `micromark-util-decode-numeric-character-reference@2.0.2`, `micromark-util-decode-string@2.0.1`, `micromark-util-edit-map@1.0.0`, `micromark-util-encode@2.0.1`, `micromark-util-html-tag-name@2.0.1`, `micromark-util-normalize-identifier@2.0.1`
- **MIT** — `micromark-util-resolve-all@2.0.1`, `micromark-util-sanitize-uri@2.0.1`, `micromark-util-subtokenize@2.1.0`, `micromark-util-symbol@2.0.1`, `micromark-util-types@2.0.3`, `ms@2.1.3`, `nanoid@3.3.20`, `oxlint@1.93.0`
- **MIT** — `parse-entities@4.0.2`, `@types/unist@2.0.11`, `picomatch@4.0.7`, `postcss@8.5.32`, `property-information@7.2.0`, `react@19.3.1`, `react-dom@19.3.1`, `react-is@19.3.1`
- **MIT** — `react-markdown@10.1.0`, `react-redux@9.3.1`, `recharts@3.11.3`, `redux@5.0.1`, `redux-thunk@3.1.0`, `remark-parse@11.0.0`, `remark-rehype@11.1.2`, `reselect@5.2.0`
- **MIT** — `rolldown@1.2.19`, `scheduler@0.28.0`, `space-separated-tokens@2.0.2`, `stringify-entities@4.0.5`, `style-to-object@2.0.2`, `tiny-invariant@1.3.3`, `tinyglobby@0.2.17`, `trim-lines@3.0.1`
- **MIT** — `trough@2.2.0`, `unified@11.0.5`, `unist-util-is@6.0.1`, `unist-util-position@5.0.0`, `unist-util-stringify-position@4.0.0`, `unist-util-visit@5.2.0`, `unist-util-visit-parents@6.1.0`, `use-sync-external-store@1.7.0`
- **MIT** — `vfile@6.0.3`, `vfile-message@4.0.4`, `vite@8.3.8`, `zwitch@2.0.4`
- **MPL-2.0** — `lightningcss@1.33.0`, `lightningcss-android-arm64@1.33.0`, `lightningcss-darwin-arm64@1.33.0`, `lightningcss-darwin-x64@1.33.0`, `lightningcss-freebsd-x64@1.33.0`, `lightningcss-linux-arm-gnueabihf@1.33.0`, `lightningcss-linux-arm64-gnu@1.33.0`, `lightningcss-linux-arm64-musl@1.33.0`
- **MPL-2.0** — `lightningcss-linux-x64-gnu@1.33.0`, `lightningcss-linux-x64-musl@1.33.0`, `lightningcss-win32-arm64-msvc@1.33.0`, `lightningcss-win32-x64-msvc@1.33.0`
