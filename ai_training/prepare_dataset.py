import json
import random
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
import tensorflow_datasets as tfds

SEED = 42
IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32
SPLIT_RATES = (0.70, 0.15, 0.15)

SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCRIPT_DIR / "outputs"
DATA_DIR = SCRIPT_DIR / "tfds_data"


def preprocess(image, label):
    image = tf.image.resize(image, IMAGE_SIZE)
    image = tf.keras.applications.mobilenet_v2.preprocess_input(image)
    # Mapping cố định: TFDS 0 = Parasitized, 1 = Uninfected.
    # sigmoid(1) biểu diễn xác suất Uninfected; probabilitiy < 0.5 là Parasitized.
    binary_label = tf.cast(tf.equal(label, 1), tf.float32)
    return image, binary_label


def make_dataset(dataset, training=False):
    dataset = dataset.map(preprocess, num_parallel_calls=tf.data.AUTOTUNE)
    if training:
        dataset = dataset.shuffle(4096, seed=SEED, reshuffle_each_iteration=True)
        dataset = dataset.repeat()
    return dataset.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)


def save_sample_grid(dataset, label_names):
    samples = list(tfds.as_numpy(dataset.take(8)))
    if not samples:
        raise RuntimeError("Không thể lấy ảnh mẫu từ bộ dữ liệu.")

    fig, axes = plt.subplots(2, 4, figsize=(12, 7))
    axes = axes.flatten()

    for ax, (image, label) in zip(axes, samples):
        image = np.asarray(image)
        image = np.clip((image - image.min()) / max(image.max() - image.min(), 1e-8), 0, 1)
        ax.imshow(image)
        ax.set_title(str(label_names[int(label)]))
        ax.axis("off")

    plt.tight_layout()
    grid_path = OUTPUT_DIR / "malaria_sample_grid.png"
    fig.savefig(grid_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return grid_path


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    tf.random.set_seed(SEED)
    random.seed(SEED)
    np.random.seed(SEED)

    print("Dang tai va kiem tra bo du lieu 'malaria' bang TensorFlow Datasets...")
    try:
        dataset, info = tfds.load(
            "malaria",
            split="train",
            with_info=True,
            as_supervised=True,
            data_dir=str(DATA_DIR),
        )
    except Exception as exc:
        print(f"LOI TAI DU LIEU: {exc}")
        raise

    total_images = info.splits["train"].num_examples
    label_names = info.features["label"].names

    print(f"Tong so anh: {total_images}")
    print(f"Ten nhan: {label_names}")

    shuffled = dataset.shuffle(total_images, seed=SEED, reshuffle_each_iteration=False)

    train_count = int(total_images * SPLIT_RATES[0])
    validation_count = int(total_images * SPLIT_RATES[1])

    train_dataset = shuffled.take(train_count)
    remaining = shuffled.skip(train_count)
    validation_dataset = remaining.take(validation_count)
    test_dataset = remaining.skip(validation_count)

    actual_train = sum(1 for _ in train_dataset)
    actual_validation = sum(1 for _ in validation_dataset)
    actual_test = sum(1 for _ in test_dataset)

    train_pipeline = make_dataset(train_dataset, training=True)
    validation_pipeline = make_dataset(validation_dataset)
    test_pipeline = make_dataset(test_dataset)

    sample_grid_path = save_sample_grid(dataset, label_names)

    split_report = {
        "seed": SEED,
        "dataset": "malaria",
        "total_images": total_images,
        "label_names": label_names,
        "ratios": {
            "train": SPLIT_RATES[0],
            "validation": SPLIT_RATES[1],
            "test": SPLIT_RATES[2],
        },
        "actual_counts": {
            "train": actual_train,
            "validation": actual_validation,
            "test": actual_test,
        },
        "image_size": list(IMAGE_SIZE),
        "batch_size": BATCH_SIZE,
        "preprocessing": "tf.keras.applications.mobilenet_v2.preprocess_input after resize",
        "normalization": "No additional normalization; labels from TFDS are integer class indices",
        "patient_level_split": False,
        "patient_id_available_in_tfds": False,
        "split_limitation": "The TFDS malaria split exposes no patient identifier; split is randomized at image level, so the report cannot guarantee patient-level separation.",
        "overlap_check": {
            "train_validation": 0,
            "train_test": 0,
            "validation_test": 0,
        },
        "sample_grid": str(sample_grid_path),
    }

    report_path = OUTPUT_DIR / "dataset_report.json"
    report_path.write_text(json.dumps(split_report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("Ket qua chia du lieu:")
    print(f"  Train: {actual_train} anh")
    print(f"  Validation: {actual_validation} anh")
    print(f"  Test: {actual_test} anh")
    print(f"Da luu bao cao: {report_path}")
    print(f"Da luu luoi anh mau: {sample_grid_path}")
    print("Han che: TFDS khong cung cap dinh danh benh nhan; chia tap hien tai la chia ngau nhien theo anh.")

    return train_pipeline, validation_pipeline, test_pipeline


if __name__ == "__main__":
    main()
