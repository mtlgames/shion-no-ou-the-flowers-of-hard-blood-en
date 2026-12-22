"""Uncompressed Nitro graphics files of this game: NCGR tiles, NCLR palettes, NSCR maps, NCER cells.

    python -X utf8 tools/nitro.py info NAME ...      size, tile layout and map sharing of data/NAME.*
"""
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"
_files = {}


def files():
    """{name: bytes} of the dump's data/ folder."""
    if not _files:
        import ndspy.rom
        rom = ndspy.rom.NintendoDSRom(ROM.read_bytes())
        folder = rom.filenames["data"]
        for i, name in enumerate(folder.files):
            _files[name] = bytes(rom.files[folder.firstID + i])
    return _files


def chunk(data, magic):
    """(start, end) of a chunk's payload."""
    pos = 16
    while pos < len(data):
        size = struct.unpack_from("<I", data, pos + 4)[0]
        if data[pos:pos + 4] == magic:
            return pos + 8, pos + size
        pos += size
    raise ValueError(f"no {magic} chunk")


class Ncgr:
    """8bpp (or 4bpp) tiles as one array [tile, y, x]; `linear` sheets are kept as an image of the same shape."""

    def __init__(self, data):
        self.data = bytearray(data)
        a, _ = chunk(data, b"RAHC")
        self.h, self.w, depth = struct.unpack_from("<HHI", data, a)
        self.mapping, self.flags, size, offset = struct.unpack_from("<IIII", data, a + 8)
        self.bpp = 8 if depth == 4 else 4
        self.start, self.size = a + offset, size
        raw = np.frombuffer(data, np.uint8, size, self.start)
        if self.bpp == 4:
            raw = np.stack([raw & 15, raw >> 4], 1).reshape(-1)
        self.linear = bool(self.flags & 0xFF)
        if self.linear:
            self.pixels = raw.reshape(-1, self.w * 8).copy()
        else:
            self.tiles = raw.reshape(-1, 8, 8).copy()

    def save(self):
        raw = (self.pixels if self.linear else self.tiles).reshape(-1)
        if self.bpp == 4:
            raw = raw[0::2] | raw[1::2] << 4
        self.data[self.start:self.start + self.size] = raw.astype(np.uint8).tobytes()
        return bytes(self.data)

    def sheet(self):
        """The tiles laid out as the file's own width x height."""
        if self.linear:
            return self.pixels
        w = self.w if self.w != 0xFFFF else 32
        n = len(self.tiles) // w * w
        return self.tiles[:n].reshape(-1, w, 8, 8).swapaxes(1, 2).reshape(-1, w * 8)


def palette(data):
    """RGB array [n, 3], 5 bits widened to 8."""
    a, end = chunk(data, b"TTLP")
    c = np.frombuffer(data, np.uint16, (end - a - 16) // 2, a + 16).astype(int)
    rgb = np.stack([c & 31, c >> 5 & 31, c >> 10 & 31], 1)
    return (rgb << 3 | rgb >> 2).astype(np.uint8)


class Nscr:
    def __init__(self, data):
        self.data = bytearray(data)
        a, _ = chunk(data, b"NRCS")
        self.w, self.h, _, size = struct.unpack_from("<HHII", data, a)
        self.start = a + 12
        m = np.frombuffer(data, np.uint16, size // 2, self.start)
        tw, th = self.w // 8, self.h // 8
        if tw > 32:  # two 32-wide screens side by side
            parts = m.reshape(-1, 32, 32)
            m = np.concatenate([np.concatenate(parts[i:i + tw // 32], 1) for i in range(0, len(parts), tw // 32)])
        self.map = m.reshape(th, tw).copy()

    def draw(self, ncgr):
        t = ncgr.tiles
        idx = np.minimum(self.map & 0x3FF, len(t) - 1)
        out = np.empty((*self.map.shape, 8, 8), np.uint8)
        for y, x in np.ndindex(self.map.shape):
            v, tile = self.map[y, x], t[idx[y, x]]
            tile = tile[:, ::-1] if v & 0x400 else tile
            out[y, x] = tile[::-1] if v & 0x800 else tile
        return out.swapaxes(1, 2).reshape(self.h, self.w)

    def save(self):
        m = self.map
        if m.shape[1] > 32:
            m = np.concatenate([m[y:y + 32, x:x + 32].reshape(-1)
                                for y in range(0, m.shape[0], 32) for x in range(0, m.shape[1], 32)])
        raw = m.astype(np.uint16).tobytes()
        self.data[self.start:self.start + len(raw)] = raw
        return bytes(self.data)


def cells(data):
    """[[(x, y, w, h, tile, hflip, vflip, pal)]] of an NCER, tile as stored; also the mapping shift."""
    a, _ = chunk(data, b"KBEC")
    n, ext, off, mapping = struct.unpack_from("<HHII", data, a)
    size = {0: [(8, 8), (16, 16), (32, 32), (64, 64)], 1: [(16, 8), (32, 8), (32, 16), (64, 32)],
            2: [(8, 16), (8, 32), (16, 32), (32, 64)]}
    step, out = 16 if ext else 8, []
    table = a + off
    for i in range(n):
        count, _, pos = struct.unpack_from("<HHI", data, table + i * step)
        objs = []
        for k in range(count):
            a0, a1, a2 = struct.unpack_from("<HHH", data, table + n * step + pos + k * 6)
            w, h = size[a0 >> 14][a1 >> 14]
            y, x = a0 & 0xFF, a1 & 0x1FF
            objs.append((x - 512 if x > 255 else x, y - 256 if y > 127 else y, w, h, a2 & 0x3FF,
                         bool(a1 & 0x1000), bool(a1 & 0x2000), a2 >> 12))
        out.append(objs)
    return out, mapping


def info(name):
    f = files()
    g = Ncgr(f[name + ".NCGR"])
    print(f"{name}.NCGR {g.w}x{g.h} tiles, {g.bpp}bpp, {'linear' if g.linear else 'tiled'}, "
          f"{g.size // (8 * g.bpp)} tiles, mapping {g.mapping:#x}")
    return g


if __name__ == "__main__":
    for arg in sys.argv[2:]:
        g = info(arg)
        for s in sorted(k for k in files() if k.endswith(".NSCR") and k.startswith(arg)):
            m = Nscr(files()[s])
            ids = (m.map & 0x3FF).reshape(-1)
            u = len(set(ids.tolist()))
            print(f"   {s} {m.w}x{m.h}, {u} tiles for {len(ids)} places, max {ids.max()}, "
                  f"flips {int((m.map & 0xC00 > 0).sum())}, pal {sorted(set((m.map >> 12).reshape(-1).tolist()))}")
