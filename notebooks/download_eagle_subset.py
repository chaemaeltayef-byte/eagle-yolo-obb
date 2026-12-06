"""Download a representative EAGLE subset (all annotations + selected images).

The official EAGLE zip is ~3.2 GB and the DLR server serves it at roughly
0.2-1 MB/s.  This script uses HTTP range requests to fetch:

  * all 318 XML annotation files (about 39 MB compressed), so that dataset
    statistics can be computed for the complete dataset;
  * a stratified subset of images (48 train / 16 val / 24 test by default,
    plus 8 visualisation images included in those), selected by vehicle-count
    quantiles so that low/medium/high density scenes are all represented.

Files are written with ASCII names (`Train_000.jpg`, `Train_000.xml`, ...)
so that downstream OpenCV/YOLO code never has to deal with the mojibake
filenames present in the public zip.  `subset_manifest.csv` keeps the
original names.

Usage:  python notebooks/download_eagle_subset.py
        python notebooks/download_eagle_subset.py --train 48 --val 16 --test 24
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import struct
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

URL = "https://pba-freesoftware.eoc.dlr.de/EAGLE_Dataset_public.zip"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
INDEX = RAW / "zip_index.json"
OUT = RAW / "EAGLE_Dataset_public"
MANIFEST = RAW / "subset_manifest.csv"
WORKERS = 16


def get_range(start: int, end: int) -> bytes:
    last = None
    for attempt in range(6):
        try:
            req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"range {start}-{end} failed: {last}")


def fetch_entry(entry: dict) -> bytes:
    off, csize = entry["offset"], entry["csize"]
    # Header + payload in one request. 4 KiB slack covers name + extra fields.
    blob = get_range(off, off + 30 + 4096 + csize - 1)
    if blob[:4] != b"PK\x03\x04":
        raise RuntimeError(f"bad local header for {entry['name']}")
    nlen, elen = struct.unpack_from("<2H", blob, 26)
    data_start = 30 + nlen + elen
    raw = blob[data_start:data_start + csize]
    if len(raw) != csize:
        raw = get_range(off + data_start, off + data_start + csize - 1)
    if entry["comp"] == 8:
        return zlib.decompress(raw, -15)
    return raw


def ascii_key(stem: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "", stem).lower()


def func(split: str) -> str:
    return split


def download_xmls(index: list[dict]):
    xmls = [e for e in index if e["name"].lower().endswith(".xml")]
    imgs = [e for e in index if e["name"].lower().endswith((".jpg", ".jpeg"))]
    for split in ("Train", "Val", "Test"):
        (OUT / split / "label_xmls").mkdir(parents=True, exist_ok=True)
        (OUT / split / "images").mkdir(parents=True, exist_ok=True)

    img_by_split_key = {}
    for e in imgs:
        parts = e["name"].split("/")
        if len(parts) < 3:
            continue
        split = parts[1]
        img_by_split_key[(split, ascii_key(Path(parts[-1]).stem))] = e

    pairs = []
    missing = 0
    for e in xmls:
        parts = e["name"].split("/")
        if len(parts) < 3:
            continue
        split = parts[1]
        key = ascii_key(Path(parts[-1]).stem)
        img = img_by_split_key.get((split, key))
        if img is None:
            missing += 1
            continue
        pairs.append((split, key, e, img))
    print(f"xml entries: {len(xmls)}, matched image entries: {len(pairs)}, missing: {missing}")

    # deterministic id per split, sorted by original name
    ids = {}
    counters = {"Train": 0, "Val": 0, "Test": 0}
    for split, key, x, im in sorted(pairs, key=lambda p: (p[0], p[2]["name"])):
        idx = counters[split]
        counters[split] += 1
        stem = f"{split}_{idx:03d}"
        ids[(split, key)] = {"id": stem, "xml": x, "image": im}
        out = OUT / split / "label_xmls" / f"{stem}.xml"
        if not out.exists():
            out.write_bytes(fetch_entry(x))
        print(f"xml {stem} ok", flush=True)

    with open(RAW / "_id_map.json", "w", encoding="utf-8") as f:
        json.dump({f"{s}|{k}": v for (s, k), v in ids.items()}, f)
    return ids, pairs


def parse_counts(ids):
    rows = []
    for (split, key), info in ids.items():
        stem = info["id"]
        xml_path = OUT / split / "label_xmls" / f"{stem}.xml"
        try:
            root = ET.parse(xml_path).getroot()
        except Exception as exc:  # noqa: BLE001
            print("XML parse failed", xml_path, exc)
            continue
        objs = root.findall("object")
        valid = [o for o in objs if (o.findtext("deleted") or "0") != "1"]
        name = root.findtext("imgfilename") or info["image"]["name"].split("/")[-1]
        rows.append({
            "split": split,
            "image_id": stem,
            "orig_image": name,
            "orig_xml": info["xml"]["name"].split("/")[-1],
            "n_objects": len(valid),
        })
    return rows


def stratified_pick(rows, n, seed=42):
    import numpy as np
    rows = sorted(rows, key=lambda r: r["n_objects"])
    if n >= len(rows):
        return rows
    idx = np.linspace(0, len(rows) - 1, n)
    idx = sorted(set(int(round(i)) for i in idx))
    # pad if rounding collapsed indices
    k = 0
    while len(idx) < n and k < len(rows):
        if k not in idx:
            idx.append(k)
        k += 1
    idx = sorted(idx)[:n]
    return [rows[i] for i in idx]


def choose_and_download(rows, ids, n_train, n_val, n_test):
    by_split = {s: [r for r in rows if r["split"] == s] for s in ("Train", "Val", "Test")}
    want = {"Train": n_train, "Val": n_val, "Test": n_test}
    chosen = []
    for split, n in want.items():
        chosen += stratified_pick(by_split[split], min(n, len(by_split[split])))

    # Visualisation images spread over the density range of the chosen set.
    chosen_sorted = sorted(chosen, key=lambda r: r["n_objects"])
    targets = [0.02, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 0.99]
    viz = []
    for t in targets:
        pos = min(len(chosen_sorted) - 1, max(0, int(round(t * (len(chosen_sorted) - 1)))))
        cand = chosen_sorted[pos]
        if cand["image_id"] not in [v["image_id"] for v in viz]:
            viz.append(cand)
    for r in chosen:
        r["is_viz"] = int(any(v["image_id"] == r["image_id"] for v in viz))

    info_by_stem = {info["id"]: info for info in ids.values()}
    jobs = []
    for r in chosen:
        split = r["split"]
        info = info_by_stem[r["image_id"]]
        dest = OUT / split / "images" / f"{r['image_id']}.jpg"
        if not dest.exists():
            jobs.append((r, info["image"], dest))

    print(f"selected {len(chosen)} images ({sum(1 for r in chosen if r['is_viz'])} viz); "
          f"{len(jobs)} to download", flush=True)

    def work(job):
        r, entry, dest = job
        data = fetch_entry(entry)
        tmp = dest.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(dest)
        return r["image_id"], len(data)

    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(work, j) for j in jobs]
        for fut in as_completed(futs):
            sid, size = fut.result()
            done += size
            rate = done / 1e6 / max(time.time() - t0, 1e-9)
            print(f"image {sid} {size/1e6:.1f} MB  total {done/1e6:.0f} MB  {rate:.2f} MB/s", flush=True)

    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["split", "image_id", "orig_image", "orig_xml", "n_objects", "is_viz"])
        w.writeheader()
        for r in sorted(chosen, key=lambda r: (r["split"], r["image_id"])):
            w.writerow({k: r[k] for k in w.fieldnames})
    print("wrote", MANIFEST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", type=int, default=48)
    ap.add_argument("--val", type=int, default=16)
    ap.add_argument("--test", type=int, default=24)
    args = ap.parse_args()

    if not INDEX.exists():
        sys.exit("zip_index.json missing; run notebooks/_inspect_zip_remote.py first")
    index = json.load(open(INDEX, encoding="utf-8"))
    ids, pairs = download_xmls(index)
    rows = parse_counts(ids)
    json.dump(rows, open(RAW / "_annotation_counts.json", "w"), indent=1)
    print("parsed XMLs:", len(rows), "total objects:", sum(r["n_objects"] for r in rows))
    choose_and_download(rows, ids, args.train, args.val, args.test)


if __name__ == "__main__":
    main()
