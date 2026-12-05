import argparse
import csv
import json
import sys
import time
import traceback
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
import tensorflow_datasets as tfds

from prepare_dataset import (
    BATCH_SIZE,
    DATA_DIR,
    IMAGE_SIZE,
    SEED,
    make_dataset,
)

SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCRIPT_DIR / "outputs"
MODELS_DIR = SCRIPT_DIR / "models"
MAX_EPOCHS = 10


def build_model():
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3))
    x = base_model(inputs, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.3)(x)
    outputs = tf.keras.layers.Dense(1, activation="sigmoid")(x)

    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss=tf.keras.losses.BinaryCrossentropy(),
        metrics=[
            tf.keras.metrics.BinaryAccuracy(name="accuracy"),
            tf.keras.metrics.Precision(name="precision_uninfected"),
            tf.keras.metrics.Recall(name="recall_uninfected"),
        ],
    )
    return model


def save_training_plot(history):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))

    axes[0].plot(history.history["loss"], marker="o", label="Train")
    axes[0].plot(history.history["val_loss"], marker="o", label="Validation")
    axes[0].set_title("Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].plot(history.history["accuracy"], marker="o", label="Train")
    axes[1].plot(history.history["val_accuracy"], marker="o", label="Validation")
    axes[1].set_title("Accuracy")
    axes[1].set_xlabel("Epoch")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    plt.tight_layout()
    loss_accuracy_path = OUTPUT_DIR / "mobilenetv2_full_learning_curves.png"
    fig.savefig(loss_accuracy_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return loss_accuracy_path


TRAIN_LOG_PATH = OUTPUT_DIR / "mobilenetv2_full_training.log"
TRAIN_CSV_LOG_PATH = OUTPUT_DIR / "mobilenetv2_full_training.csv"


class TrainingProgressLogger(tf.keras.callbacks.Callback):
    def on_train_begin(self, logs=None):
        with TRAIN_LOG_PATH.open("a", encoding="utf-8") as log:
            log.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Training started: requested_epochs={MAX_EPOCHS}\n")

    def on_epoch_end(self, epoch, logs=None):
        logs = logs or {}
        message = (
            f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] "
            f"epoch={epoch + 1}/{MAX_EPOCHS} "
            + " ".join(f"{key}={value:.6f}" for key, value in sorted(logs.items()))
        )
        with TRAIN_LOG_PATH.open("a", encoding="utf-8") as log:
            log.write(message + "\n")

    def on_train_end(self, logs=None):
        with TRAIN_LOG_PATH.open("a", encoding="utf-8") as log:
            log.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Training ended\n")


def get_resume_baseline():
    if not TRAIN_CSV_LOG_PATH.is_file():
        return None

    val_losses = []
    with TRAIN_CSV_LOG_PATH.open("r", encoding="utf-8", newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            value = row.get("val_loss")
            if value:
                val_losses.append(float(value))
    return min(val_losses) if val_losses else None


def parse_arguments():
    parser = argparse.ArgumentParser(description="Huấn luyện hoặc resume MobileNetV2 MALARIA")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Tải checkpoint hiện có và tiếp tục từ epoch 2/10",
    )
    return parser.parse_args()


def main(resume=False):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    checkpoint_path = MODELS_DIR / "malaria_mobilenetv2.keras"

    with TRAIN_LOG_PATH.open("a", encoding="utf-8") as log:
        log.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Preparing training session resume={resume}\n")

    tf.random.set_seed(SEED)

    dataset, info = tfds.load(
        "malaria",
        split="train",
        with_info=True,
        as_supervised=True,
        data_dir=str(DATA_DIR),
    )

    total_images = info.splits["train"].num_examples
    label_names = info.features["label"].names
    print("Label TFDS:", label_names)

    label_config = json.loads((SCRIPT_DIR / "label_config.json").read_text(encoding="utf-8"))
    expected = {"parasitized": 0, "uninfected": 1}
    if label_names != ["parasitized", "uninfected"]:
        raise RuntimeError("Thu tu nhan TFDS khong khop voi mapping Parasitized/Uninfected")
    if label_config["tfds_name_to_model_index"] != expected:
        raise RuntimeError("Thu tu nhan trong label_config.json khong khop voi TensorFlow Datasets")

    shuffled = dataset.shuffle(total_images, seed=SEED, reshuffle_each_iteration=False)
    train_count = int(total_images * 0.70)
    validation_count = int(total_images * 0.15)

    train_dataset = shuffled.take(train_count)
    remaining = shuffled.skip(train_count)
    validation_dataset = remaining.take(validation_count)
    test_dataset = remaining.skip(validation_count)

    actual_train = sum(1 for _ in train_dataset)
    actual_validation = sum(1 for _ in validation_dataset)
    actual_test = sum(1 for _ in test_dataset)

    train_steps = (actual_train + BATCH_SIZE - 1) // BATCH_SIZE
    validation_steps = (actual_validation + BATCH_SIZE - 1) // BATCH_SIZE

    train_pipeline = make_dataset(train_dataset, training=True)
    validation_pipeline = make_dataset(validation_dataset)

    print("Kiem tra so luong batch:")
    print(f"  Train: {actual_train} anh -> {train_steps} batch/epoch")
    print(f"  Validation: {actual_validation} anh -> {validation_steps} batch")
    print(f"  Test: {actual_test} anh -> KHONG SU DUNG")
    print("  Thoi gian du kien: du doan tu trial 320 anh, 10 batch/epoch, 22 giay/epoch.")
    print("  CPU: 603 batch train/epoch va 130 batch validation; tong thoi gian co the rat lon, can chay lien tuc.")

    if resume:
        if not checkpoint_path.is_file():
            raise FileNotFoundError(f"Không thể resume: không tìm thấy checkpoint {checkpoint_path}")
        print(f"=== RESUME TU CHECKPOINT: {checkpoint_path} ===")
        model = tf.keras.models.load_model(checkpoint_path)
        with TRAIN_LOG_PATH.open("a", encoding="utf-8") as log:
            log.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Resume model loaded: {checkpoint_path}\n")
    else:
        print("=== HUAN LUYEN DU MOBILENETV2 10 EPOCH - CPU ===")
        model = build_model()

    model.summary(print_fn=lambda line: print(line))

    baseline_val_loss = get_resume_baseline() if resume else None
    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            min_delta=0.001,
            restore_best_weights=True,
            baseline=baseline_val_loss,
        ),
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(checkpoint_path),
            monitor="val_loss",
            save_best_only=True,
            mode="min",
            save_weights_only=False,
            verbose=1,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=2,
            min_lr=1e-6,
            mode="min",
        ),
        tf.keras.callbacks.CSVLogger(str(TRAIN_CSV_LOG_PATH), append=resume),
        TrainingProgressLogger(),
    ]

    if resume and baseline_val_loss is not None:
        print(f"Khôi phục baseline val_loss={baseline_val_loss:.6f} cho EarlyStopping")

    initial_epoch = 1 if resume else 0
    start = time.perf_counter()
    history = model.fit(
        train_pipeline,
        validation_data=validation_pipeline,
        epochs=MAX_EPOCHS,
        initial_epoch=initial_epoch,
        steps_per_epoch=train_steps,
        validation_steps=validation_steps,
        callbacks=callbacks,
        verbose=1,
    )
    elapsed = time.perf_counter() - start

    if not checkpoint_path.is_file():
        raise RuntimeError("Khong tim thay file checkpoint sau huan luyen")

    loaded_model = tf.keras.models.load_model(checkpoint_path)
    print(f"Da tai lai model thanh cong: {checkpoint_path}")

    loaded_eval = loaded_model.evaluate(
        validation_pipeline,
        steps=validation_steps,
        verbose=1,
        return_dict=True,
    )

    all_labels = []
    all_predictions = []
    for images, labels in validation_pipeline.as_numpy_iterator():
        probabilities = loaded_model.predict(images, verbose=0).reshape(-1)
        all_predictions.append(probabilities)
        all_labels.append(np.asarray(labels).reshape(-1))

    y_true = np.concatenate(all_labels)
    y_prob = np.concatenate(all_predictions)
    y_pred_uninfected = (y_prob >= 0.5).astype(np.float32)
    y_pred_parasitized = 1.0 - y_pred_uninfected

    true_positives = int(np.sum((y_true == 0.0) & (y_pred_parasitized == 1.0)))
    false_positives = int(np.sum((y_true == 1.0) & (y_pred_parasitized == 1.0)))
    false_negatives = int(np.sum((y_true == 0.0) & (y_pred_uninfected == 1.0)))
    true_negatives = int(np.sum((y_true == 1.0) & (y_pred_uninfected == 1.0)))

    parasitized_precision = true_positives / (true_positives + false_positives) if true_positives + false_positives else 0.0
    parasitized_recall = true_positives / (true_positives + false_negatives) if true_positives + false_negatives else 0.0
    parasitized_f1 = (
        2.0 * parasitized_precision * parasitized_recall / (parasitized_precision + parasitized_recall)
        if parasitized_precision + parasitized_recall else 0.0
    )

    actual_epochs = len(history.history["loss"])
    epoch_seconds = elapsed / actual_epochs if actual_epochs else 0
    initial_epoch = 1 if resume else 0
    best_epoch_index = int(np.argmin(history.history["val_loss"]))

    if resume:
        new_best_loss = float(history.history["val_loss"][best_epoch_index])
        old_best_loss = get_resume_baseline()
        if old_best_loss is not None and new_best_loss >= old_best_loss:
            best_epoch = 1
            best_epoch_index = 0
        else:
            best_epoch = initial_epoch + best_epoch_index + 1
    else:
        best_epoch = best_epoch_index + 1

    completed_epochs = (initial_epoch + actual_epochs) if resume else actual_epochs

    plot_path = save_training_plot(history)

    history_path = OUTPUT_DIR / "mobilenetv2_full_history.json"
    history_report = {
        "seed": SEED,
        "epochs_requested": MAX_EPOCHS,
        "epochs_completed": completed_epochs,
        "resumed": resume,
        "initial_epoch": initial_epoch,
        "early_stopped": completed_epochs < MAX_EPOCHS,
        "best_epoch": best_epoch,
        "history": history.history,
    }
    history_path.write_text(json.dumps(history_report, indent=2, ensure_ascii=False), encoding="utf-8")

    report = {
        "run_type": "full CPU training",
        "mode": "frozen-backbone transfer learning",
        "test_set_used": False,
        "resumed": resume,
        "resumed_from_epoch": 1 if resume else None,
        "epochs_requested": MAX_EPOCHS,
        "epochs_completed": completed_epochs,
        "early_stopped": completed_epochs < MAX_EPOCHS,
        "best_epoch": best_epoch,
        "train_images": actual_train,
        "validation_images": actual_validation,
        "test_images_not_used": actual_test,
        "batch_size": BATCH_SIZE,
        "train_steps_per_epoch": train_steps,
        "validation_steps": validation_steps,
        "elapsed_seconds": round(elapsed, 3),
        "average_seconds_per_epoch": round(epoch_seconds, 3),
        "best_train_accuracy": round(float(history.history["accuracy"][best_epoch_index]), 6),
        "best_validation_accuracy": round(float(history.history["val_accuracy"][best_epoch_index]), 6),
        "best_validation_loss": round(float(history.history["val_loss"][best_epoch_index]), 6),
        "best_validation_precision_metric": round(float(history.history["val_precision_uninfected"][best_epoch_index]), 6),
        "best_validation_recall_metric": round(float(history.history["val_recall_uninfected"][best_epoch_index]), 6),
        "loaded_model_validation_loss": round(float(loaded_eval["loss"]), 6),
        "loaded_model_validation_accuracy": round(float(loaded_eval["accuracy"]), 6),
        "label_semantics": {
            "parasitized_tfds_index": 0,
            "uninfected_tfds_index": 1,
            "binary_model_label_parasitized": 0,
            "binary_model_label_uninfected": 1,
            "threshold": 0.5,
            "probability_below_threshold": "Parasitized",
            "probability_at_or_above_threshold": "Uninfected",
        },
        "parasitized_precision": round(parasitized_precision, 6),
        "parasitized_recall": round(parasitized_recall, 6),
        "parasitized_f1": round(parasitized_f1, 6),
        "confusion_matrix_parasitized_positive": {
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "true_negatives": true_negatives,
        },
        "label_config": str(SCRIPT_DIR / "label_config.json"),
        "checkpoint": str(checkpoint_path),
        "history": str(history_path),
        "learning_curves": str(plot_path),
    }

    report_path = OUTPUT_DIR / "mobilenetv2_full_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== KET QUAHUAN LUYEN ===")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    args = parse_arguments()
    try:
        main(resume=args.resume)
    except BaseException as exc:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        with TRAIN_LOG_PATH.open("a", encoding="utf-8") as log:
            log.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] ERROR: {type(exc).__name__}: {exc}\n")
            log.write(traceback.format_exc())
        raise
