"""Collect training artifacts, predictions and a metrics summary.

Run after training/evaluation:
    python scripts/make_results.py
"""
from __future__ import annotations

import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "results" / "figures"
PRED = ROOT / "results" / "predictions"
FIG.mkdir(parents=True, exist_ok=True)
PRED.mkdir(parents=True, exist_ok=True)

RUN = ROOT / "runs" / "obb" / "eagle11_gpu"
TEST = ROOT / "runs" / "obb" / "test_eval11_gpu"

METRICS = {
    "dataset": {
        "source_images": {"train": 48, "val": 16, "test": 24, "total": 88},
        "vehicle_objects": 56862,
        "tiles": {"train": 1126, "val": 386, "test": 503, "total": 2015},
        "tile_objects": {"train": 47241, "val": 17889, "test": 21566},
        "tile_size": 1024,
        "tile_overlap": 128,
        "classes": ["vehicle"],
    },
    "training": {"train": 1126, "val": 386, "imgsz": 640, "epochs_planned": 100,
                 "epochs_done": 100, "best_epoch": 90, "device": "NVIDIA RTX 4050 Laptop GPU",
                 "model": "YOLO11n-OBB"},
    "val_best": {"precision": 0.36756, "recall": 0.31414, "mAP50": 0.24563, "mAP50_95": 0.09346},
    "test": {"images": 503, "instances": 21405, "precision": 0.40865, "recall": 0.36572,
             "mAP50": 0.31607, "mAP50_95": 0.16263},
    "baseline_yolov8n": {
        "best_epoch": 47,
        "val_best": {"precision": 0.27893, "recall": 0.29633, "mAP50": 0.19854, "mAP50_95": 0.07376},
        "test": {"precision": 0.35558, "recall": 0.31063, "mAP50": 0.26320, "mAP50_95": 0.13025},
    },
}


def copy_figures() -> None:
    for src, dst in [
        (RUN / "results.png", FIG / "training_curves.png"),
        (RUN / "confusion_matrix.png", FIG / "confusion_matrix.png"),
        (RUN / "BoxPR_curve.png", FIG / "box_pr_curve.png"),
        (RUN / "BoxF1_curve.png", FIG / "box_f1_curve.png"),
        (TEST / "BoxPR_curve.png", FIG / "test_box_pr_curve.png"),
        (TEST / "confusion_matrix.png", FIG / "test_confusion_matrix.png"),
    ]:
        if src.exists():
            shutil.copy2(src, dst)


def dataset_stats() -> None:
    raw = ROOT / "data" / "raw" / "EAGLE_Dataset_public"
    manifest = ROOT / "data" / "raw" / "subset_manifest.csv"
    import csv
    rows = list(csv.DictReader(open(manifest, encoding="utf-8")))
    per_img, widths, heights = [], [], []
    for r in rows:
        rt = ET.parse(raw / r["split"] / "label_xmls" / f"{r['image_id']}.xml").getroot()
        n = 0
        for o in rt.findall("object"):
            if (o.findtext("type") or "").strip().lower() != "vehicle":
                continue
            if (o.findtext("deleted") or "0").strip() == "1":
                continue
            bb = o.find("bndbox")
            if bb is None:
                continue
            try:
                widths.append(float(bb.findtext("w")))
                heights.append(float(bb.findtext("h")))
            except (TypeError, ValueError):
                continue
            n += 1
        per_img.append(n)

    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    ax[0].hist(per_img, bins=30, color="#2b7bba")
    ax[0].set_title("Vehicles per source image")
    ax[0].set_xlabel("objects"); ax[0].set_ylabel("images")
    ax[1].hist(widths, bins=60, range=(0, 150), color="#e07b39")
    ax[1].set_title("Vehicle width (px)")
    ax[1].set_xlabel("pixels")
    ax[2].hist(heights, bins=60, range=(0, 100), color="#4c9f70")
    ax[2].set_title("Vehicle height (px)")
    ax[2].set_xlabel("pixels")
    fig.tight_layout()
    fig.savefig(FIG / "dataset_stats.png", dpi=130)
    plt.close(fig)


