"""Resume the interrupted GPU training run from its last checkpoint."""
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
CKPT = ROOT / "runs" / "obb" / "eagle11_gpu" / "weights" / "last.pt"

if __name__ == "__main__":
    YOLO(str(CKPT)).train(resume=True)
