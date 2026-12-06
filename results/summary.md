# EAGLE Vehicle Detection with YOLOv8-OBB

## Dataset
- 88 source images (48 train / 16 val / 24 test) from the DLR EAGLE public dataset.
- 56,862 oriented vehicle annotations (single class `vehicle`).
- Native-resolution tiles: 1024px with 128px overlap -> 2,015 tiles
  (1126 / 386 / 503).

## Model & training
- YOLOv8n-OBB, imgsz 640, batch 16, AdamW (auto LR).
- Device: NVIDIA RTX 4050 Laptop GPU (CUDA build of PyTorch).
- Trained on the full tiled set (1126 train / 386 val tiles);
  67 of 100 epochs run
  (early stopping; best epoch 47).

## Metrics (single class)
| Split | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|
| val (best epoch) | 0.279 | 0.296 | 0.199 | 0.074 |
| test | 0.356 | 0.311 | 0.263 | 0.130 |

## Artifacts
- `results/figures/`: training curves, PR/F1 curves, confusion matrices, dataset statistics.
- `results/predictions/`: predicted OBBs on dense test tiles, GT vs prediction sample.
- `runs/obb/eagle_gpu/weights/best.pt`: trained weights.

## Notes
- Vehicles are tiny (~24x12 px in ~5000 px images), so detection requires native-resolution tiling.
- Training on the RTX 4050 (CUDA) is ~10x faster than CPU and raises mAP50 from 0.161 to 0.263.