def predictions() -> None:
    best = RUN / "weights" / "best.pt"
    if not best.exists():
        print("no best.pt, skipping predictions")
        return
    model = YOLO(str(best))

    test_imgs = list((ROOT / "data" / "yolo_tiles" / "images" / "test").glob("*.jpg"))
    dense = sorted(test_imgs, key=lambda p: len((ROOT / "data" / "yolo_tiles" / "labels" / "test" / (p.stem + ".txt")).read_text().splitlines()) if (ROOT / "data" / "yolo_tiles" / "labels" / "test" / (p.stem + ".txt")).exists() else 0, reverse=True)[:6]

    results = model.predict(source=[str(p) for p in dense], imgsz=640, conf=0.25, verbose=False)
    tiles = []
    for r in results:
        im = r.plot(line_width=1, font_size=6)
        im = cv2.resize(im, (512, 512))
        cv2.putText(im, f"{Path(r.path).stem}  n={len(r.obb)}", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        cv2.putText(im, f"{Path(r.path).stem}  n={len(r.obb)}", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        tiles.append(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    if tiles:
        grid = np.vstack([np.hstack(tiles[i:i+3]) for i in range(0, len(tiles), 3)])
        Image.fromarray(grid).save(PRED / "predictions_grid.jpg", quality=90)

    # clear GT / prediction / overlay samples come from scripts/make_clear_samples.py


def main() -> None:
    copy_figures()
    dataset_stats()
    predictions()
    (ROOT / "results" / "metrics.json").write_text(json.dumps(METRICS, indent=2), encoding="utf-8")

    d = METRICS["dataset"]
    t = METRICS["test"]
    v = METRICS["val_best"]
    b = METRICS["baseline_yolov8n"]
    bv, bt = b["val_best"], b["test"]
    tr = METRICS["training"]
    summary = f"""# EAGLE Vehicle Detection with YOLO11-OBB

## Dataset
- {d['source_images']['total']} source images ({d['source_images']['train']} train / {d['source_images']['val']} val / {d['source_images']['test']} test) from the DLR EAGLE public dataset.
- {d['vehicle_objects']:,} oriented vehicle annotations (single class `vehicle`).
- Native-resolution tiles: {d['tile_size']}px with {d['tile_overlap']}px overlap -> {d['tiles']['total']:,} tiles
  ({d['tiles']['train']} / {d['tiles']['val']} / {d['tiles']['test']}).

## Model & training
- {tr['model']}, imgsz {tr['imgsz']}, batch 16, AdamW (auto LR).
- Device: {tr['device']} (CUDA build of PyTorch).
- Trained on the full tiled set ({tr['train']} train / {tr['val']} val tiles);
  {tr['epochs_done']} of {tr['epochs_planned']} epochs run (best epoch {tr['best_epoch']}).

## Metrics (single class)
| Model | Split | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| YOLOv8n-OBB (baseline) | val (best epoch {b['best_epoch']}) | {bv['precision']:.3f} | {bv['recall']:.3f} | {bv['mAP50']:.3f} | {bv['mAP50_95']:.3f} |
| YOLOv8n-OBB (baseline) | test | {bt['precision']:.3f} | {bt['recall']:.3f} | {bt['mAP50']:.3f} | {bt['mAP50_95']:.3f} |
| **YOLO11n-OBB (final)** | val (best epoch {tr['best_epoch']}) | {v['precision']:.3f} | {v['recall']:.3f} | {v['mAP50']:.3f} | {v['mAP50_95']:.3f} |
| **YOLO11n-OBB (final)** | test | {t['precision']:.3f} | {t['recall']:.3f} | {t['mAP50']:.3f} | {t['mAP50_95']:.3f} |

## Artifacts
- `results/figures/`: training curves, PR/F1 curves, confusion matrices, dataset statistics.
- `results/predictions/`: predicted OBBs on dense test tiles, GT vs prediction sample.
- `runs/obb/eagle11_gpu/weights/best.pt`: trained weights.

## Notes
- Vehicles are tiny (~24x12 px in ~5000 px images), so detection requires native-resolution tiling.
- YOLO11n-OBB uses fewer parameters than YOLOv8n-OBB (2.7M vs 3.1M) and improves test mAP50 from {bt['mAP50']:.3f} to {t['mAP50']:.3f}.
- Training on the RTX 4050 (CUDA) is ~10x faster than CPU and raises mAP50 from 0.161 to {t['mAP50']:.3f}.
"""
    (ROOT / "results" / "summary.md").write_text(summary, encoding="utf-8")
    print("wrote results/summary.md and artifacts")


if __name__ == "__main__":
    main()
