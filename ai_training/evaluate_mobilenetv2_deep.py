import csv
import json
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
import tensorflow_datasets as tfds
from sklearn.metrics import roc_auc_score, roc_curve, precision_recall_curve, average_precision_score

SEED = 42
IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32
THRESHOLD = 0.5
SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCRIPT_DIR / "outputs"
DATA_DIR = SCRIPT_DIR / "tfds_data"
MODEL_PATH = SCRIPT_DIR / "models" / "malaria_mobilenetv2.keras"
LABEL_CONFIG_PATH = SCRIPT_DIR / "label_config.json"
REPORT_PATH = OUTPUT_DIR / "mobilenetv2_deep_evaluation.json"
CHART_DIR = OUTPUT_DIR / "model_evaluation_charts"


def preprocess(image, label):
    image = tf.image.resize(image, IMAGE_SIZE)
    image = tf.keras.applications.mobilenet_v2.preprocess_input(image)
    uninfected_label = tf.cast(tf.equal(label, 1), tf.float32)
    return image, uninfected_label


def save_confusion_chart(tp, tn, fp, fn):
    matrix = np.array([[tp, fn], [fp, tn]], dtype=np.int32)
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(matrix, cmap="Blues")
    ax.set_xticks([0, 1], ["Parasitized", "Uninfected"])
    ax.set_yticks([0, 1], ["Parasitized", "Uninfected"])
    ax.set_xlabel("Dự đoán")
    ax.set_ylabel("Thực tế")
    ax.set_title("Confusion Matrix — Parasitized là lớp dương tính")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(matrix[i, j]), ha="center", va="center", color="white", fontweight="bold", fontsize=14)
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    path = CHART_DIR / "confusion_matrix.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def save_roc_chart(y_parasitized, parasitized_scores):
    fpr, tpr, _ = roc_curve(y_parasitized, parasitized_scores)
    auc = roc_auc_score(y_parasitized, parasitized_scores)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot(fpr, tpr, color="#087f83", linewidth=2.5, label=f"ROC-AUC = {auc:.6f}")
    ax.plot([0, 1], [0, 1], linestyle="--", color="#94a3b8")
    ax.set(xlabel="False Positive Rate", ylabel="True Positive Rate", title="ROC Curve — Parasitized")
    ax.grid(alpha=0.25)
    ax.legend(loc="lower right")
    fig.tight_layout()
    path = CHART_DIR / "roc_curve.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path, auc


def save_pr_chart(y_parasitized, parasitized_scores):
    precision, recall, _ = precision_recall_curve(y_parasitized, parasitized_scores)
    ap = average_precision_score(y_parasitized, parasitized_scores)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot(recall, precision, color="#087f83", linewidth=2.5, label=f"Average Precision = {ap:.6f}")
    ax.set(xlabel="Recall", ylabel="Precision", title="Precision-Recall Curve — Parasitized")
    ax.grid(alpha=0.25)
    ax.legend(loc="lower left")
    fig.tight_layout()
    path = CHART_DIR / "precision_recall_curve.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path, ap


