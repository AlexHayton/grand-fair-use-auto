"""Pure Python 3 stdlib PNG encoder/decoder and pixel-art drawing helpers.

Provides an RGBA8 `Image` canvas with alpha blending, crisp geometric
primitives, and deterministic zlib-compressed PNG read/write using only
`zlib`, `struct`, `os`, and `math`.
"""

from __future__ import annotations

import math
import os
import struct
import zlib
from pathlib import Path
from typing import Iterable, Sequence

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _chunk(tag: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)


def encode_png_rgba(width: int, height: int, rgba: bytes | bytearray) -> bytes:
    """Encode a tightly packed RGBA8 buffer (`width * height * 4` bytes) to PNG."""
    if width <= 0 or height <= 0:
        raise ValueError(f"invalid PNG dimensions: {width}x{height}")
    expected = width * height * 4
    if len(rgba) != expected:
        raise ValueError(f"expected {expected} RGBA bytes, got {len(rgba)}")

    stride = width * 4
    raw = bytearray((stride + 1) * height)
    mv = memoryview(rgba)
    for y in range(height):
        dst = y * (stride + 1)
        raw[dst] = 0  # filter type 0 (None) for clean deterministic output
        raw[dst + 1 : dst + 1 + stride] = mv[y * stride : (y + 1) * stride]

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    return PNG_SIGNATURE + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def write_png(
    path: str | os.PathLike[str],
    width: int,
    height: int,
    rgba: bytes | bytearray,
    *,
    overwrite: bool = False,
) -> bool:
    """Write an RGBA8 buffer to `path`, creating parent directories as needed.

    Returns True if the file was written, or False if it already existed and
    `overwrite` is False.
    """
    p = Path(path)
    if not overwrite and p.exists():
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(encode_png_rgba(width, height, rgba))
    return True


