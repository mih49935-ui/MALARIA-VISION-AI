# Đặc tả MobileNetV2, Grad-CAM và trợ lý Gemini

## Phạm vi và nguồn

Đặc tả này mô tả implementation và artifacts hiện có; không huấn luyện lại model. Nguồn chính: `backend/ai_inference.py`, `backend/main.py`, `backend/gradcam.py`, `backend/ai_chat.py`, `ai_training/`, các evaluation JSON/CSV và báo cáo 21.4.4–21.4.5.

## MobileNetV2

| Thuộc tính | Giá trị đã ghi nhận |
|---|---|
| Kiến trúc | TensorFlow/Keras MobileNetV2 pretrained ImageNet, input 224×224×3, backbone frozen. |
| Head | GlobalAveragePooling2D → Dropout(0.3) → Dense(1, sigmoid). |
| Nhãn | sigmoid ≥ 0.5 → Uninfected; < 0.5 → Parasitized. Index TFDS: Parasitized=0, Uninfected=1. |
| Preprocess | RGB, resize 224×224 và `mobilenet_v2.preprocess_input` một lần. |
| Huấn luyện ghi trong code | Adam 1e-3, BinaryCrossentropy, batch 32, tối đa 10 epoch; EarlyStopping patience 3, ReduceLROnPlateau factor .5/patience 2/min LR 1e-6, ModelCheckpoint. |
| Dataset | TFDS malaria, 27,558 ảnh: train 19,290 / validation 4,133 / test 4,135, seed 42, tỷ lệ 70/15/15; split ảnh, không phải split theo bệnh nhân. Hệ thống sau bước 21.5.1A không nhận hồ sơ bệnh nhân cho phân tích mới. |

### Kết quả đánh giá đã lưu

| Tập | Accuracy | Precision | Recall/sensitivity | Specificity | F1 | ROC-AUC | AP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Test, deep evaluation | 0.927207 | 0.953854 | 0.895177 | 0.958155 | 0.923585 | 0.977717 | 0.976222 |
| Validation | 0.930317 | 0.954451 | 0.902153 | — | 0.927565 | — | — |

Test confusion matrix: TP 1,819; TN 2,015; FP 88; FN 213 (4,135 ảnh). Deep evaluation test loss 0.196172; `mobilenetv2_test_report.json` ghi Keras test loss 0.006137 với cùng accuracy/confusion matrix. Không gộp hai loss vì cách tính/nguồn báo cáo khác nhau. Inference average được ghi 12.884 ms trong evaluation. Các chỉ số này là kết quả artifacts đã lưu, không phải cam kết hiệu năng lâm sàng.

Training CSV hiện có một hàng (epoch 1); log ghi lần train đầu tiên hoàn thành, lần resume sau đó bị `KeyboardInterrupt`. Không tuyên bố 10 epoch hoàn tất. CPU trial riêng là 2 epoch trên 320 train/160 validation, không phải checkpoint cuối.

## Grad-CAM

API tạo overlay giải thích từ lớp cuối convolutional `Conv_1`; thuật pháp/phiên bản ghi nhận `gradcam-v1`. Overlay hỗ trợ diễn giải vùng ảnh tác động lên dự đoán, không phải segmentation hoặc kết luận chẩn đoán. File được truy xuất qua API có kiểm tra quyền; không public upload.

## Gemini

Model mặc định cấu hình: `gemini-3.5-flash-lite`; loại API: Gemini Developer API `generateContent`, qua Google GenAI SDK (`google-genai` 1.75.0 trong môi trường đã kiểm tra). Chính sách chỉ cho câu hỏi giáo dục thuộc allowlist. Nội dung câu hỏi được gửi tới provider mock trong test; không gửi ảnh, kết quả phân tích hoặc thông tin cá nhân; dữ liệu hồ sơ legacy không thuộc request phân tích mới. Consent/rate limiting được kiểm tra.

Ở phiên bản trước, kiểm thử Gemini mock PASS gồm thành công, lỗi API, timeout, model không khả dụng và chặn ngoài phạm vi. Gemini API thật NOT TESTED; không xác nhận hoạt động trực tuyến, quota hoặc billing.

## Ranh giới kết luận

Không huấn luyện lại model, không thay checkpoint, không gọi Gemini API thật hay Gmail SMTP thật trong quá trình kiểm thử bàn giao, và không suy rộng các chỉ số dataset thành hiệu quả sử dụng lâm sàng. Xem [TESTING_SUMMARY.md](TESTING_SUMMARY.md) và [FINAL_RELEASE_REVIEW_REPORT.md](FINAL_RELEASE_REVIEW_REPORT.md) về bằng chứng kiểm thử hiện hành.

## Ghi dữ liệu và đánh giá trong 21.5.1B–C

Lifespan không ghi mô hình. Khi lần đầu cần ID, backend/db.py tra tên, phiên bản và đường dẫn checkpoint. Lúc chưa có, truy vấn lại với UPDLOCK và HOLDLOCK trong giao dịch trước khi thêm. backend/model_evaluation_repository.py áp dụng cùng cơ chế cho thao tác lưu đánh giá theo ModelID, dataset, số mẫu, accuracy và ROC AUC. Kết quả thử song song nằm trong [báo cáo hồi quy](STEP_21_5_1C_REGRESSION_REPORT.md).

GET /api/model-evaluation/latest đọc tệp đánh giá và tra metadata. Nếu chưa có bản ghi khớp, evaluation_id và evaluated_at là null. Chỉ xem trang không tạo lịch sử. Không dùng các trường so khớp này làm mã định danh duy nhất cho mọi lần huấn luyện. Dashboard đọc trạng thái Gemini tại chỗ. POST /api/chat/test yêu cầu confirm_provider_call=true và có thể phát sinh chi phí ngoài môi trường mock.
