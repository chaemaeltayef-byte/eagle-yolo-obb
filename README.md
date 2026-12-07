# EAGLE Vehicle Detection with YOLO11-OBB

Oriented bounding-box (OBB) vehicle detector for the [DLR EAGLE](https://pba-freesoftware.eoc.dlr.de/EAGLE_Dataset_public.zip) aerial dataset. Vehicles are extremely small in very large images, so the pipeline uses **native-resolution tiling** and a compact **YOLO11n-OBB** model. YOLOv8n-OBB is kept as the baseline.

## Results (test split)

| Model | Split | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| YOLOv8n-OBB (baseline) | val (best epoch 47) | 0.279 | 0.296 | 0.199 | 0.074 |
| YOLOv8n-OBB (baseline) | test | 0.356 | 0.311 | 0.263 | 0.130 |
| **YOLO11n-OBB (final)** | val (best epoch 90) | 0.368 | 0.314 | 0.246 | 0.093 |
| **YOLO11n-OBB (final)** | **test** | **0.409** | **0.366** | **0.316** | **0.163** |

![Ground truth vs prediction](results/predictions/compare_sample.jpg)

## Highlights

- 88 EAGLE source images -> **2,015 tiles** (1024 px, 128 px overlap).
- **56,862** oriented vehicle annotations, single class `vehicle`.
- YOLO11n-OBB, 640 px, batch 16, AdamW, trained on an **RTX 4050** (CUDA).
- 100 / 100 epochs (best epoch 90).
- Native tiling lifts mAP50 from 0.161 (full-image baseline) to **0.316**.
- YOLO11n-OBB beats the YOLOv8n-OBB baseline (test mAP50 0.263 -> 0.316) with fewer parameters (2.7M vs 3.1M).

## Repository layout

```
.
├── notebooks/
│   ├── _inspect_zip_remote.py      # build the remote zip index (HTTP Range)
│   ├── download_eagle_subset.py    # fetch XMLs + stratified image subset
│   ├── download_eagle.py           # alternative: full 3.2 GB archive
│   ├── build_yolo_dataset.py       # XML -> YOLO-OBB (full images)
│   ├── build_yolo_tiles.py         # 1024 px tiles + labels
│   └── build_tile_subset.py        # stratified subset for CPU training
├── scripts/
│   ├── train_eagle.py              # training entry point
│   ├── resume_train.py             # resume from the last checkpoint
│   ├── make_results.py             # metrics + figures + summary
│   └── make_clear_samples.py       # high-resolution GT / pred / overlay
├── results/
│   ├── figures/                    # curves, confusion matrices, stats
│   ├── predictions/                # prediction grids and samples
│   ├── metrics.json
│   └── summary.md
├── requirements.txt
└── .gitignore
```

`data/`, `runs/`, `logs/` and `*.pt` weights are **not versioned** (several GB). Reproduce them with the commands below.

## Setup

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

REM CUDA 12.8 build for an NVIDIA GPU (optional but recommended)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
```

Tested on Windows 11 with Python 3.13, PyTorch 2.11.0+cu128 and an RTX 4050 Laptop GPU.

## Dataset pipeline

Source: **DLR EAGLE public dataset** — <https://pba-freesoftware.eoc.dlr.de/EAGLE_Dataset_public.zip>

```bat
REM 1. Index the remote zip (required by the subset downloader)
python notebooks/_inspect_zip_remote.py

REM 2. Download all XML annotations + a stratified image subset (48/16/24)
python notebooks/download_eagle_subset.py

REM 3. Convert to YOLO-OBB (full images) and 1024 px tiles
python notebooks/build_yolo_dataset.py
python notebooks/build_yolo_tiles.py

REM 4. Optional: stratified subset for CPU training
python notebooks/build_tile_subset.py
```

Outputs:
- `data/yolo_tiles/eagle_obb_tiles.yaml` — full tiled dataset
- `data/yolo_tiles_sub/eagle_obb_tiles_sub.yaml` — CPU subset

## Training

CPU-friendly subset:

```bat
python scripts/train_eagle.py --device cpu --epochs 25
```

Full GPU run (configuration used for the reported YOLO11 results):

```bat
python scripts/train_eagle.py --data data/yolo_tiles/eagle_obb_tiles.yaml --device 0 --epochs 100 --batch 16 --name eagle11_gpu
```

Reproduce the YOLOv8 baseline (legacy comparison):

```bat
python scripts/train_eagle.py --model yolov8n-obb.pt --data data/yolo_tiles/eagle_obb_tiles.yaml --device 0 --epochs 100 --batch 16 --patience 20 --name eagle_gpu
```

Resume an interrupted run:

```bat
python scripts/resume_train.py
```

## Evaluation and artifacts

Evaluate the best checkpoint on the test split:

```bat
python -c "from ultralytics import YOLO; YOLO('runs/obb/eagle11_gpu/weights/best.pt').val(data='data/yolo_tiles/eagle_obb_tiles.yaml', split='test', imgsz=640, device=0, project='runs/obb', name='test_eval11_gpu')"
python scripts/make_results.py
python scripts/make_clear_samples.py
```

`make_results.py` writes `results/metrics.json`, `results/summary.md` and copies curves into `results/figures/`.

## Training curves

![Training curves](results/figures/training_curves.png)
![Test precision-recall](results/figures/test_box_pr_curve.png)

## Notes and limitations

- EAGLE vehicles are tiny (~24x12 px in ~5000 px images); detection at 640 px on full images loses them, hence native-resolution tiling.
- Only 88 of the 318 EAGLE images are used (stratified subset) and the model is a compact YOLO11n-OBB, so metrics are deliberately modest.
- Single class (`vehicle`); no tracking, ROS integration or deployment code.
- Dataset and trained weights are not committed; run the pipeline above or fetch the EAGLE archive.

## Data

EAGLE dataset: DLR Institute of Optical Sensor Systems. Please cite the original EAGLE publication when using the data.
