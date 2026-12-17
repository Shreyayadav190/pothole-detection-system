# Dataset source and licence

Status: **no dataset has been downloaded and no model has been trained in this repository.**
Do these steps yourself and record the measured results in `training/runs/eval_test/metrics.json`.

## Recommended: RDD2022 (Road Damage Dataset 2022)
- Source: figshare, DOI 10.6084/m9.figshare.21431547 (search "RDD2022 CRDDC 2022 figshare").
- Content: 47,420 road images from Japan, India, Czech Republic, Norway, United States and China,
  annotated with PASCAL-VOC XML boxes. Pothole = class `D40`. Other classes (cracks) are ignored by our script.
- The India subset is the most relevant for Indian roads and is much smaller than the full download (~13 GB).
- Important: only the **train** folders carry public annotations. The official "test" folders have no labels,
  so `prepare_dataset.py` splits the labelled train data into train/val/test (70/20/10) itself.
- Licence: a secondary catalogue (Dataset Ninja) lists CC BY-SA 4.0. **Confirm the licence on the figshare page
  yourself before submitting or redistributing**, and cite the paper:
  Arya et al., "RDD2022: A multi-national image dataset for automatic Road Damage Detection",
  Geoscience Data Journal 11(4), 2024. https://doi.org/10.1002/gdj3.260

## Alternative: a pothole-only YOLO dataset
Datasets on Kaggle or Roboflow Universe that already ship YOLO `.txt` labels (class `pothole`) work with
`--source yolo`. Check each dataset's licence page; licences vary and some forbid commercial use.

## Known limitations to mention in your report
- RDD2022 images are frames from vehicle-mounted cameras. Near-identical frames are grouped by exact file
  hash and a perceptual hash so they stay in one split, but consecutive frames that look different can still
  land in different splits. Report test metrics with that caveat.
- Labels are 2D boxes: no depth, so severity from this project is a visual estimate only.
