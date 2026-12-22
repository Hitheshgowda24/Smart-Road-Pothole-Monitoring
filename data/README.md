# Data directory

Runtime databases, downloaded RDD2022 data, generated synthetic demonstration CSV files, and evaluation outputs belong here and are ignored by Git. Do not commit restricted datasets, credentials, uploaded road images, or generated model weights.

RDD2022 conversion expects a source directory supplied explicitly to `python -m ai_service.training.convert_rdd`. Generated YOLO data should be placed under `data/rdd-yolo/`.