def save_metrics_chart(metrics):
    names = ["Accuracy", "Precision", "Recall", "Specificity", "F1-score", "ROC-AUC"]
    values = [metrics[name.lower().replace("f1-score", "f1").replace("roc-auc", "roc_auc")] for name in names]
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(names, values, color=["#087f83", "#3a8d91", "#5aa6a8", "#173f5f", "#4f75a7", "#102c3d"])
    ax.set_ylim(0, 1)
    ax.set_ylabel("Điểm")
    ax.set_title("Các chỉ số đánh giá mô hình trên tập test")
    ax.grid(axis="y", alpha=0.25)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()+0.015, f"{value:.4f}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    path = CHART_DIR / "metrics_comparison.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def save_training_chart(csv_path):
    if not csv_path.is_file():
        return None
    with csv_path.open("r", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    if not rows:
        return None
    epochs = [int(row["epoch"]) + 1 for row in rows]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].plot(epochs, [float(row["accuracy"] ) for row in rows], marker="o", label="Train")
    axes[0].plot(epochs, [float(row["val_accuracy"]) for row in rows], marker="o", label="Validation")
    axes[0].set_title("Accuracy theo epoch")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].legend()
    axes[0].grid(alpha=0.25)
    axes[1].plot(epochs, [float(row["loss"]) for row in rows], marker="o", label="Train")
    axes[1].plot(epochs, [float(row["val_loss"]) for row in rows], marker="o", label="Validation")
    axes[1].set_title("Loss theo epoch")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Loss")
    axes[1].legend()
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    path = CHART_DIR / "training_history.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def save_distribution_chart(dataset_report):
    counts = dataset_report["actual_counts"]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.bar(["Train", "Validation", "Test"], [counts["train"], counts["validation"], counts["test"]], color=["#102c3d", "#087f83", "#4f75a7"])
    ax.set_title("Phân bố dữ liệu Train / Validation / Test")
    ax.set_ylabel("Số ảnh")
    ax.grid(axis="y", alpha=0.25)
    for i, value in enumerate([counts["train"], counts["validation"], counts["test"]]):
        ax.text(i, value + 100, str(value), ha="center", va="bottom")
    fig.tight_layout()
    path = CHART_DIR / "dataset_distribution.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)

    dataset_report = json.loads((OUTPUT_DIR / "dataset_report.json").read_text(encoding="utf-8"))
    label_config = json.loads(LABEL_CONFIG_PATH.read_text(encoding="utf-8"))

    dataset, info = tfds.load("malaria", split="train", with_info=True, as_supervised=True, data_dir=str(DATA_DIR))
    total = info.splits["train"].num_examples
    train_count = int(total * 0.70)
    validation_count = int(total * 0.15)
    shuffled = dataset.shuffle(total, seed=SEED, reshuffle_each_iteration=False)
    test_dataset = shuffled.skip(train_count).skip(validation_count)
    test_dataset = test_dataset.map(preprocess, num_parallel_calls=tf.data.AUTOTUNE).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

    model = tf.keras.models.load_model(MODEL_PATH)
    y_true_uninfected = []
    y_score_uninfected = []
    inference_elapsed = 0.0

    for images, labels in test_dataset:
        started = time.perf_counter()
        probabilities = model.predict(images, verbose=0).reshape(-1)
        inference_elapsed += time.perf_counter() - started
        y_true_uninfected.extend(labels.numpy().tolist())
        y_score_uninfected.extend(probabilities.tolist())

    y_true = np.asarray(y_true_uninfected, dtype=np.float32)
    y_score = np.asarray(y_score_uninfected, dtype=np.float32)
    y_parasitized = 1.0 - y_true
    parasitized_score = 1.0 - y_score
    predicted_parasitized = y_score < THRESHOLD

    tp = int(np.sum((y_true == 0.0) & predicted_parasitized))
    fp = int(np.sum((y_true == 1.0) & predicted_parasitized))
    fn = int(np.sum((y_true == 0.0) & (~predicted_parasitized)))
    tn = int(np.sum((y_true == 1.0) & (~predicted_parasitized)))

    accuracy = (tp + tn) / (tp + tn + fp + fn)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    test_loss = float(np.mean(tf.keras.losses.binary_crossentropy(y_true, y_score).numpy()))
    roc_auc = float(roc_auc_score(y_parasitized, parasitized_score))

    confusion_path = save_confusion_chart(tp, tn, fp, fn)
    roc_path, roc_auc_chart = save_roc_chart(y_parasitized, parasitized_score)
    pr_path, average_precision = save_pr_chart(y_parasitized, parasitized_score)
    metric_values = {"accuracy": accuracy, "precision": precision, "recall": recall, "specificity": specificity, "f1": f1, "roc_auc": roc_auc}
    metrics_path = save_metrics_chart(metric_values)
    training_path = save_training_chart(OUTPUT_DIR / "mobilenetv2_full_training.csv")
    distribution_path = save_distribution_chart(dataset_report)

    report = {
        "evaluation_type": "deep_test_evaluation",
        "checkpoint": str(MODEL_PATH),
        "checkpoint_bytes": MODEL_PATH.stat().st_size,
        "model_updated": False,
        "training_performed": False,
        "dataset_name": "malaria",
        "dataset_split": "test",
        "test_samples": int(len(y_true)),
        "classification_threshold": THRESHOLD,
        "mapping": {"parasitized": 0, "uninfected": 1, "sigmoid_output": "Uninfected probability"},
        "accuracy": round(accuracy, 6),
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "sensitivity": round(recall, 6),
        "specificity": round(specificity, 6),
        "f1_score": round(f1, 6),
        "roc_auc": round(roc_auc, 6),
        "average_precision": round(average_precision, 6),
        "test_loss": round(test_loss, 6),
        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "confusion_matrix": {"labels": ["Parasitized", "Uninfected"], "matrix": [[tp, fn], [fp, tn]]},
        "average_inference_time_ms": round(inference_elapsed * 1000.0 / len(y_true), 6),
        "batch_inference_time_seconds": round(inference_elapsed, 6),
        "split": dataset_report,
        "label_config": str(LABEL_CONFIG_PATH),
        "chart_paths": {
            "confusion_matrix": str(confusion_path),
            "roc_curve": str(roc_path),
            "precision_recall_curve": str(pr_path),
            "metrics_comparison": str(metrics_path),
            "training_history": str(training_path) if training_path else None,
            "dataset_distribution": str(distribution_path),
        },
        "limitations": {
            "patient_level_split_verified": False,
            "reason": "TFDS malaria split does not expose patient identifiers; split is image-level randomized.",
            "clinical_validation": False,
        },
    }

    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
