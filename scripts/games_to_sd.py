"""Put Apple II disk images on a Retrocade's SD card over WiFi.

usage: python scripts/games_to_sd.py <board-ip> <folder or files...>

Each .dsk (DOS 3.3 order) is converted to .nib (the only disk format NanoApple2
loads) with scripts/dsk2nib.py; .nib files go as they are. Every image is sent to
FPGA-Companion's POST /rom-load?name=<file>&insert=0, which saves it to /roms/
on the SD card without mounting it. Pick it afterwards in the OSD: Storage, Disk 0.
"""
import glob
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsk2nib import convert  # noqa: E402

ip, args = sys.argv[1], sys.argv[2:]
files = []
for a in args:
    files += sorted(glob.glob(os.path.join(a, "*"))) if os.path.isdir(a) else [a]

for f in files:
    base, ext = os.path.splitext(os.path.basename(f))
    ext = ext.lower()
    if ext == ".dsk":
        data = convert(open(f, "rb").read())
    elif ext == ".nib":
        data = open(f, "rb").read()
    else:
        print(f"skip {f} (only .dsk and .nib)")
        continue
    # short, plain names show best in the OSD file browser
    name = "".join(c if c.isalnum() or c in "-_" else "_" for c in base)[:40] + ".nib"
    req = urllib.request.Request(
        f"http://{ip}:3232/rom-load?name={name}&insert=0", data=data, method="POST",
        headers={"Content-Type": "application/octet-stream"})
    with urllib.request.urlopen(req, timeout=120) as r:
        print(f"{f} -> /roms/{name}: {r.read().decode(errors='replace').strip()}")
