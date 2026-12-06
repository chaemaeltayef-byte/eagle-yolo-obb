"""Resumable parallel downloader for the PyTorch CUDA wheels.

pip's single-connection download is slow (~1.4 MB/s) and does not resume,
so we split each wheel into chunks and fetch them in parallel. Complete
chunks are reused when the script is restarted.

Usage:  python notebooks/_download_cuda_wheels.py
"""
from __future__ import annotations

import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE = "https://download.pytorch.org/whl/cu128"
WHEELS = {
    "torch-2.11.0+cu128-cp313-cp313-win_amd64.whl": f"{BASE}/torch-2.11.0%2Bcu128-cp313-cp313-win_amd64.whl",
    "torchvision-0.26.0+cu128-cp313-cp313-win_amd64.whl": f"{BASE}/torchvision-0.26.0%2Bcu128-cp313-cp313-win_amd64.whl",
}
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "wheels"
CHUNK = 32 * 1024 * 1024
WORKERS = 4


def remote_size(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers["Content-Length"])


def fetch_chunk(url, path, start, end, expected):
    if os.path.exists(path) and os.path.getsize(path) == expected:
        return expected, "cached"
    last = None
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
            if len(data) == expected:
                tmp = path + ".part"
                with open(tmp, "wb") as f:
                    f.write(data)
                os.replace(tmp, path)
                return expected, "ok"
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"chunk {path} failed: {last}")


def download(name, url):
    total = remote_size(url)
    dest = OUT_DIR / name
    chunk_dir = OUT_DIR / (name + ".chunks")
    chunk_dir.mkdir(parents=True, exist_ok=True)

    ranges = []
    for i, start in enumerate(range(0, total, CHUNK)):
        end = min(start + CHUNK, total) - 1
        ranges.append((i, start, end, end - start + 1))
    print(f"[{name}] {total/1e9:.2f} GB, {len(ranges)} chunks", flush=True)

    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = []
        for i, start, end, expected in ranges:
            p = str(chunk_dir / f"chunk_{i:05d}")
            futs.append(ex.submit(fetch_chunk, url, p, start, end, expected))
        for fut in as_completed(futs):
            done += fut.result()[0]
            rate = done / 1e6 / max(time.time() - t0, 1e-9)
            print(f"\r[{name}] {done/1e6:7.1f}/{total/1e6:.1f} MB  {rate:5.2f} MB/s", end="", flush=True)
    print(flush=True)

    tmp = dest.with_suffix(dest.suffix + ".part")
    with open(tmp, "wb") as out:
        for i, *_ in ranges:
            with open(chunk_dir / f"chunk_{i:05d}", "rb") as f:
                while True:
                    block = f.read(16 * 1024 * 1024)
                    if not block:
                        break
                    out.write(block)
    tmp.replace(dest)
    size = dest.stat().st_size
    print(f"[{name}] wrote {size} bytes", flush=True)
    if size != total:
        sys.exit(f"[{name}] size mismatch {size} != {total}")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in WHEELS.items():
        print("URL", url, flush=True)
        download(name, url)


if __name__ == "__main__":
    main()
