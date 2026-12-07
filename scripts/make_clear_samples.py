"""Create clear, high-resolution GT / prediction / overlay sample images.

The default Ultralytics validation plots pack 16 tiles into one small image,
so the OBBs are unreadable.  This script picks a moderately dense test tile,
zooms into a 512x512 region, and renders crisp side-by-side panels:

    results/predictions/gt_sample.jpg
    results/predictions/pred_sample.jpg
    results/predictions/compare_sample.jpg

Usage:  python scripts/make_clear_samples.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
TILES = ROOT / "data" / "yolo_tiles"
PRED = ROOT / "results" / "predictions"
PRED.mkdir(parents=True, exist_ok=True)
WIN = 512
CONF = 0.25


def read_gt(tile_stem: str, w: int, h: int) -> np.ndarray:
    label = TILES / "labels" / "test" / f"{tile_stem}.txt"
    boxes = []
    for line in label.read_text().splitlines():
        p = line.split()
        if len(p) != 9:
            continue
        pts = np.array([float(v) for v in p[1:]]).reshape(4, 2)
        pts[:, 0] *= w
        pts[:, 1] *= h
        boxes.append(pts)
    return np.array(boxes) if boxes else np.zeros((0, 4, 2))


def pick_window(boxes: np.ndarray, w: int, h: int) -> tuple[int, int]:
    centres = boxes.mean(axis=1) if len(boxes) else np.zeros((0, 2))
    best = (0, 0, -1)
    for y0 in range(0, max(h - WIN, 0) + 1, 32):
        for x0 in range(0, max(w - WIN, 0) + 1, 32):
            c = int(((centres[:, 0] >= x0) & (centres[:, 0] < x0 + WIN) &
                     (centres[:, 1] >= y0) & (centres[:, 1] < y0 + WIN)).sum())
            if c > best[2]:
                best = (x0, y0, c)
    return best[0], best[1]


def draw(ax, img, boxes, color, title, conf=None):
    ax.imshow(img)
    for i, pts in enumerate(boxes):
        ax.add_patch(Polygon(pts, closed=True, fill=False, edgecolor="black", linewidth=3.0, alpha=0.55))
        ax.add_patch(Polygon(pts, closed=True, fill=False, edgecolor=color, linewidth=1.6))
        if conf is not None:
            c = pts.mean(axis=0)
            ax.text(c[0], c[1], f"{conf[i]:.2f}", color="white", fontsize=6,
                    ha="center", va="center",
                    bbox=dict(boxstyle="square,pad=0.1", fc=color, ec="none", alpha=0.75))
    ax.set_title(title, fontsize=15, fontweight="bold")
    ax.set_xlim(0, img.shape[1]); ax.set_ylim(img.shape[0], 0)
    ax.set_xticks([]); ax.set_yticks([])


def main() -> None:
    model = YOLO(str(ROOT / "runs" / "obb" / "eagle11_gpu" / "weights" / "best.pt"))
    test_dir = TILES / "images" / "test"
    cands = []
    for p in test_dir.glob("*.jpg"):
        lp = TILES / "labels" / "test" / f"{p.stem}.txt"
        n = len(lp.read_text().splitlines()) if lp.exists() else 0
        if 40 <= n <= 220:
            cands.append((abs(n - 90), p))
    cands.sort()
    if not cands:
        raise SystemExit("no suitable test tile found")

    # try a few candidates and keep the one whose zoom window looks busiest
    best = None
    for _, tile in cands[:6]:
        res = model.predict(source=str(tile), imgsz=640, conf=CONF, device=0, verbose=False)[0]
        img = res.orig_img[:, :, ::-1].copy()
        h, w = img.shape[:2]
        gt = read_gt(tile.stem, w, h)
        x0, y0 = pick_window(gt, w, h)
        inwin = lambda b: ((b[:, 0] >= x0) & (b[:, 0] < x0 + WIN) &
                           (b[:, 1] >= y0) & (b[:, 1] < y0 + WIN))
        n_gt = int(inwin(gt.mean(axis=1)).sum()) if len(gt) else 0
        if best is None or n_gt > best["n_gt"]:
            pred_pts = res.obb.xyxyxyxy.cpu().numpy() if res.obb is not None and len(res.obb) else np.zeros((0, 4, 2))
            pred_conf = res.obb.conf.cpu().numpy() if res.obb is not None and len(res.obb) else np.zeros(0)
            best = dict(tile=tile, img=img, gt=gt, pred=pred_pts, conf=pred_conf,
                        x0=x0, y0=y0, n_gt=n_gt)

    img, gt, pred = best["img"], best["gt"], best["pred"]
    x0, y0 = best["x0"], best["y0"]
    x1, y1 = x0 + WIN, y0 + WIN
    crop = img[y0:y1, x0:x1]

    def inwin(b):
        return ((b[:, 0] >= x0) & (b[:, 0] < x1) & (b[:, 1] >= y0) & (b[:, 1] < y1))

    g = gt[inwin(gt.mean(axis=1))] if len(gt) else gt
    if len(pred):
        mask = inwin(pred.mean(axis=1))
        pr, pc = pred[mask], best["conf"][mask]
    else:
        pr, pc = pred, np.zeros(0)
    g = g - np.array([x0, y0])
    pr = pr - np.array([x0, y0])

    print(f"tile {best['tile'].stem}: {len(g)} GT / {len(pr)} predicted in window")

    for boxes, color, name, title, conf in [
        (g, "#00e676", "gt_sample.jpg", "Ground truth (vehicles)", None),
        (pr, "#ff3b30", "pred_sample.jpg", f"Predictions (conf >= {CONF})", pc),
        (None, None, None, None, None),
    ]:
        if name is None:
            continue
        fig, ax = plt.subplots(figsize=(7, 7), dpi=200)
        draw(ax, crop, boxes, color, title, conf)
        fig.tight_layout(pad=0.3)
        fig.savefig(PRED / name)
        plt.close(fig)

    # side-by-side comparison
    fig, axes = plt.subplots(1, 3, figsize=(21, 7), dpi=170)
    draw(axes[0], crop, g, "#00e676", f"Ground truth ({len(g)})", None)
    draw(axes[1], crop, pr, "#ff3b30", f"Prediction ({len(pr)})", pc)
    draw(axes[2], crop, np.vstack([g, pr]) if len(g) and len(pr) else (g if len(g) else pr),
         "#00e676", f"Overlay  GT={len(g)}  Pred={len(pr)}", None)
    if len(pr):
        for pts in pr:
            axes[2].add_patch(Polygon(pts, closed=True, fill=False, edgecolor="black", linewidth=3.0, alpha=0.55))
            axes[2].add_patch(Polygon(pts, closed=True, fill=False, edgecolor="#ff3b30", linewidth=1.6))
    fig.tight_layout(pad=0.4)
    fig.savefig(PRED / "compare_sample.jpg", bbox_inches="tight")
    plt.close(fig)
    print("wrote", PRED / "compare_sample.jpg")


if __name__ == "__main__":
    main()
