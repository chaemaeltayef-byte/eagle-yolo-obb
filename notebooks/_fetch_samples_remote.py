import urllib.request, struct, json, zlib, os, sys

URL = "https://pba-freesoftware.eoc.dlr.de/EAGLE_Dataset_public.zip"

def get_range(a, b):
    req = urllib.request.Request(URL, headers={"Range": f"bytes={a}-{b}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

idx = json.load(open("data/raw/zip_index.json", encoding="utf-8"))
os.makedirs("data/raw/inspect", exist_ok=True)

want_ext = ".xml"
sel = [e for e in idx if e["name"].lower().endswith(want_ext)][:4]
sel += [e for e in idx if e["name"].lower().endswith(".jpg")][:2]

for e in sel:
    off = e["offset"]
    hdr = get_range(off, off + 30 + 4096)
    (sig, ver, flag, comp, mt, md, crc, csize, usize, nlen, elen) = struct.unpack_from("<4s5H3L2H", hdr, 0)
    assert sig == b"PK\x03\x04", sig
    data_start = off + 30 + nlen + elen
    raw = get_range(data_start, data_start + csize - 1)
    data = zlib.decompress(raw, -15) if comp == 8 else raw
    base = os.path.basename(e["name"])
    out = os.path.join("data/raw/inspect", base)
    with open(out, "wb") as f:
        f.write(data)
    print("saved", e["name"], "->", out, len(data))
