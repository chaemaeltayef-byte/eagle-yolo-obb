# AGENTS.md

YOLO11n-OBB detector for tiny vehicles in DLR EAGLE aerial imagery (the `eagle_gpu` run is a YOLOv8n baseline). Plain Python scripts (no package, no tests, no CI); the scripts are the interface.

## Environment
- Windows + PowerShell. Use `.venv\Scripts\python.exe ...`; run every command from the repo root.
- Current env: Python 3.13, ultralytics 8.4.x, torch 2.11.0+cu128. `scripts/install_env.bat` is the setup entrypoint.
- `requirements.txt` is unpinned, so re-installing it can replace the CUDA torch wheel with a CPU build. After any install, re-check: `.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"`.
- Slow/resumable CUDA wheels: `notebooks/_download_cuda_wheels.py` writes to `data/wheels/`.
- No pytest/ruff/CI. Verify with a short train and/or Ultralytics `val` (see README evaluation command).

## Data pipeline (order matters)
1. `notebooks/_inspect_zip_remote.py` — builds `data/raw/zip_index.json` via HTTP range. It uses a **CWD-relative** output path and a hardcoded archive size, so run it from the repo root.
2. `notebooks/download_eagle_subset.py` — all XMLs + stratified images (default 48/16/24) -> `data/raw/EAGLE_Dataset_public/` + `subset_manifest.csv`.
3. `notebooks/build_yolo_dataset.py` — full-image YOLO-OBB -> `data/yolo/`.
4. `notebooks/build_yolo_tiles.py` — 1024 px tiles, stride 896 (128 px overlap); keeps only polygons fully inside a tile and drops empty tiles -> `data/yolo_tiles/`.
5. `notebooks/build_tile_subset.py` — optional per-image subset for CPU training -> `data/yolo_tiles_sub/`.

`notebooks/` holds plain `.py` scripts, not `.ipynb`. Generated dataset YAMLs embed an absolute `path:`, so regenerate them after moving or copying the repo. `data/`, `runs/`, `logs/`, and `*.pt` are gitignored; `results/` is tracked on purpose.

## Training / evaluation
- `scripts/train_eagle.py` defaults to CPU, 25 epochs, the CPU subset (`data/yolo_tiles_sub/...`), `cache=ram`, and output `runs/obb/<name>`. Full GPU run: add `--data data/yolo_tiles/eagle_obb_tiles.yaml --device 0`.
- `scripts/resume_train.py` hardcodes `runs/obb/eagle11_gpu/weights/last.pt`; it only resumes that run.
- `scripts/make_results.py` hardcodes `runs/obb/eagle11_gpu` and `runs/obb/test_eval11_gpu`, and needs `data/raw/subset_manifest.csv` plus the raw XMLs. Most values in `results/metrics.json` are hardcoded in the `METRICS` dict (including the YOLOv8 baseline): the script copies figures and regenerates `results/summary.md`, it does **not** recompute val/test metrics. Run validation first, then update `METRICS` if numbers change.
- `scripts/make_clear_samples.py` hardcodes `device=0` and `runs/obb/eagle11_gpu/weights/best.pt`; it fails on CPU-only setups.
- Save test-split `val` output under `runs/obb/test_eval11_gpu` so `make_results.py` picks it up.

## Conventions
- Single class `vehicle`; OBB labels are 9 tokens per line (`class x1 y1 ... x4 y4`, normalized).
- All scripts resolve paths from `Path(__file__).parent.parent` except the `--model` default (`yolo11n-obb.pt`, CWD-relative) and `_inspect_zip_remote.py`; keep CWD at the repo root.
- Keep `results/` (figures, predictions, metrics, summary) intact — it is the committed deliverable.
