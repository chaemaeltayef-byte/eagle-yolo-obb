"""Train YOLO11-OBB on the EAGLE tiled dataset.

Usage:
    python scripts/train_eagle.py --epochs 25 --imgsz 640 --batch 16 --workers 4

Defaults target the CPU-friendly stratified tile subset. Pass
--data data/yolo_tiles/eagle_obb_tiles.yaml to train on all tiles.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "yolo_tiles_sub" / "eagle_obb_tiles_sub.yaml"))
    ap.add_argument("--model", default="yolo11n-obb.pt")
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--patience", type=int, default=10)
    ap.add_argument("--name", default="eagle11_sub")
    ap.add_argument("--cache", default="ram")
    ap.add_argument("--fraction", type=float, default=1.0)
    args = ap.parse_args()

    model = YOLO(args.model)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        workers=args.workers,
        device=args.device,
        patience=args.patience,
        cache=args.cache,
        fraction=args.fraction,
        seed=0,
        project=str(ROOT / "runs" / "obb"),
        name=args.name,
        exist_ok=True,
        plots=True,
        verbose=True,
    )


if __name__ == "__main__":
    main()
