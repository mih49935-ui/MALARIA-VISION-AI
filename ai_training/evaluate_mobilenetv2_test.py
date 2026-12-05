import json
import traceback
from pathlib import Path

import numpy as np
import tensorflow as tf
import tensorflow_datasets as tfds

from prepare_dataset import BATCH_SIZE, DATA_DIR, SEED, make_dataset


SCRIPT_DIR = Path(__file__).resolve().parent
CHECKPOINT_PATH = SCRIPT_DIR / "models" / "malaria_mobilenetv2.keras"
OUTPUT_DIR = SCRIPT_DIR / "outputs"
REPORT_PATH = OUTPUT_DIR / "mobilenetv2_test_report.json"
LOG_PATH = OUTPUT_DIR / "mobilenetv2_test_evaluation.log"
LABEL_CONFIG_PATH = SCRIPT_DIR / "label_config.json"


def write_log(message):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    line = f"{message}\n"
    print(line, end="", flush=True)
    with LOG_PATH.open("a", encoding="utf-8") as log:
        log.write(line)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text("", encoding="utf-8")

    write_log("[1/7] Loading model")
    if not CHECKPOINT_PATH.is_file():
        raise FileNotFoundError(f"Không tìm thấy checkpoint: {CHECKPOINT_PATH}")

    checkpoint_bytes = CHECKPOINT_PATH.stat().st_size
    model = tf.keras.models.load_model(CHECKPOINT_PATH)
    write_log(f"Model loaded: {CHECKPOINT_PATH}")

    write_log("[2/7] Loading Test")
    label_config = json.loads(LABEL_CONFIG_PATH.read_text(encoding="utf-8"))
    expected_mapping = {"parasitized": 0, "uninfected": 1}

    dataset, info = tfds.load(
        "malaria",
        split="train",
        with_info=True,
        as_supervised=True,
        data_dir=str(DATA_DIR),
    )

    total_images = info.splits["train"].num_examples
    label_names = info.features["label"].names
    if label_names != ["parasitized", "uninfected"]:
        raise RuntimeError("Thứ tự nhãn TFDS không khớp mapping Parasitized/Uninfected")
    if label_config["tfds_name_to_model_index"] != expected_mapping:
        raise RuntimeError("label_config.json không khớp mapping Parasitized/Uninfected")

    shuffled = dataset.shuffle(total_images, seed=SEED, reshuffle_each_iteration=False)
    train_count = int(total_images * 0.70)
    validation_count = int(total_images * 0.15)

    remaining = shuffled.skip(train_count)
    validation_dataset = remaining.take(validation_count)
    test_dataset = remaining.skip(validation_count)

    actual_validation_count = sum(1 for _ in validation_dataset)
    actual_test_count = sum(1 for _ in test_dataset)

    if actual_validation_count != 4133:
        raise RuntimeError(
            f"Validation count không khớp: expected=4133, actual={actual_validation_count}"
        )
    if actual_test_count != 4135:
        raise RuntimeError(
            f"Test count không khớp: expected=4135, actual={actual_test_count}"
        )

    test_steps = (actual_test_count + BATCH_SIZE - 1) // BATCH_SIZE

    if total_images != 27558:
        raise RuntimeError(
            f"Dataset total không khớp: expected=27558, actual={total_images}"
        )

    accounted_images = train_count + actual_validation_count + actual_test_count
    if accounted_images != total_images:
        raise RuntimeError(
            f"Split không khớp tổng dataset: {accounted_images} != {total_images}"
        )

    test_pipeline = make_dataset(test_dataset)
    write_log(
        f"Test loaded: images={actual_test_count}, "
        f"batches={test_steps}, batch_size={BATCH_SIZE}"
    )

    write_log("[3/7] Evaluating")
    write_log("[4/7] Predicting")

    loss_sum = 0.0
    predicted_count = 0
    correct_count = 0

    true_positives = 0
    false_positives = 0
    false_negatives = 0
    true_negatives = 0

    for batch_index, (images, labels) in enumerate(
        test_pipeline.take(test_steps).as_numpy_iterator(),
        start=1,
    ):
        if batch_index == 1:
            write_log(
                f"Test tensor check: shape={tuple(images.shape)}, dtype={images.dtype}"
            )
            if tuple(images.shape[1:]) != (224, 224, 3):
                raise RuntimeError(
                    f"Tensor đầu vào không hợp lệ: {tuple(images.shape)}; "
                    "expected (batch_size, 224, 224, 3)"
                )

        probabilities = model.predict(images, verbose=0).reshape(-1).astype(np.float32)
        y_true = np.asarray(labels).reshape(-1).astype(np.float32)

        y_pred_uninfected = (probabilities >= 0.5).astype(np.float32)
        y_pred_parasitized = 1.0 - y_pred_uninfected

        batch_size = int(y_true.shape[0])
        predicted_count += batch_size
        correct_count += int(np.sum(y_true == y_pred_uninfected))

        losses = tf.keras.losses.binary_crossentropy(y_true, probabilities).numpy()
        loss_sum += float(np.sum(losses))

        true_positives += int(np.sum((y_true == 0.0) & (y_pred_parasitized == 1.0)))
        false_positives += int(np.sum((y_true == 1.0) & (y_pred_parasitized == 1.0)))
        false_negatives += int(np.sum((y_true == 0.0) & (y_pred_uninfected == 1.0)))
        true_negatives += int(np.sum((y_true == 1.0) & (y_pred_uninfected == 1.0)))

        if batch_index % 10 == 0 or batch_index == test_steps:
            write_log(f"Predicted batch {batch_index}/{test_steps}")

    if predicted_count != actual_test_count:
        raise RuntimeError(
            f"Số ảnh dự đoán không khớp: expected={actual_test_count}, "
            f"actual={predicted_count}"
        )

    write_log("[5/7] Calculating metrics")
    test_loss = loss_sum / predicted_count
    test_accuracy = correct_count / predicted_count

    parasitized_precision = (
        true_positives / (true_positives + false_positives)
        if true_positives + false_positives
        else 0.0
    )
    parasitized_recall = (
        true_positives / (true_positives + false_negatives)
        if true_positives + false_negatives
        else 0.0
    )
    parasitized_f1 = (
        2.0 * parasitized_precision * parasitized_recall
        / (parasitized_precision + parasitized_recall)
        if parasitized_precision + parasitized_recall
        else 0.0
    )

    report = {
        "checkpoint": str(CHECKPOINT_PATH),
        "checkpoint_bytes": checkpoint_bytes,
        "training_performed": False,
        "model_updated": False,
        "test_set_used": True,
        "dataset_split": "test",
        "test_images": predicted_count,
        "test_batches": test_steps,
        "test_loss": round(test_loss, 6),
        "test_binary_crossentropy_loss": round(test_loss, 6),
        "test_accuracy": round(test_accuracy, 6),
        "evaluation_method": "single-pass batch prediction",
        "parasitized_precision": round(parasitized_precision, 6),
        "parasitized_recall": round(parasitized_recall, 6),
        "parasitized_f1": round(parasitized_f1, 6),
        "confusion_matrix": {
            "labels": ["Parasitized", "Uninfected"],
            "rows_are_actual": True,
            "matrix": [
                [true_positives, false_negatives],
                [false_positives, true_negatives],
            ],
        },
        "confusion_matrix_parasitized_positive": {
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "true_negatives": true_negatives,
        },
        "split": {
            "seed": SEED,
            "dataset_total": total_images,
            "train_images": train_count,
            "validation_images": actual_validation_count,
            "test_images": actual_test_count,
            "accounted_images": train_count + actual_validation_count + actual_test_count,
            "train_formula": "int(total_images * 0.70)",
            "validation_formula": "int(total_images * 0.15)",
            "test_formula": "remaining after take(train_count), then skip(validation_count)",
            "test_not_used_for_training": True,
        },
        "preprocessing": {
            "resize": [224, 224],
            "color_mode": "RGB",
            "mobilenetv2_preprocess_input_calls": 1,
            "divide_by_255": False,
        },
        "label_semantics": {
            "parasitized_tfds_index": 0,
            "uninfected_tfds_index": 1,
            "binary_model_label_parasitized": 0,
            "binary_model_label_uninfected": 1,
            "threshold": 0.5,
            "probability_below_threshold": "Parasitized",
            "probability_at_or_above_threshold": "Uninfected",
        },
        "test_loss_calculation": "mean of per-image BinaryCrossentropy over all test images",
    }

    write_log("[6/7] Saving JSON")
    temp_path = REPORT_PATH.with_suffix(".json.tmp")
    temp_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    temp_path.replace(REPORT_PATH)

    write_log(f"Saved report: {REPORT_PATH}")
    write_log("[7/7] Completed")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except BaseException as exc:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        message = f"ERROR: {type(exc).__name__}: {exc}"
        write_log(message)
        write_log(traceback.format_exc())
        raise
