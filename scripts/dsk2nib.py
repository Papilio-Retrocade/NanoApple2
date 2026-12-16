"""Apple II .dsk (DOS 3.3 sector order) to .nib converter.

Python port of dsk2nib.c by Stephen A. Edwards (NanoApple2 disk2nib/), same output
byte for byte. usage: python dsk2nib.py <in.dsk> [out.nib]
.po (ProDOS order) and .woz images are not supported.
"""
import os
import sys

VOLUME, TRACKS, SECTORS, SECTOR_SIZE, RAW_TRACK_BYTES = 254, 35, 16, 256, 0x1A00
GCR = [
    0x96, 0x97, 0x9A, 0x9B, 0x9D, 0x9E, 0x9F, 0xA6, 0xA7, 0xAB, 0xAC, 0xAD, 0xAE, 0xAF, 0xB2, 0xB3,
    0xB4, 0xB5, 0xB6, 0xB7, 0xB9, 0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xCB, 0xCD, 0xCE, 0xCF, 0xD3,
    0xD6, 0xD7, 0xD9, 0xDA, 0xDB, 0xDC, 0xDD, 0xDE, 0xDF, 0xE5, 0xE6, 0xE7, 0xE9, 0xEA, 0xEB, 0xEC,
    0xED, 0xEE, 0xEF, 0xF2, 0xF3, 0xF4, 0xF5, 0xF6, 0xF7, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF]
SWAP = [0, 2, 1, 3]
LOGICAL = [0x0, 0x7, 0xE, 0x6, 0xD, 0x5, 0xC, 0x4, 0xB, 0x3, 0xA, 0x2, 0x9, 0x1, 0x8, 0xF]


def fm(out, d):
    out += bytes([(d >> 1) | 0xAA, d | 0xAA])


def data_field(out, page):
    buf2 = [0] * 86
    buf = [0] * 256
    buf2[0] = SWAP[page[1] & 3]
    buf2[1] = SWAP[page[0] & 3]
    j = 2
    for i in range(255, -1, -1):
        buf2[j] = ((buf2[j] << 2) | SWAP[page[i] & 3]) & 0xFF
        buf[i] = page[i] >> 2
        j = 0 if j == 85 else j + 1
    buf2 = [b & 0x3F for b in buf2]
    out += b"\xD5\xAA\xAD"
    last = 0
    for i in range(0x55, -1, -1):
        out.append(GCR[last ^ buf2[i]])
        last = buf2[i]
    for i in range(256):
        out.append(GCR[last ^ buf[i]])
        last = buf[i]
    out.append(GCR[last])
    out += b"\xDE\xAA\xEB"


def convert(dsk: bytes) -> bytes:
    if len(dsk) < TRACKS * SECTORS * SECTOR_SIZE:
        raise ValueError(f"{len(dsk)} bytes: not a 140 KB .dsk image")
    nib = bytearray()
    for track in range(TRACKS):
        t = dsk[track * 4096:(track + 1) * 4096]
        out = bytearray()
        for sector in range(SECTORS):
            out += b"\xFF" * 38
            out += b"\xD5\xAA\x96"
            for v in (VOLUME, track, sector, VOLUME ^ track ^ sector):
                fm(out, v)
            out += b"\xDE\xAA\xEB"
            out += b"\xFF" * 8
            s = LOGICAL[sector] * SECTOR_SIZE
            data_field(out, t[s:s + SECTOR_SIZE])
        out += b"\xFF" * (RAW_TRACK_BYTES - len(out))
        nib += out
    return bytes(nib)


if __name__ == "__main__":
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(os.path.basename(src))[0] + ".nib"
    data = convert(open(src, "rb").read())
    open(dst, "wb").write(data)
    print(f"{src} -> {dst} ({len(data)} bytes)")
