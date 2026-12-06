import time, urllib.request, os
from concurrent.futures import ThreadPoolExecutor

URL = "https://pba-freesoftware.eoc.dlr.de/EAGLE_Dataset_public.zip"
OUT = os.path.join("data", "raw", "speedtest")

def grab(args):
    i, start, end = args
    req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}"})
    with urllib.request.urlopen(req, timeout=60) as r, open(os.path.join(OUT, f"p{i}"), "wb") as f:
        f.write(r.read())

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    n = int(os.environ.get("N", "8"))
    size = int(os.environ.get("SIZE", "8000000"))
    jobs = [(i, 1_000_000 + i * size, 1_000_000 + i * size + size - 1) for i in range(n)]
    t = time.time()
    with ThreadPoolExecutor(max_workers=n) as ex:
        list(ex.map(grab, jobs))
    dt = time.time() - t
    total = sum(os.path.getsize(os.path.join(OUT, f"p{i}")) for i in range(n))
    print(f"{total/1e6:.1f} MB in {dt:.1f}s = {total/1e6/dt:.2f} MB/s")
