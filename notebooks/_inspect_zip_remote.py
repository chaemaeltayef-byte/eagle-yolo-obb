import urllib.request, struct, io, sys

URL = "https://pba-freesoftware.eoc.dlr.de/EAGLE_Dataset_public.zip"

def get_range(a, b):
    req = urllib.request.Request(URL, headers={"Range": f"bytes={a}-{b}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

# fetch tail to find EOCD
total = 3227174171
tail_start = total - 100000
tail = get_range(tail_start, total - 1)
i = tail.rfind(b"PK\x05\x06")
if i < 0:
    print("no EOCD"); sys.exit(1)
eocd = struct.unpack_from("<4s4H2LH", tail, i)
_, disk, cd_disk, n_disk, n_total, cd_size, cd_offset, comment_len = eocd
print(f"entries={n_total} cd_size={cd_size} cd_offset={cd_offset}")

# cd may be before our tail, fetch exactly
cd = get_range(cd_offset, cd_offset + cd_size - 1)
pos = 0
names = []
while pos + 46 <= len(cd) and cd[pos:pos+4] == b"PK\x01\x02":
    f = struct.unpack_from("<4s6H3L5H2L", cd, pos)
    (sig, ver_made, ver_need, flag, comp, mtime, mdate, crc, csize, usize,
     nlen, elen, clen, disk_start, iattr, eattr, lho) = f
    name = cd[pos+46:pos+46+nlen].decode("utf-8", "replace")
    names.append((name, usize, csize, lho, comp))
    pos += 46 + nlen + elen + clen

print("parsed", len(names), "entries")
for n in names[:20]:
    print(n)
print("...")
for n in names[-20:]:
    print(n)
exts = {}
for name, *_ in names:
    e = name.rsplit(".", 1)[-1].lower() if "." in name else "<dir>"
    exts[e] = exts.get(e, 0) + 1
print("extensions:", sorted(exts.items(), key=lambda x: -x[1])[:15])
import json
with open("data/raw/zip_index.json", "w") as f:
    json.dump([{"name": n, "usize": u, "csize": c, "offset": o, "comp": c2} for n, u, c, o, c2 in names], f)
