from io import BytesIO
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


IMAGE_SIZE = (224, 224)
MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MODEL_NAME = "MobileNetV2"

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
CHECKPOINT_PATH = PROJECT_DIR / "ai_training" / "models" / "malaria_mobilenetv2.keras"

_model = None
_model_lock = Lock()


class ImageValidationError(ValueError):
    pass


def is_model_available():
    return CHECKPOINT_PATH.is_file()


def is_model_loaded():
    return _model is not None


def load_mobilenetv2_model():
    global _model

    if _model is not None:
        return _model

    with _model_lock:
        if _model is not None:
            return _model

        if not CHECKPOINT_PATH.is_file():
            raise FileNotFoundError(f"Không tìm thấy checkpoint: {CHECKPOINT_PATH}")

        import tensorflow as tf

        _model = tf.keras.models.load_model(CHECKPOINT_PATH)

        input_shape = tuple(_model.input_shape)
        if input_shape[1:] != (224, 224, 3):
            raise RuntimeError(
                f"Kích thước đầu vào mô hình không hợp lệ: {input_shape}; "
                "expected (None, 224, 224, 3)"
            )

        return _model


def validate_and_preprocess_image(content: bytes, content_type: str | None, filename: str | None):
    if not content:
        raise ImageValidationError("File ảnh trống")

    if len(content) > MAX_IMAGE_BYTES:
        raise ImageValidationError("Dung lượng ảnh vượt quá 10 MB")

    extension = Path(filename or "").suffix.lower()
    normalized_type = (content_type or "").lower().split(";", 1)[0].strip()

    if extension not in ALLOWED_EXTENSIONS:
        raise ImageValidationError("Chỉ hỗ trợ JPG, JPEG, PNG hoặc WEBP")
    if normalized_type not in ALLOWED_MIME_TYPES:
        raise ImageValidationError("Loại file không phải ảnh JPG, PNG hoặc WEBP")

    try:
        with Image.open(BytesIO(content)) as source:
            source.verify()

        with Image.open(BytesIO(content)) as source:
            image = ImageOps.exif_transpose(source)
            image = image.convert("RGB")
            image = image.resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
            pixels = np.asarray(image, dtype=np.float32)

    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError("Nội dung file không phải ảnh hợp lệ") from exc

    import tensorflow as tf

    tensor = tf.convert_to_tensor(pixels)
    tensor = tf.keras.applications.mobilenet_v2.preprocess_input(tensor)
    tensor = tf.expand_dims(tensor, axis=0)

    if tuple(tensor.shape) != (1, 224, 224, 3):
        raise RuntimeError(f"Tensor tiền xử lý không hợp lệ: {tuple(tensor.shape)}")

    return tensor


def predict_blood_cell(content: bytes, content_type: str | None, filename: str | None):
    tensor = validate_and_preprocess_image(content, content_type, filename)
    model = load_mobilenetv2_model()

    sigmoid_output = float(model.predict(tensor, verbose=0).reshape(-1)[0])
    sigmoid_output = min(max(sigmoid_output, 0.0), 1.0)

    uninfected_probability = sigmoid_output
    parasitized_probability = 1.0 - sigmoid_output

    predicted_label = "Uninfected" if sigmoid_output >= 0.5 else "Parasitized"

    return {
        "predicted_label": predicted_label,
        "parasitized_probability": round(parasitized_probability, 6),
        "uninfected_probability": round(uninfected_probability, 6),
        "model_name": MODEL_NAME,
    }