def write_text_file(
    path: str | os.PathLike[str],
    text: str,
    *,
    overwrite: bool = False,
) -> bool:
    """Write text to `path`, creating parent directories as needed.

    Returns True if the file was written, or False if it already existed and
    `overwrite` is False.
    """
    p = Path(path)
    if not overwrite and p.exists():
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return True


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png_rgba(data: bytes) -> tuple[int, int, bytes]:
    """Decode an 8-bit PNG byte stream (types 0, 2, 3, 4, 6) into `(w, h, rgba)`."""
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG stream")
    pos = len(PNG_SIGNATURE)
    width = height = bit_depth = color_type = 0
    plte = b""
    trns = b""
    idat_parts: list[bytes] = []

    while pos + 8 <= len(data):
        length, tag = struct.unpack(">I4s", data[pos : pos + 8])
        pos += 8
        payload = data[pos : pos + length]
        pos += length
        (expected_crc,) = struct.unpack(">I", data[pos : pos + 4])
        pos += 4
        if (zlib.crc32(tag + payload) & 0xFFFFFFFF) != expected_crc:
            raise ValueError(f"CRC mismatch in PNG chunk {tag!r}")

        if tag == b"IHDR":
            width, height, bit_depth, color_type, comp, filt, inter = struct.unpack(
                ">IIBBBBB", payload
            )
            if bit_depth != 8 or comp != 0 or filt != 0 or inter != 0:
                raise ValueError(
                    f"unsupported PNG format: depth={bit_depth} comp={comp} filt={filt} inter={inter}"
                )
        elif tag == b"PLTE":
            plte = payload
        elif tag == b"tRNS":
            trns = payload
        elif tag == b"IDAT":
            idat_parts.append(payload)
        elif tag == b"IEND":
            break

    bpp_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    if color_type not in bpp_map:
        raise ValueError(f"unsupported PNG color_type={color_type}")
    bpp = bpp_map[color_type]
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat_parts))
    if len(raw) != height * (stride + 1):
        raise ValueError("unexpected decompressed IDAT length")

    recon = bytearray(height * stride)
    for y in range(height):
        src_off = y * (stride + 1)
        ftype = raw[src_off]
        row = raw[src_off + 1 : src_off + 1 + stride]
        dst_off = y * stride
        for i in range(stride):
            x = row[i]
            a = recon[dst_off + i - bpp] if i >= bpp else 0
            b = recon[dst_off - stride + i] if y > 0 else 0
            c = recon[dst_off - stride + i - bpp] if (y > 0 and i >= bpp) else 0
            if ftype == 0:
                val = x
            elif ftype == 1:
                val = (x + a) & 0xFF
            elif ftype == 2:
                val = (x + b) & 0xFF
            elif ftype == 3:
                val = (x + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                val = (x + _paeth(a, b, c)) & 0xFF
            else:
                raise ValueError(f"unsupported PNG filter type {ftype}")
            recon[dst_off + i] = val

    out = bytearray(width * height * 4)
    if color_type == 6:
        out[:] = recon
    elif color_type == 2:
        for i in range(width * height):
            out[i * 4 : i * 4 + 3] = recon[i * 3 : i * 3 + 3]
            out[i * 4 + 3] = 255
    elif color_type == 0:
        for i in range(width * height):
            v = recon[i]
            out[i * 4 : i * 4 + 4] = bytes((v, v, v, 255))
    elif color_type == 4:
        for i in range(width * height):
            v, a = recon[i * 2], recon[i * 2 + 1]
            out[i * 4 : i * 4 + 4] = bytes((v, v, v, a))
    elif color_type == 3:
        for i in range(width * height):
            idx = recon[i]
            r, g, b = plte[idx * 3 : idx * 3 + 3]
            a = trns[idx] if idx < len(trns) else 255
            out[i * 4 : i * 4 + 4] = bytes((r, g, b, a))

    return width, height, bytes(out)


def read_png(path: str | os.PathLike[str]) -> tuple[int, int, bytes]:
    """Read a PNG file from disk and return `(width, height, rgba_bytes)`."""
    return decode_png_rgba(Path(path).read_bytes())


Color = tuple[int, int, int, int]


def clamp8(v: float | int) -> int:
    return 0 if v < 0 else 255 if v > 255 else int(v)


def rgb(r: int, g: int, b: int, a: int = 255) -> Color:
    return (clamp8(r), clamp8(g), clamp8(b), clamp8(a))


def lerp_color(c0: Color, c1: Color, t: float) -> Color:
    t = max(0.0, min(1.0, t))
    return (
        clamp8(c0[0] + (c1[0] - c0[0]) * t),
        clamp8(c0[1] + (c1[1] - c0[1]) * t),
        clamp8(c0[2] + (c1[2] - c0[2]) * t),
        clamp8(c0[3] + (c1[3] - c0[3]) * t),
    )


class Image:
    """Mutable RGBA8 pixel canvas for procedural pixel art."""

    def __init__(self, width: int, height: int, fill: Color = (0, 0, 0, 0)) -> None:
        self.width = width
        self.height = height
        self.data = bytearray(width * height * 4)
        if fill != (0, 0, 0, 0):
            px = bytes(fill)
            for i in range(0, len(self.data), 4):
                self.data[i : i + 4] = px

    def copy(self) -> Image:
        out = Image(self.width, self.height)
        out.data[:] = self.data
        return out

    def get(self, x: int, y: int) -> Color:
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 4
            return (self.data[i], self.data[i + 1], self.data[i + 2], self.data[i + 3])
        return (0, 0, 0, 0)

    def put(self, x: int, y: int, c: Color) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 4
            self.data[i] = c[0]
            self.data[i + 1] = c[1]
            self.data[i + 2] = c[2]
            self.data[i + 3] = c[3]

    def blend(self, x: int, y: int, c: Color) -> None:
        """Porter-Duff source-over alpha blend at integer `(x, y)`."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        sa = c[3]
        if sa == 0:
            return
        if sa == 255:
            self.put(x, y, c)
            return
        i = (y * self.width + x) * 4
        da = self.data[i + 3]
        if da == 0:
            self.data[i : i + 4] = bytes(c)
            return
        inv = 255 - sa
        out_a = sa + (da * inv + 127) // 255
        if out_a == 0:
            return
        self.data[i] = (c[0] * sa + self.data[i] * inv + 127) // 255
        self.data[i + 1] = (c[1] * sa + self.data[i + 1] * inv + 127) // 255
        self.data[i + 2] = (c[2] * sa + self.data[i + 2] * inv + 127) // 255
        self.data[i + 3] = out_a

    def fill_rect(self, x: int, y: int, w: int, h: int, c: Color, blend: bool = False) -> None:
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        fn = self.blend if blend else self.put
        for py in range(y0, y1):
            for px in range(x0, x1):
                fn(px, py, c)

    def draw_rect(self, x: int, y: int, w: int, h: int, c: Color, blend: bool = False) -> None:
        if w <= 0 or h <= 0:
            return
        self.fill_rect(x, y, w, 1, c, blend)
        self.fill_rect(x, y + h - 1, w, 1, c, blend)
        self.fill_rect(x, y, 1, h, c, blend)
        self.fill_rect(x + w - 1, y, 1, h, c, blend)

    def draw_line(
        self, x0: int, y0: int, x1: int, y1: int, c: Color, thickness: int = 1, blend: bool = False
    ) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        fn = self.blend if blend else self.put
        r = thickness // 2
        while True:
            if thickness <= 1:
                fn(x0, y0, c)
            else:
                self.fill_circle(x0, y0, r, c, blend=blend)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_circle(
        self, cx: float, cy: float, r: float, c: Color, blend: bool = False
    ) -> None:
        if r < 0:
            return
        r2 = (r + 0.25) ** 2
        x0 = max(0, int(math.floor(cx - r - 1)))
        x1 = min(self.width - 1, int(math.ceil(cx + r + 1)))
        y0 = max(0, int(math.floor(cy - r - 1)))
        y1 = min(self.height - 1, int(math.ceil(cy + r + 1)))
        fn = self.blend if blend else self.put
        for py in range(y0, y1 + 1):
            dy = py - cy
            for px in range(x0, x1 + 1):
                dx = px - cx
                if dx * dx + dy * dy <= r2:
                    fn(px, py, c)

    def fill_ellipse(
        self, cx: float, cy: float, rx: float, ry: float, c: Color, blend: bool = False
    ) -> None:
        if rx <= 0 or ry <= 0:
            return
        x0 = max(0, int(math.floor(cx - rx - 1)))
        x1 = min(self.width - 1, int(math.ceil(cx + rx + 1)))
        y0 = max(0, int(math.floor(cy - ry - 1)))
        y1 = min(self.height - 1, int(math.ceil(cy + ry + 1)))
        fn = self.blend if blend else self.put
        for py in range(y0, y1 + 1):
            ny = (py - cy) / ry
            for px in range(x0, x1 + 1):
                nx = (px - cx) / rx
                if nx * nx + ny * ny <= 1.0:
                    fn(px, py, c)

    def fill_poly(self, pts: Sequence[tuple[float, float]], c: Color, blend: bool = False) -> None:
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.height - 1, int(math.ceil(max(ys))))
        fn = self.blend if blend else self.put
        n = len(pts)
        for py in range(y0, y1 + 1):
            y = py + 0.5
            xs: list[float] = []
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    t = (y - y_a) / (y_b - y_a)
                    xs.append(x_a + t * (x_b - x_a))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa = max(0, int(math.ceil(xs[i] - 0.5)))
                xb = min(self.width - 1, int(math.floor(xs[i + 1] - 0.5)))
                for px in range(xa, xb + 1):
                    fn(px, py, c)

    def fill_gradient_v(self, top: Color, bottom: Color, y0: int = 0, y1: int | None = None) -> None:
        end = self.height if y1 is None else min(self.height, y1)
        span = max(1, end - y0 - 1)
        for py in range(max(0, y0), end):
            c = lerp_color(top, bottom, (py - y0) / span)
            row = bytes(c) * self.width
            off = py * self.width * 4
            self.data[off : off + self.width * 4] = row

    def blit(self, src: Image, dx: int, dy: int, blend: bool = True) -> None:
        fn = self.blend if blend else self.put
        for sy in range(src.height):
            py = dy + sy
            if not (0 <= py < self.height):
                continue
            for sx in range(src.width):
                px = dx + sx
                if not (0 <= px < self.width):
                    continue
                c = src.get(sx, sy)
                if c[3] > 0:
                    fn(px, py, c)

    def add_outline(self, outline_color: Color = (10, 10, 14, 255)) -> None:
        """Add a 1px crisp dark outline around non-transparent pixels."""
        snap = self.copy()
        for y in range(self.height):
            for x in range(self.width):
                if snap.get(x, y)[3] > 0:
                    continue
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if snap.get(nx, ny)[3] > 0:
                        self.put(x, y, outline_color)
                        break

    def write_png(self, path: str | os.PathLike[str], *, overwrite: bool = False) -> bool:
        return write_png(path, self.width, self.height, self.data, overwrite=overwrite)
