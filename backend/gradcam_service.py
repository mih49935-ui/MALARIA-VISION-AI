import time
import uuid
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image, ImageOps
from ai_inference import MAX_IMAGE_PIXELS, MAX_IMAGE_SIDE
from runtime_environment import upload_root


ALGORITHM_VERSION = "gradcam-v1"
TARGET_LAYER_NAME = "Conv_1"
INNER_MODEL_NAME = "mobilenetv2_1.00_224"
PROJECT_DIR = Path(__file__).resolve().parent.parent
GRADCAM_DIR = upload_root() / "gradcam"
GRADCAM_DIR.mkdir(parents=True, exist_ok=True)
_grad_model_lock = Lock()


class GradCAMError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _build_grad_model(model):
    import tensorflow as tf

    try:
        inner = model.get_layer(INNER_MODEL_NAME)
        target_layer = inner.get_layer(TARGET_LAYER_NAME)
    except ValueError as exc:
        raise GradCAMError("Không tìm thấy lớp tích chập phù hợp trong mô hình lồng nhau") from exc
    return tf.keras.Model(inputs=inner.input, outputs=[target_layer.output, inner.output])


def _blue_yellow_red_colormap(normalized: np.ndarray) -> np.ndarray:
    x = np.clip(normalized.astype(np.float32), 0.0, 1.0)
    stops = np.array([
        [30, 86, 180],
        [55, 200, 195],
        [255, 242, 70],
        [238, 62, 47],
    ], dtype=np.float32)
    positions = np.array([0.0, 0.45, 0.75, 1.0], dtype=np.float32)
    rgb = np.empty((x.shape[0], x.shape[1], 3), dtype=np.uint8)
    for channel in range(3):
        rgb[:, :, channel] = np.interp(x.ravel(), positions, stops[:, channel]).reshape(x.shape).clip(0, 255).astype(np.uint8)
    return rgb


def generate_gradcam(original_path: Path, model, predicted_label: str):
    start = time.perf_counter()
    if not original_path.is_file():
        raise GradCAMError("Không tìm thấy ảnh gốc của lần phân tích")

    try:
        with Image.open(original_path) as source:
            width, height = source.size
            if min(width, height) < 16 or max(width, height) > MAX_IMAGE_SIDE or width * height > MAX_IMAGE_PIXELS:
                raise GradCAMError("Kích thước ảnh gốc không hợp lệ")
            source.verify()
        with Image.open(original_path) as source:
            original = ImageOps.exif_transpose(source).convert("RGB")
    except GradCAMError:
        raise
    except Exception as exc:
        raise GradCAMError("Ảnh gốc không hợp lệ hoặc không thể đọc") from exc

    import tensorflow as tf

    resized = original.resize((224, 224), Image.Resampling.BILINEAR)
    pixels = np.asarray(resized, dtype=np.float32)
    tensor = tf.convert_to_tensor(pixels)
    tensor = tf.keras.applications.mobilenet_v2.preprocess_input(tensor)
    tensor = tf.expand_dims(tensor, axis=0)

    if tuple(tensor.shape) != (1, 224, 224, 3):
        raise GradCAMError("Tensor tiền xử lý không hợp lệ")

    with _grad_model_lock:
        grad_model = _build_grad_model(model)

    with tf.GradientTape() as tape:
        tape.watch(tensor)
        feature_maps, inner_output = grad_model(tensor, training=False)
        x = model.get_layer("global_average_pooling2d")(inner_output)
        x = model.get_layer("dropout")(x, training=False)
        outputs = model.get_layer("dense")(x)
        sigmoid = tf.cast(tf.reshape(outputs, (-1,))[0], tf.float32)
        if predicted_label == "Uninfected":
            target_score = sigmoid
        elif predicted_label == "Parasitized":
            target_score = 1.0 - sigmoid
        else:
            raise GradCAMError("Nhãn mục tiêu Grad-CAM không hợp lệ")

    gradients = tape.gradient(target_score, feature_maps)
    if gradients is None:
        raise GradCAMError("Không tính được gradient cho lớp mục tiêu")

    gradients = tf.cast(gradients, tf.float32)
    feature_maps = tf.cast(feature_maps, tf.float32)

    pooled = tf.reduce_mean(gradients, axis=(0, 1, 2)).numpy()
    fmap = feature_maps[0].numpy()
    heatmap = np.sum(fmap * pooled[None, None, :], axis=-1)
    heatmap = np.maximum(heatmap, 0.0)

    finite = np.isfinite(heatmap)
    if not np.all(finite):
        heatmap = np.nan_to_num(heatmap, nan=0.0, posinf=0.0, neginf=0.0)

    maximum = float(np.max(heatmap)) if heatmap.size else 0.0
    minimum = float(np.min(heatmap)) if heatmap.size else 0.0
    if not np.isfinite(maximum) or maximum <= 1e-8 or np.allclose(heatmap, heatmap.flat[0]):
        raise GradCAMError("Heatmap rỗng hoặc gradient bằng 0")

    heatmap = (heatmap - minimum) / max(maximum - minimum, 1e-8)
    heatmap = np.nan_to_num(heatmap, nan=0.0, posinf=1.0, neginf=0.0)

    heatmap_small = Image.fromarray((heatmap * 255.0).astype(np.uint8), mode="L")
    heatmap_resized = heatmap_small.resize(original.size, Image.Resampling.BILINEAR)
    heatmap_normalized = np.asarray(heatmap_resized, dtype=np.float32) / 255.0
    colored = _blue_yellow_red_colormap(heatmap_normalized)

    heatmap_image = Image.fromarray(colored, mode="RGB")
    overlay_image = Image.blend(original, heatmap_image, alpha=0.45)

    stem = uuid.uuid4().hex
    heatmap_path = GRADCAM_DIR / f"{stem}_heatmap.png"
    overlay_path = GRADCAM_DIR / f"{stem}_overlay.png"
    written = []
    try:
        for path, image in ((heatmap_path, heatmap_image), (overlay_path, overlay_image)):
            with path.open("xb") as output:
                written.append(path)
                image.save(output, format="PNG", optimize=True)
    except Exception:
        for path in written:
            path.unlink(missing_ok=True)
        raise

    elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))

    heatmap_relative = str(heatmap_path.relative_to(PROJECT_DIR)).replace("\\", "/")
    overlay_relative = str(overlay_path.relative_to(PROJECT_DIR)).replace("\\", "/")

    return {
        "heatmap_path": heatmap_relative,
        "overlay_path": overlay_relative,
        "target_class": predicted_label,
        "target_layer": TARGET_LAYER_NAME,
        "algorithm_version": ALGORITHM_VERSION,
        "processing_time_ms": elapsed_ms,
        "model_name": "MobileNetV2",
    }
