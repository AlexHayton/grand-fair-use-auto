#!/usr/bin/env python3
"""Read GTA8.EXE's data object and inspect its state in a guest RAM dump.

The owner's own GTADOS/GTA8.EXE is read at run time; nothing of it is kept.
Only the DOS/4GW LE executable's data object (object 2, loaded at 0x130000) is
read; the code object is never loaded. Addresses here are those data-object load
addresses, with the fixups applied.

    gta8.py krishna DUMP...       the Hare Krishna counters in RAM dumps

At run time DOS/4GW moves the data object up by DATA_DELTA and pages it. A
dump from the probe's `memdump NAME 0 a00000` holds the page tables, so
`krishna` finds the page directory through a data page that never changes
(one of texts) and reads the addresses through it.

Payphone City, MIT.
"""

import argparse
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run import resolve_data_dir  # noqa: E402

DATA_DELTA = 0x1006E000
TEXT_PAGE = 0x13F000  # a page of texts, the same in RAM as in the file

# The Krishna line (M6B_PROBES.md, special ped groups).
PEDS, PED_SIZE, PED_COUNT = 0x3971C4, 0xE8, 200
GROUPS = 0x3971C0  # groups alive
SPAWNED = 0x3BA424  # ambient peds spawned; the 100th starts a group
PLAYER = 0x3BA568  # score i32; multiplier u16 at +4
KRISHNA_TYPES = {21: "leader", 22: "follower", 42: "leaderless"}


def find_exe(data: str | None) -> pathlib.Path:
    root = resolve_data_dir(data)
    dos = next((p for p in root.iterdir() if p.name.upper() == "GTADOS"), None)
    exe = dos and next((p for p in dos.iterdir() if p.name.upper() == "GTA8.EXE"), None)
    if exe is None:
        raise SystemExit(f"no GTADOS/GTA8.EXE in {root}")
    return exe


def load_data(path: pathlib.Path) -> tuple[int, bytearray]:
    """The data object's image (object 2), fixed up: (base, bytearray)."""
    with path.open("rb") as f:
        # Locate the LE header after the DOS/4GW stub without reading code pages.
        off = 0x30000
        le = -1
        while le < 0:
            f.seek(off)
            chunk = f.read(0x10000)
            if len(chunk) < 4:
                raise SystemExit(f"no LE header found in {path}")
            idx = chunk.find(b"LE\x00\x00")
            if idx >= 0:
                le = off + idx
            else:
                off += len(chunk) - 3
        f.seek(0)
        stub = f.read(le)
        host = next(
            j for j in range(le - 0x40, -1, -1)
            if stub[j:j + 2] == b"MZ" and struct.unpack_from("<I", stub, j + 0x3C)[0] + j == le
        )
        f.seek(le)
        hdr = f.read(0xC4)
        u = lambda o: struct.unpack_from("<I", hdr, o)[0]  # noqa: E731
        page, npages, last = u(0x28), u(0x14), u(0x2C)
        data_pages = u(0x80) + host
        f.seek(le + u(0x40))
        objs = [struct.unpack("<6I", f.read(24)) for _ in range(u(0x44))]
        vsize, base, _flags, first, count, _ = objs[1]
        img = bytearray(vsize + page)
        for p in range(count):
            pg = first + p
            n = page if pg != npages else last
            f.seek(data_pages + (pg - 1) * page)
            img[p * page:p * page + n] = f.read(n)
        f.seek(le + u(0x68))
        fp = struct.unpack(f"<{npages + 1}I", f.read(4 * (npages + 1)))
        rec_base = le + u(0x6C)
        for p in range(count):
            start, end = fp[first + p - 1], fp[first + p]
            if start == end:
                continue
            f.seek(rec_base + start)
            rec = f.read(end - start)
            o = 0
            while o < len(rec):
                src, flg = rec[o], rec[o + 1]
                o += 2
                if src & 0x20:
                    cnt = rec[o]
                    o += 1
                else:
                    srcoff = struct.unpack_from("<h", rec, o)[0]
                    o += 2
                if flg & 0x40:
                    tobj = struct.unpack_from("<H", rec, o)[0]
                    o += 2
                else:
                    tobj = rec[o]
                    o += 1
                if src & 0xF == 2:
                    toff = 0
                elif flg & 0x10:
                    toff = struct.unpack_from("<I", rec, o)[0]
                    o += 4
                else:
                    toff = struct.unpack_from("<H", rec, o)[0]
                    o += 2
                if src & 0x20:
                    offs = [struct.unpack_from("<h", rec, o + 2 * i)[0] for i in range(cnt)]
                    o += 2 * cnt
                else:
                    offs = [srcoff]
                if src & 0xF != 7:  # only 32-bit offsets matter here
                    continue
                target = objs[tobj - 1][1] + toff
                for so in offs:
                    a = p * page + so
                    if 0 <= a and a + 4 <= len(img):
                        img[a:a + 4] = struct.pack("<I", target)
    return base, img


