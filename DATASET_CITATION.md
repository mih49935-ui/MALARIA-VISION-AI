# Dataset citation and provenance

## Dataset used

TensorFlow Datasets builder `malaria`, version `1.0.0` (catalog default), exposes 27,558 cell images (13,779 parasitized and 13,779 uninfected) as one `train` split. The project loader calls `tfds.load("malaria", ...)` without pinning a builder version in code, so the training-time version is not recoverable from the script alone. The current TFDS catalog identifies the source as the NLM Malaria Cell Images archive.

Official references: [TFDS malaria catalog](https://www.tensorflow.org/datasets/catalog/malaria), [NLM malaria datasheet](https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html), [NLM archive](https://data.lhncbc.nlm.nih.gov/public/Malaria/index.html). The NLM archive download terms state that content may include third-party copyrighted material and NLM does not assume responsibility for downstream reproduction or redistribution; no item-level license was found in the archive/datasheet checked. Public download availability is not a redistribution license.

## Citation

Rajaraman S, Antani SK, Poostchi M, Silamut K, Hossain MA, Maude RJ, Jaeger S, Thoma GR. "Pre-trained convolutional neural networks as feature extractors toward improved malaria parasite detection in thin blood smear images." *PeerJ*. 2018;6:e4568. [doi:10.7717/peerj.4568](https://doi.org/10.7717/peerj.4568).

The paper citation acknowledges the scientific source; it does not itself license the underlying cell-image archive. TFDS code license likewise does not license the photographs. The original project split is randomized at image level and is not verified patient-level separation.

## Rights status

- Internal academic research/defense: owner should confirm the applicable institutional and source terms; not conclusively cleared by the public download page alone.
- Releasing image files, sample grids, or derived image samples: **BLOCKED pending written rights confirmation**.
- Distributing a fine-tuned checkpoint or allowing restricted faculty inference: ask the dataset rights contact whether the intended derivative/model use and gated demonstration are permitted; no blanket permission inferred.

## Permission request route

The official NLM malaria datasheet lists Stefan Jaeger (`stefan.jaeger@nih.gov`) as project contact. This route does not establish that NLM owns or can grant all rights. NLM download terms warn about third-party content. Obtain permission from the actual rights holder if NLM cannot grant it. Do not send patient data or secrets.


## Official permission contact

The official NLM malaria datasheet lists Stefan Jaeger (`stefan.jaeger@nih.gov`) as the project contact. This is a contact route, not a determination that NLM owns every image or can grant every requested right. NLM's download terms warn about third-party material and advise users to determine applicable rights.
