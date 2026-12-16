# Model card - MALARIA VISION AI MobileNetV2

## Identity

- Architecture: TensorFlow/Keras MobileNetV2 backbone (`include_top=False`, input 224x224x3), frozen pretrained base with project classification head; code is in `ai_training/train_mobilenetv2.py`.
- Initialization: `tf.keras.applications.MobileNetV2(weights="imagenet")`. The training script does not record the download URL, framework build, cache provenance, or weight checksum at training time. The local cache filename `mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5` and current installed Keras loader are consistent with `https://storage.googleapis.com/tensorflow/keras-applications/mobilenet_v2/mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5`; this is a high-confidence reconstruction, not proof of the historical network transaction. The cached file was observed at 9,406,464 bytes, SHA-256 `f8aff69536bd77a692c594f559c798c19bf7f3f36668fc9fa00b21c6aab4797c`.
- The exact redistribution terms for that H5 weights file were not found in the official loader/API. Keras source code Apache-2.0 does not establish a license for the binary weights. ImageNet terms describe dataset access but do not expressly settle redistribution of this exact Keras artifact. **Pretrained-weight rights: BLOCKED pending maintainer/rights-holder clarification.**
- Runtime checkpoint referenced by `backend/ai_inference.py`: `ai_training/models/malaria_mobilenetv2.keras`; observed size 9,642,060 bytes; SHA-256 `550c19053a39fdd0a3dbc19e2fd75bf69bf371400c7fb594efa7dee67402afff`.
- Separate training trial artifact: `ai_training/outputs/mobilenetv2_trial_best.keras`; observed size 9,642,038 bytes; SHA-256 `3c65a79d767a9bc35915250fab41a7c6bbabf9d60fd170683fb0b47e097f1406`.

These hashes identify local bytes only and do not establish permission. **Checkpoint distribution / hosted inference: BLOCKED pending upstream-weight and dataset rights confirmation.**

## Intended use and limits

Academic learning, non-commercial research, and university project demonstration are the stated intended purpose. This model is an image classifier for microscopy cell crops, not a clinical diagnostic device or patient-level malaria diagnosis. It must not be used for care decisions. The training and evaluation split is image-level randomized; patient-level separation was not verified. External clinical validation, calibration by population/device, and prospective testing have not been established.

## Data and training provenance

The code loads TFDS `malaria` and requests ImageNet MobileNetV2 weights; dataset version was not pinned in the loader. See `DATASET_CITATION.md` for the 1.0.0 catalog source, article citation, limitations, and rights status. Training is documented in existing training logs. No retraining was performed for this release-rights review.

## Performance and evaluation outputs

The project evaluation scripts generate `confusion_matrix.png`, `roc_curve.png`, `precision_recall_curve.png`, `metrics_comparison.png`, `training_history.png`, and `dataset_distribution.png`; the training script also generates `mobilenetv2_full_learning_curves.png`, and the trial run generates `mobilenetv2_trial_learning_curves.png`. These are project-generated statistical graphics from model outputs, training CSV, and dataset metadata; reviewed code identifies no external chart image and these plots do not embed source cell photographs. `ai_training/outputs/malaria_sample_grid.png` is separate and contains eight actual dataset images, so it is treated as image content subject to the dataset rights gate. Metrics and charts still require authorship/data provenance review, but are not automatically equivalent to redistributing source photographs.

## Distribution status

Source code can be reviewed as a separate package after owner review and dependency notices. Keep checkpoint, pretrained cache, dataset archive/cache, sample grid, and evaluation artifacts out of public package/container until their separate rights are documented. Gated faculty access is still external inference/communication; access controls do not by themselves grant copyright permission. Preserve analysis and Grad-CAM functionality in the application; availability of a deployable licensed model remains a release gate, not a recommendation to remove features.


## Source-only handover status

The approved-for-review Private source package contains the architecture and inference/Grad-CAM code but no dataset, ImageNet weights, fine-tuned/trial checkpoint, source images, or evaluation chart images. Analysis and Grad-CAM are therefore not runnable from this package alone. Do not add a checkpoint or enable hosted inference until written rights cover the source dataset, upstream weights, derived checkpoint, and intended restricted demonstration. No model was retrained or replaced for release preparation.
