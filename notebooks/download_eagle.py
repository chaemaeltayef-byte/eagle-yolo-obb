"""Resumable parallel downloader for the public DLR EAGLE dataset archive.

The DLR server is slow per connection (~0.2 MB/s) but supports HTTP range
requests, so we split the archive into 32 MB chunks and fetch several in
parallel. Existing, complete chunks are reused when the script is restarted.

Usage:  python notebooks/download_eagle.py
"""
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "https://pba-freesoftware.eoc.dlr.de/EAGLE_Dataset_public.zip"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "raw")
CHUNK_DIR = os.path.join(OUT_DIR, "chunks")
ZIP_PATH = os.path.join(OUT_DIR, "EAGLE_Dataset_public.zip")
TOTAL_SIZE = 3_227_174_171
CHUNK = 32 * 1024 * 1024
WORKERS = 12


def remote_size():
    req = urllib.request.Request(URL, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers["Content-Length"])


def fetch_chunk(idx, start, end, expected):
    path = os.path.join(CHUNK_DIR, f"chunk_{idx:05d}")
    if os.path.exists(path) and os.path.getsize(path) == expected:
        return idx, expected, "cached"
    for attempt in range(6):
        try:
            req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if len(data) == expected:
                with open(path, "wb") as f:
                    f.write(data)
                return idx, expected, "ok"
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"chunk {idx} failed: {last}")


def main():
    os.makedirs(CHUNK_DIR, exist_ok=True)
    total = remote_size()
    print(f"remote size: {total} bytes", flush=True)
    ranges = []
    for i, start in enumerate(range(0, total, CHUNK)):
        end = min(start + CHUNK, total) - 1
        ranges.append((i, start, end, end - start + 1))
    print(f"{len(ranges)} chunks of {CHUNK} bytes, {WORKERS} workers", flush=True)

    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = [ex.submit(fetch_chunk, *r) for r in ranges]
        for fut in as_completed(futures):
            idx, size, _ = fut.result()
            done += size
            rate = done / 1e6 / max(time.time() - t0, 1e-9)
            print(f"[{idx:4d}] {done/1e6:7.1f}/{total/1e6:.1f} MB  {rate:5.2f} MB/s", flush=True)

    print("combining chunks...", flush=True)
    with open(ZIP_PATH, "wb") as out:
        for idx in range(len(ranges)):
            with open(os.path.join(CHUNK_DIR, f"chunk_{idx:05d}"), "rb") as f:
                while True:
                    block = f.read(16 * 1024 * 1024)
                    if not block:
                        break
                    out.write(block)
    size = os.path.getsize(ZIP_PATH)
    print(f"wrote {ZIP_PATH} ({size} bytes)", flush=True)
    if size != total:
        print("WARNING: size mismatch", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