class Ram:
    """A guest RAM dump, read at data-object addresses."""

    def __init__(self, dump: bytes, data_obj: tuple[int, bytearray]):
        self.ram = dump
        db, data = data_obj
        want = bytes(data[TEXT_PAGE - db:TEXT_PAGE - db + 0x1000])
        phys = dump.find(want)
        if phys < 0 or phys % 0x1000:
            raise SystemExit("the text page is not in this dump (dump from 0, at least 10 MB)")
        lin = TEXT_PAGE + DATA_DELTA
        self.dir = None
        for t in range(0, len(dump), 0x1000):
            pte = struct.unpack_from("<I", dump, t + ((lin >> 12) & 0x3FF) * 4)[0]
            if pte & 1 and pte & 0xFFFFF000 == phys:
                for d in range(0, len(dump), 0x1000):
                    pde = struct.unpack_from("<I", dump, d + (lin >> 22) * 4)[0]
                    if pde & 1 and pde & 0xFFFFF000 == t:
                        self.dir = d
                        break
            if self.dir is not None:
                break
        if self.dir is None:
            raise SystemExit("no page directory found")

    def read(self, addr: int, fmt: str = "<I"):
        lin = addr + DATA_DELTA
        pde = struct.unpack_from("<I", self.ram, self.dir + (lin >> 22) * 4)[0]
        pte = struct.unpack_from("<I", self.ram, (pde & 0xFFFFF000) + ((lin >> 12) & 0x3FF) * 4)[0]
        return struct.unpack_from(fmt, self.ram, (pte & 0xFFFFF000) | (lin & 0xFFF))[0]


def krishna(data_obj: tuple[int, bytearray], dumps):
    for path in dumps:
        r = Ram(pathlib.Path(path).read_bytes(), data_obj)
        line = []
        for i in range(PED_COUNT):
            p = PEDS + i * PED_SIZE
            if r.read(p + 0x17, "<h") == 0 or r.read(p + 0x62) not in KRISHNA_TYPES:
                continue
            line.append(
                (r.read(p + 0x80, "<b"), r.read(p, "<h"), KRISHNA_TYPES[r.read(p + 0x62)],
                 r.read(p + 0x66), r.read(p + 0x83) / 0x400000, r.read(p + 0x87) / 0x400000)
            )
        print(
            f"{pathlib.Path(path).name}: spawned {r.read(SPAWNED, '<h')}, groups {r.read(GROUPS)}, "
            f"score {r.read(PLAYER)} (x{r.read(PLAYER + 4, '<H')}), krishnas {len(line)}"
        )
        for gi, pid, what, mode, x, y in sorted(line):
            print(f"    #{gi} ped {pid} {what}, mode {mode}, at block ({x:.2f}, {y:.2f})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", help="Game folder (default: PPC_DATA or ppc.local.toml)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("krishna").add_argument("dump", nargs="+")
    args = ap.parse_args()
    data_obj = load_data(find_exe(args.data))
    krishna(data_obj, args.dump)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
