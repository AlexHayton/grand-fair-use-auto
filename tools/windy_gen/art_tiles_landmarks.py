"""Original 64x64 landmark & neighbourhood tiles for Windy City (Chicago, 1993-97).

Every tile here is drawn procedurally from scratch. They add the downtown
landmarks of the mid-90s skyline (the black bundled-tube tower, the X-braced
tower, the white marble tower, the theatre's vertical sign, the twin corncobs),
the parks and lakefront (lawns, trees, the pink marble fountain, beaches, the
island airstrip), the ballparks and arenas, and neighbourhood street fronts
(greystones, lofts, murals, hot dog stands, pawn shops) so the city reads as
Chicago from above and at street level.

Side tiles are one floor (64 px) of a facade and repeat left-right and
floor-to-floor, so each is drawn to tile seamlessly horizontally. Lid tiles
marked "quarter" draw one quadrant of a round feature centred on the tile's
bottom-right corner; place four of them in a 2x2 square with lid_rotation
0 (NW), 1 (NE), 2 (SE) and 3 (SW). The fountain is a 4x4 square laid out by
FOUNTAIN_LAYOUT.
"""

from __future__ import annotations

import math

from font_glyphs import draw_text
from png_io import Color, Image, lerp_color, rgb


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _h(x: int, y: int, seed: int) -> int:
    n = (x * 374761393 + y * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1103515245) & 0xFFFFFFFF
    return (n ^ (n >> 16)) & 0xFFFFFFFF


def _noise(base: Color, amp: int, seed: int, w: int = 64, h: int = 64) -> Image:
    img = Image(w, h)
    for y in range(h):
        for x in range(w):
            d = (_h(x, y, seed) % (amp * 2 + 1)) - amp
            img.put(x, y, rgb(base[0] + d, base[1] + d, base[2] + d, base[3]))
    return img


def _shade(c: Color, k: float) -> Color:
    return rgb(c[0] * k, c[1] * k, c[2] * k, c[3])


def _bricks(base: Color, mortar: Color, seed: int, course: int = 4, brick: int = 8, amp: int = 8) -> Image:
    img = _noise(base, amp, seed)
    for y in range(0, 64, course):
        img.fill_rect(0, y, 64, 1, mortar)
        off = brick // 2 if (y // course) % 2 else 0
        for x in range(off, 64, brick):
            img.fill_rect(x, y + 1, 1, course - 1, mortar)
    return img


def _chance(x: int, y: int, seed: int, pct: int) -> bool:
    return _h(x, y, seed) % 100 < pct


def _window(img: Image, x: int, y: int, w: int, h: int, seed: int, glass: Color,
            lit: Color = (232, 190, 104, 255), pct: int = 22, frame: Color | None = None) -> None:
    """A glazed window: dark glass with a sky glint, or warmly lit."""
    if frame is not None:
        img.fill_rect(x - 1, y - 1, w + 2, h + 2, frame)
    if _chance(x, y, seed, pct):
        img.fill_rect(x, y, w, h, lit)
        img.fill_rect(x, y + h - max(1, h // 4), w, max(1, h // 4), _shade(lit, 0.8))
    else:
        img.fill_rect(x, y, w, h, glass)
        img.fill_rect(x, y, max(1, w // 3), max(1, h // 2), _shade(glass, 1.45))


def _sign(img: Image, text: str, cx: int, y: int, fg: Color, fg2: Color | None = None,
          outline: Color | None = (10, 10, 14, 255)) -> None:
    draw_text(img, text, cx, y, 1, 1, fg, fg2 or fg, outline=outline, center=True)


def _awning(img: Image, x: int, y: int, w: int, h: int, c1: Color, c2: Color, stripe: int = 4) -> None:
    for i in range(w):
        col = c1 if (i // stripe) % 2 == 0 else c2
        img.fill_rect(x + i, y, 1, h, col)
    img.fill_rect(x, y + h - 1, w, 1, _shade(c1, 0.55))
    # scalloped valance
    for i in range(0, w, stripe):
        img.fill_rect(x + i, y + h, stripe - 1, 1, c1 if (i // stripe) % 2 == 0 else c2)


def _quarter(fn) -> Image:
    """Evaluate `fn(r, angle, x, y)` per pixel; centre at the tile's bottom-right corner."""
    img = Image(64, 64)
    for y in range(64):
        for x in range(64):
            dx = 64 - (x + 0.5)
            dy = 64 - (y + 0.5)
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)  # 0 = west of centre, pi/2 = north of centre
            img.put(x, y, fn(r, a, x, y))
    return img


def _wrap_circle(img: Image, cx: float, cy: float, r: float, c: Color, blend: bool = False) -> None:
    for ox in (-64, 0, 64):
        for oy in (-64, 0, 64):
            img.fill_circle(cx + ox, cy + oy, r, c, blend=blend)


def _canopy(img: Image, cx: float, cy: float, r: float, seed: int, wrap: bool = False) -> None:
    """A round tree crown seen from above, with a soft south-east shadow."""
    circ = _wrap_circle if wrap else (lambda im, a, b, rr, c, blend=False: im.fill_circle(a, b, rr, c, blend=blend))
    circ(img, cx + r * 0.35, cy + r * 0.4, r, (10, 24, 8, 110), blend=True)
    circ(img, cx, cy, r, (38, 86, 34, 255))
    circ(img, cx - r * 0.12, cy - r * 0.12, r * 0.78, (52, 108, 42, 255))
    for i in range(7):
        a = (_h(i, int(cx), seed) % 628) / 100.0
        d = r * (0.2 + (_h(i, int(cy), seed + 1) % 50) / 100.0)
        circ(img, cx + math.cos(a) * d - r * 0.15, cy + math.sin(a) * d - r * 0.15, r * 0.26, (78, 140, 56, 255))
    circ(img, cx - r * 0.35, cy - r * 0.35, r * 0.18, (112, 168, 74, 255))


# ---------------------------------------------------------------------------
# Skyline landmark facades
# ---------------------------------------------------------------------------


def side_sears_black() -> Image:
    """Black anodised aluminium & bronze glass of the 110-storey bundled tube."""
    img = Image(64, 64, (16, 16, 16, 255))
    for row in range(4):
        y = row * 16
        # black spandrel band with a bevelled aluminium lip
        img.fill_rect(0, y, 64, 5, (14, 14, 15, 255))
        img.fill_rect(0, y, 64, 1, (62, 60, 58, 255))
        img.fill_rect(0, y + 4, 64, 1, (6, 6, 6, 255))
        for col in range(8):
            x = col * 8
            lit = _chance(col, row, 501, 11)
            for k in range(11):  # bronze glass, brighter toward the head of the bay
                t = k / 10.0
                if lit:
                    g = lerp_color((246, 206, 116, 255), (206, 150, 78, 255), t)
                else:
                    g = lerp_color((112, 88, 60, 255), (34, 26, 20, 255), t)
                img.fill_rect(x + 2, y + 5 + k, 6, 1, g)
            if not lit:  # diagonal sky glint
                for k in range(5):
                    img.put(x + 6 - k // 2 - 1, y + 5 + k, (170, 150, 120, 255))
            img.fill_rect(x, y + 5, 2, 11, (50, 48, 46, 255))  # aluminium mullion
            img.fill_rect(x, y + 5, 1, 11, (92, 90, 86, 255))
            img.fill_rect(x + 1, y + 5, 1, 11, (22, 22, 22, 255))
    return img


def side_sears_crown() -> Image:
    """Louvred mechanical floor that caps each stepped tube."""
    img = side_sears_black()
    img.fill_rect(0, 0, 64, 30, (18, 18, 18, 255))
    for y in range(4, 28, 2):
        img.fill_rect(0, y, 64, 1, (44, 42, 40, 255))
    for x in range(0, 64, 16):
        img.fill_rect(x, 0, 2, 30, (30, 29, 28, 255))
    img.fill_rect(0, 0, 64, 3, (70, 68, 64, 255))
    img.fill_rect(0, 28, 64, 2, (8, 8, 8, 255))
    return img


def side_hancock_xbrace() -> Image:
    """Tapering black tower with exposed X-bracing."""
    img = Image(64, 64, (22, 22, 24, 255))
    for y in range(6, 58, 6):
        for x in range(6, 58, 6):
            _window(img, x, y, 4, 4, 511, (46, 56, 72, 255), pct=14)
    steel = (10, 10, 12, 255)
    hi = (86, 88, 94, 255)
    lo = (34, 34, 38, 255)
    for (x0, y0, x1, y1) in ((0, 0, 63, 63), (63, 0, 0, 63)):
        img.draw_line(x0, y0, x1, y1, lo, thickness=8)
        img.draw_line(x0, y0, x1, y1, steel, thickness=6)
    img.draw_line(0, 1, 62, 63, hi)
    img.draw_line(62, 0, 0, 62, hi)
    img.draw_rect(0, 0, 64, 64, steel)
    img.fill_rect(0, 0, 5, 64, steel)
    img.fill_rect(59, 0, 5, 64, steel)
    img.fill_rect(0, 0, 64, 5, steel)
    img.fill_rect(0, 59, 64, 5, steel)
    img.fill_rect(5, 5, 1, 54, lo)
    img.fill_rect(1, 1, 1, 62, hi)
    img.fill_rect(1, 1, 62, 1, hi)
    return img


def side_amoco_marble() -> Image:
    """White marble tower with chevron piers and slit windows."""
    img = _noise((222, 220, 212, 255), 4, 521)
    for x in range(0, 64, 8):
        img.fill_rect(x, 0, 3, 64, (238, 236, 230, 255))  # lit face of chevron
        img.fill_rect(x + 3, 0, 2, 64, (178, 176, 170, 255))  # shaded face
        img.fill_rect(x + 5, 0, 3, 64, (52, 58, 70, 255))  # slit window
        img.fill_rect(x + 5, 0, 1, 64, (92, 104, 124, 255))
    for y in range(0, 64, 16):
        img.fill_rect(0, y, 64, 1, (196, 194, 186, 255))
        for x in range(0, 64, 8):
            if _chance(x, y, 522, 18):
                img.fill_rect(x + 5, y + 2, 3, 12, (230, 196, 120, 255))
    return img


def _terracotta_base(seed: int) -> Image:
    img = _noise((232, 228, 216, 255), 4, seed)
    for x in (0, 16, 32, 48):
        img.fill_rect(x, 0, 4, 64, (246, 244, 236, 255))
        img.fill_rect(x + 4, 0, 1, 64, (186, 182, 170, 255))
    return img


def side_wrigley_terracotta() -> Image:
    """Gleaming white glazed terra cotta with paired windows."""
    img = _terracotta_base(531)
    for bay in range(4):
        x = bay * 16 + 6
        for row in range(3):
            y = 6 + row * 20
            for k in range(2):
                _window(img, x + k * 5, y, 4, 12, 532 + row, (44, 52, 66, 255), pct=24)
            img.fill_rect(x - 1, y + 14, 11, 2, (206, 200, 186, 255))  # spandrel
            img.put(x + 4, y + 15, (168, 150, 112, 255))
    return img


def side_wrigley_clock() -> Image:
    """Terra cotta clock tower stage with a big white clock face."""
    img = _terracotta_base(533)
    img.fill_rect(0, 0, 64, 5, (214, 208, 192, 255))
    img.fill_rect(0, 59, 64, 5, (214, 208, 192, 255))
    cx, cy = 32, 32
    img.fill_circle(cx, cy, 22, (170, 162, 140, 255))
    img.fill_circle(cx, cy, 20, (24, 26, 30, 255))
    img.fill_circle(cx, cy, 18, (248, 246, 236, 255))
    for i in range(12):
        a = i * math.pi / 6
        r0 = 13 if i % 3 else 11
        img.draw_line(int(cx + math.cos(a) * r0), int(cy + math.sin(a) * r0),
                      int(cx + math.cos(a) * 16), int(cy + math.sin(a) * 16), (24, 26, 30, 255))
    img.draw_line(cx, cy, cx - 8, cy - 6, (20, 20, 24, 255), thickness=3)  # 10 o'clock
    img.draw_line(cx, cy, cx + 9, cy - 10, (20, 20, 24, 255), thickness=2)  # 2 minutes past
    img.fill_circle(cx, cy, 2, (160, 128, 60, 255))
    return img


def side_tribune_gothic() -> Image:
    """Indiana limestone neo-gothic buttresses and pointed-arch windows."""
    img = _noise((178, 172, 158, 255), 6, 541)
    for y in range(0, 64, 8):
        img.fill_rect(0, y, 64, 1, (150, 144, 130, 255))
    for x in (0, 32):
        img.fill_rect(x, 0, 6, 64, (204, 198, 184, 255))  # buttress lit
        img.fill_rect(x + 6, 0, 2, 64, (112, 106, 94, 255))  # buttress shadow
        img.fill_poly([(x, 2), (x + 3, -4), (x + 6, 2)], (214, 208, 194, 255))
    for bx in (11, 43):
        for wy in (8, 38):
            img.fill_rect(bx, wy + 6, 14, 18, (36, 40, 52, 255))
            img.fill_poly([(bx, wy + 7), (bx + 7, wy), (bx + 14, wy + 7)], (36, 40, 52, 255))
            img.fill_rect(bx + 6, wy + 2, 2, 22, (150, 144, 130, 255))  # tracery mullion
            img.draw_line(bx + 1, wy + 7, bx + 7, wy + 1, (150, 144, 130, 255))
            img.draw_line(bx + 13, wy + 7, bx + 7, wy + 1, (150, 144, 130, 255))
            if _chance(bx, wy, 542, 40):
                img.fill_rect(bx + 1, wy + 10, 5, 12, (226, 186, 104, 255))
    return img


def _water_tower(crenels: bool) -> Image:
    img = _noise((196, 178, 132, 255), 9, 551)
    for row, y in enumerate(range(8, 64, 7)):
        img.fill_rect(0, y, 64, 1, (146, 128, 88, 255))
        off = (row % 2) * 6
        for x in range(off, 64, 12):
            img.fill_rect(x, y + 1, 1, 6, (150, 132, 92, 255))
    if crenels:  # crenellated parapet against the shadowed roof behind
        img.fill_rect(0, 0, 64, 8, (92, 82, 60, 255))
        for x in range(0, 64, 16):
            img.fill_rect(x, 0, 9, 8, (206, 188, 140, 255))
            img.fill_rect(x + 8, 0, 1, 8, (140, 122, 84, 255))
        img.fill_rect(0, 8, 64, 3, (170, 152, 108, 255))
    # corner turret pilasters
    for x in (0, 58):
        img.fill_rect(x, 8, 6, 56, (210, 192, 146, 255))
        img.fill_rect(x + 5, 8, 1, 56, (138, 120, 84, 255))
    # gothic slit window
    img.fill_rect(27, 24, 10, 28, (40, 36, 34, 255))
    img.fill_poly([(27, 25), (32, 17), (37, 25)], (40, 36, 34, 255))
    img.fill_rect(29, 28, 6, 20, (68, 84, 104, 255))
    img.fill_rect(31, 28, 1, 20, (40, 36, 34, 255))
    return img


def side_water_tower() -> Image:
    """Yellowed rough-faced limestone castle crown with crenellations."""
    return _water_tower(True)


def side_water_tower_base() -> Image:
    """The castle's lower stages with a gothic slit window."""
    return _water_tower(False)


def _theatre_marquee(phase: int) -> Image:
    img = _noise((198, 160, 112, 255), 5, 561)
    # glass lobby doors under the marquee
    img.fill_rect(0, 34, 64, 30, (52, 34, 26, 255))
    for x in range(3, 64, 12):
        img.fill_rect(x, 38, 9, 24, (238, 196, 120, 255))
        img.fill_rect(x + 4, 38, 1, 24, (140, 100, 60, 255))
    # marquee box
    img.fill_rect(0, 6, 64, 24, (24, 18, 20, 255))
    img.fill_rect(0, 30, 64, 3, (140, 96, 40, 255))
    img.fill_rect(2, 10, 60, 14, (246, 240, 220, 255))
    _sign(img, "THEATRE", 32, 14, (180, 24, 30, 255), outline=None)
    for i, x in enumerate(range(1, 64, 3)):
        on = (i + phase) % 3 != 0
        c = (255, 236, 140, 255) if on else (120, 86, 40, 255)
        img.put(x, 7, c)
        img.put(x, 27, c)
        img.put(x + 1, 7, _shade(c, 0.7))
    return img


def side_theatre_marquee() -> Image:
    return _theatre_marquee(0)


def side_theatre_sign() -> Image:
    """Arched terra cotta front with the tall vertical red name sign."""
    img = _noise((200, 164, 116, 255), 5, 562)
    img.fill_rect(0, 0, 64, 3, (166, 128, 84, 255))
    img.fill_circle(32, 34, 26, (168, 128, 82, 255))
    img.fill_circle(32, 34, 23, (60, 50, 52, 255))
    img.fill_rect(6, 34, 52, 30, (200, 164, 116, 255))
    img.fill_circle(32, 26, 9, (238, 200, 120, 255))
    img.fill_circle(32, 26, 7, (204, 150, 80, 255))
    # vertical sign
    img.fill_rect(25, 0, 14, 64, (176, 22, 30, 255))
    img.fill_rect(25, 0, 1, 64, (236, 98, 92, 255))
    img.fill_rect(38, 0, 1, 64, (96, 10, 16, 255))
    for i, ch in enumerate("CHICAGO"):
        draw_text(img, ch, 32, 1 + i * 9, 1, 1, (255, 250, 228, 255), (255, 214, 120, 255), center=True)
    return img


def side_marina_corncob() -> Image:
    """Scalloped round concrete balconies of the twin river towers."""
    img = Image(64, 64, (34, 36, 42, 255))
    for row in range(4):
        y = row * 16
        for x in range(0, 64, 8):  # floor-to-ceiling glass between the balconies
            for k in range(9):
                g = lerp_color((96, 120, 150, 255), (44, 56, 76, 255), k / 8.0)
                if _chance(x, row, 571, 20):
                    g = lerp_color((250, 214, 130, 255), (200, 150, 84, 255), k / 8.0)
                img.fill_rect(x + 1, y + 2 + k, 6, 1, g)
        for k in range(4):
            cx = k * 16 + 8
            img.fill_ellipse(cx, y + 14, 9.5, 3.4, (60, 60, 66, 255))  # underside shadow
            img.fill_ellipse(cx, y + 12.6, 9, 3.2, (150, 148, 142, 255))
            img.fill_ellipse(cx, y + 12, 9, 2.6, (226, 224, 216, 255))
            img.fill_ellipse(cx, y + 11.6, 7, 1.2, (244, 242, 236, 255))
            img.fill_ellipse(cx, y + 11, 8, 0.8, (120, 126, 134, 255))  # rail
        img.fill_rect(0, y + 15, 64, 1, (24, 24, 28, 255))
    return img


def side_parking_garage() -> Image:
    """Open concrete parking decks with car noses and headlights showing."""
    img = _noise((168, 166, 160, 255), 4, 581)
    for y0 in (4, 36):
        img.fill_rect(0, y0, 64, 24, (22, 22, 26, 255))
        img.fill_rect(0, y0 + 20, 64, 4, (112, 110, 104, 255))  # parapet wall
        img.fill_rect(0, y0 + 20, 64, 1, (204, 202, 196, 255))
        for i, x in enumerate(range(3, 64, 16)):
            if _chance(i, y0, 583, 70):
                paint = [(158, 30, 32, 255), (38, 76, 150, 255), (206, 202, 188, 255),
                         (52, 52, 56, 255)][_h(i, y0, 582) % 4]
                img.fill_rect(x + 1, y0 + 10, 12, 10, _shade(paint, 0.55))   # body in shadow
                img.fill_rect(x, y0 + 12, 14, 8, paint)
                img.fill_rect(x + 2, y0 + 8, 10, 5, _shade(paint, 0.8))      # cabin
                img.fill_rect(x + 3, y0 + 9, 8, 3, (80, 100, 120, 255))      # windscreen
                img.fill_rect(x + 1, y0 + 16, 3, 2, (252, 244, 200, 255))
                img.fill_rect(x + 10, y0 + 16, 3, 2, (252, 244, 200, 255))
                img.fill_rect(x + 5, y0 + 18, 4, 1, (20, 20, 20, 255))       # plate gap
    for x in range(0, 64, 32):
        img.fill_rect(x, 0, 5, 64, (194, 192, 186, 255))
        img.fill_rect(x + 4, 0, 1, 64, (112, 110, 104, 255))
        img.fill_rect(x, 0, 1, 64, (222, 220, 214, 255))
    img.fill_rect(0, 0, 64, 1, (222, 220, 214, 255))
    img.fill_rect(0, 63, 64, 1, (130, 128, 122, 255))
    return img


def side_colonnade_marble() -> Image:
    """White marble classical colonnade (museums, the stadium's peristyle)."""
    img = _noise((224, 220, 208, 255), 4, 591)
    img.fill_rect(0, 12, 64, 46, (84, 80, 74, 255))  # shadowed portico
    img.fill_rect(0, 12, 64, 6, (60, 56, 52, 255))
    for x in (8, 40):
        img.fill_rect(x + 2, 30, 12, 26, (44, 40, 38, 255))  # door / window behind
    img.fill_rect(0, 0, 64, 10, (232, 228, 218, 255))  # entablature
    img.fill_rect(0, 3, 64, 1, (190, 186, 174, 255))
    for x in range(0, 64, 4):
        img.put(x, 8, (176, 172, 160, 255))  # dentils
    img.fill_rect(0, 10, 64, 2, (170, 166, 154, 255))
    for cx in (4, 20, 36, 52):
        img.fill_rect(cx - 6, 12, 12, 3, (238, 234, 224, 255))  # capital
        img.fill_rect(cx - 4, 15, 8, 41, (226, 222, 210, 255))
        img.fill_rect(cx - 2, 15, 1, 41, (196, 192, 180, 255))  # fluting
        img.fill_rect(cx + 1, 15, 1, 41, (196, 192, 180, 255))
        img.fill_rect(cx + 3, 15, 1, 41, (168, 164, 152, 255))
        img.fill_rect(cx - 5, 56, 10, 2, (210, 206, 194, 255))
    img.fill_rect(0, 58, 64, 6, (200, 196, 184, 255))  # stylobate steps
    img.fill_rect(0, 61, 64, 1, (166, 162, 150, 255))
    return img


def side_beaux_arts() -> Image:
    """Warm limestone Beaux-Arts front with tall round-arched windows."""
    img = _noise((204, 188, 152, 255), 5, 601)
    for y in range(40, 64, 6):
        img.fill_rect(0, y, 64, 1, (164, 148, 114, 255))  # rusticated base
    img.fill_rect(0, 0, 64, 6, (222, 208, 174, 255))
    for x in range(0, 64, 4):
        img.fill_rect(x, 6, 2, 2, (168, 152, 118, 255))
    for cx in (16, 48):
        img.fill_rect(cx - 9, 16, 18, 38, (160, 144, 110, 255))
        img.fill_circle(cx, 16, 9, (160, 144, 110, 255))
        img.fill_rect(cx - 7, 16, 14, 38, (42, 46, 56, 255))
        img.fill_circle(cx, 16, 7, (42, 46, 56, 255))
        img.fill_rect(cx - 1, 9, 2, 45, (180, 164, 128, 255))
        img.fill_rect(cx - 7, 30, 14, 1, (180, 164, 128, 255))
        if _chance(cx, 0, 602, 50):
            img.fill_rect(cx - 6, 32, 5, 20, (232, 194, 116, 255))
        img.fill_rect(cx - 2, 7, 4, 3, (222, 208, 174, 255))  # keystone
    for x in (0, 32):
        img.fill_rect(x, 6, 2, 58, (220, 206, 172, 255))
    return img


def side_glass_green() -> Image:
    """Reflective green glass curtain wall on the river bend."""
    img = Image(64, 64)
    for y in range(64):
        for x in range(64):
            t = ((x + y * 2) % 64) / 64.0
            c = lerp_color((54, 112, 104, 255), (122, 180, 168, 255), 0.5 - abs(t - 0.5))
            img.put(x, y, c)
    for y in range(0, 64, 16):
        img.fill_rect(0, y, 64, 2, (196, 210, 208, 255))
        img.fill_rect(0, y + 2, 64, 1, (34, 72, 68, 255))
    for x in range(0, 64, 8):
        img.fill_rect(x, 0, 1, 64, (40, 86, 80, 255))
    return img


def side_glass_blue() -> Image:
    """Post-modern rose granite piers framing blue glass."""
    img = Image(64, 64)
    img.fill_gradient_v((76, 112, 156, 255), (44, 70, 110, 255))
    for y in range(0, 64, 16):
        img.fill_rect(0, y, 64, 4, (168, 122, 112, 255))
        img.fill_rect(0, y + 3, 64, 1, (120, 84, 78, 255))
        for x in range(0, 64, 8):
            if _chance(x, y, 611, 15):
                img.fill_rect(x + 9, y + 6, 5, 8, (232, 200, 130, 255))
    for x in range(8, 64, 16):
        img.fill_rect(x, 0, 1, 64, (34, 50, 76, 255))
    for x in (0, 32):
        img.fill_rect(x, 0, 6, 64, (180, 132, 120, 255))
        img.fill_rect(x + 5, 0, 1, 64, (118, 82, 76, 255))
        img.fill_rect(x + 1, 0, 1, 64, (206, 162, 150, 255))
    return img


def side_mies_steel() -> Image:
    """Black steel I-beam mullions and grey glass, International Style."""
    img = Image(64, 64)
    img.fill_gradient_v((84, 86, 88, 255), (56, 58, 62, 255))
    for y in range(0, 64, 16):
        img.fill_rect(0, y + 12, 64, 4, (18, 18, 20, 255))
        for x in range(0, 64, 8):
            if _chance(x, y, 621, 16):
                img.fill_rect(x + 2, y + 1, 5, 10, (226, 210, 160, 255))
    for x in range(0, 64, 8):
        img.fill_rect(x, 0, 2, 64, (20, 20, 22, 255))
        img.fill_rect(x, 0, 1, 64, (78, 80, 84, 255))
    return img


def side_cbot_deco() -> Image:
    """Grey limestone Art Deco piers rising in vertical stripes."""
    img = _noise((176, 174, 166, 255), 4, 631)
    for x in range(0, 64, 16):
        img.fill_rect(x, 0, 6, 64, (204, 202, 194, 255))
        img.fill_rect(x + 6, 0, 1, 64, (128, 126, 118, 255))
        img.fill_rect(x + 8, 0, 6, 64, (40, 42, 48, 255))
        for y in range(4, 64, 16):
            img.fill_rect(x + 8, y + 10, 6, 4, (120, 116, 104, 255))  # aluminium spandrel
            img.fill_poly([(x + 8, y + 14), (x + 11, y + 10), (x + 14, y + 14)], (160, 152, 128, 255))
            if _chance(x, y, 632, 22):
                img.fill_rect(x + 9, y, 4, 9, (230, 196, 118, 255))
    return img


def _dept_store(clock: bool) -> Image:
    img = _noise((150, 132, 126, 255), 5, 641)
    img.fill_rect(0, 0, 64, 8, (170, 152, 144, 255))
    _awning(img, 0, 8, 64, 6, (30, 86, 58, 255), (24, 70, 48, 255), stripe=8)
    for x in (2, 34):
        img.fill_rect(x, 18, 28, 40, (56, 40, 32, 255))
        img.fill_rect(x + 1, 19, 26, 38, (236, 206, 150, 255))
        for k, mx in enumerate((x + 6, x + 14, x + 21)):  # mannequins
            col = [(170, 40, 50, 255), (40, 60, 120, 255), (30, 30, 34, 255)][k]
            img.fill_circle(mx, 27, 2, (214, 180, 150, 255))
            img.fill_rect(mx - 2, 30, 5, 12, col)
            img.fill_rect(mx - 1, 42, 1, 8, (60, 46, 40, 255))
            img.fill_rect(mx + 1, 42, 1, 8, (60, 46, 40, 255))
    img.fill_rect(0, 58, 64, 6, (118, 104, 98, 255))
    if clock:
        img.fill_rect(56, 14, 8, 3, (52, 70, 54, 255))
        img.fill_rect(52, 16, 3, 22, (52, 70, 54, 255))
        img.fill_circle(53, 24, 7, (66, 100, 74, 255))
        img.fill_circle(53, 24, 5, (244, 240, 224, 255))
        img.draw_line(53, 24, 53, 20, (20, 20, 20, 255))
        img.draw_line(53, 24, 56, 25, (20, 20, 20, 255))
    return img


def side_dept_store() -> Image:
    """State Street department store display windows under green awnings."""
    return _dept_store(False)


def side_dept_store_clock() -> Image:
    """The same, with the famous green bronze corner clock."""
    return _dept_store(True)


def side_chicago_window() -> Image:
    """White terra cotta Chicago-school frame with wide three-part windows."""
    img = _terracotta_base(651)
    for y in (6, 38):
        img.fill_rect(4, y, 56, 22, (226, 222, 210, 255))
        for k, (x, w) in enumerate(((6, 8), (15, 34), (50, 8))):
            _window(img, x, y + 2, w, 18, 652 + k, (40, 48, 62, 255), pct=20)
        img.fill_rect(4, y + 24, 56, 3, (210, 204, 190, 255))
    return img


# ---------------------------------------------------------------------------
# Ballparks, arenas & stadiums
# ---------------------------------------------------------------------------


def side_ivy_wall() -> Image:
    """Ivy-covered brick outfield wall."""
    img = _bricks((132, 62, 46, 255), (96, 46, 36, 255), 661)
    for y in range(8, 64):
        for x in range(64):
            density = 30 + (y - 8) * 2
            if _h(x // 2, y // 2, 662) % 100 < density:
                v = _h(x, y, 663) % 4
                c = [(34, 84, 30, 255), (48, 110, 38, 255), (66, 132, 48, 255), (24, 64, 24, 255)][v]
                img.put(x, y, c)
    img.fill_rect(0, 0, 64, 5, (36, 74, 42, 255))  # padded cap
    img.fill_rect(0, 5, 64, 1, (20, 44, 24, 255))
    return img


def side_ballpark_marquee() -> Image:
    """Red ballpark marquee announcing today's day game."""
    img = _bricks((126, 58, 44, 255), (92, 42, 34, 255), 671)
    img.fill_rect(4, 2, 56, 30, (24, 24, 28, 255))
    img.fill_rect(6, 4, 52, 26, (186, 26, 36, 255))
    img.fill_rect(10, 7, 44, 20, (236, 232, 220, 255))
    _sign(img, "TODAY", 32, 9, (30, 60, 140, 255), outline=None)
    _sign(img, "1:20", 32, 18, (186, 26, 36, 255), outline=None)
    img.fill_rect(30, 32, 4, 32, (40, 40, 44, 255))  # sign post
    for x in (6, 44):
        img.fill_rect(x, 40, 14, 24, (32, 30, 34, 255))  # turnstile gates
        for gx in range(x + 1, x + 14, 3):
            img.fill_rect(gx, 40, 1, 24, (110, 112, 118, 255))
    return img


def side_ballpark_concrete() -> Image:
    """Precast concrete grandstand with arched ramps and blue steel rails."""
    img = _noise((190, 188, 180, 255), 4, 681)
    img.fill_rect(0, 0, 64, 6, (36, 76, 148, 255))
    img.fill_rect(0, 6, 64, 1, (20, 44, 90, 255))
    for cx in (16, 48):
        img.fill_rect(cx - 10, 20, 20, 36, (60, 62, 70, 255))
        img.fill_circle(cx, 20, 10, (60, 62, 70, 255))
        img.fill_rect(cx - 10, 36, 20, 1, (36, 76, 148, 255))
        img.draw_line(cx - 9, 54, cx + 9, 38, (150, 148, 140, 255), thickness=2)  # ramp
    img.fill_rect(0, 56, 64, 8, (160, 158, 150, 255))
    for x in (0, 32):
        img.fill_rect(x, 6, 4, 50, (206, 204, 196, 255))
    return img


def side_arena_brick() -> Image:
    """Tan brick arena with a wide band of dark glass and steel trim."""
    img = _bricks((150, 108, 74, 255), (118, 84, 58, 255), 691)
    img.fill_rect(0, 18, 64, 24, (40, 46, 58, 255))
    for x in range(0, 64, 8):
        img.fill_rect(x, 18, 1, 24, (150, 156, 166, 255))
    img.fill_rect(0, 18, 64, 2, (186, 192, 200, 255))
    img.fill_rect(0, 40, 64, 2, (186, 192, 200, 255))
    for x in range(4, 64, 16):
        img.fill_rect(x, 24, 6, 12, (90, 120, 160, 255))
    img.fill_rect(0, 0, 64, 4, (190, 194, 200, 255))
    return img


def side_stadium_old() -> Image:
    """1929 red-brown brick arena with cream terra cotta frieze."""
    img = _bricks((120, 60, 46, 255), (90, 44, 34, 255), 701)
    img.fill_rect(0, 4, 64, 14, (214, 196, 160, 255))
    for x in range(2, 64, 10):  # relief figures
        img.fill_circle(x + 3, 8, 2, (176, 156, 120, 255))
        img.fill_rect(x + 1, 10, 4, 6, (176, 156, 120, 255))
    img.fill_rect(0, 18, 64, 2, (170, 150, 114, 255))
    for cx in (16, 48):
        img.fill_rect(cx - 7, 28, 14, 30, (42, 40, 44, 255))
        img.fill_circle(cx, 28, 7, (42, 40, 44, 255))
        img.fill_rect(cx - 5, 30, 10, 26, (82, 96, 118, 255))
        img.fill_rect(cx, 22, 1, 34, (42, 40, 44, 255))
    return img


# ---------------------------------------------------------------------------
# Neighbourhood fronts
# ---------------------------------------------------------------------------


def side_greystone() -> Image:
    """Rough-faced Bedford limestone two-flat with a projecting bay."""
    img = _noise((158, 156, 146, 255), 9, 711)
    for y in range(8, 64, 6):
        img.fill_rect(0, y, 64, 1, (124, 122, 112, 255))
        for x in range((y // 6 % 2) * 8, 64, 16):
            img.fill_rect(x, y + 1, 1, 5, (128, 126, 116, 255))
    img.fill_rect(0, 0, 64, 7, (110, 108, 100, 255))  # pressed metal cornice
    for x in range(2, 64, 6):
        img.fill_rect(x, 5, 3, 4, (88, 86, 80, 255))
    # bay window
    img.fill_rect(8, 12, 34, 44, (178, 176, 166, 255))
    img.fill_rect(8, 12, 3, 44, (198, 196, 186, 255))
    img.fill_rect(39, 12, 3, 44, (112, 110, 102, 255))
    for wx, ww in ((13, 6), (21, 9), (32, 6)):
        _window(img, wx, 16, ww, 16, 712, (40, 44, 54, 255), pct=35)
        _window(img, wx, 38, ww, 14, 713, (40, 44, 54, 255), pct=35)
    # entry door
    img.fill_rect(48, 26, 10, 30, (70, 48, 34, 255))
    img.fill_rect(50, 28, 6, 10, (180, 150, 90, 255))
    img.fill_rect(46, 56, 14, 8, (136, 134, 126, 255))
    return img


def side_warehouse_loft() -> Image:
    """Dark red brick loft with segmental-arch steel-sash windows."""
    img = _bricks((112, 48, 36, 255), (78, 34, 28, 255), 721)
    for y in (6, 36):
        for cx in (10, 32, 54):
            img.fill_rect(cx - 7, y + 4, 14, 20, (40, 44, 50, 255))
            img.fill_ellipse(cx, y + 4, 7, 3, (40, 44, 50, 255))
            img.fill_ellipse(cx, y + 3, 8, 3, (150, 140, 124, 255))
            img.fill_ellipse(cx, y + 4, 7, 3, (40, 44, 50, 255))
            for gx in range(cx - 7, cx + 7, 4):
                img.fill_rect(gx, y + 2, 1, 22, (86, 92, 98, 255))
            for gy in range(y + 8, y + 24, 5):
                img.fill_rect(cx - 7, gy, 14, 1, (86, 92, 98, 255))
            if _chance(cx, y, 722, 25):
                img.fill_rect(cx - 6, y + 9, 3, 4, (230, 190, 110, 255))
            img.fill_rect(cx - 8, y + 24, 16, 2, (150, 140, 124, 255))
    return img


def side_loading_dock() -> Image:
    """Ground-floor loading dock with roll-up doors and a steel canopy."""
    img = _bricks((118, 54, 40, 255), (84, 38, 30, 255), 731)
    img.fill_rect(0, 8, 64, 5, (70, 74, 82, 255))
    img.fill_rect(0, 13, 64, 1, (30, 32, 36, 255))
    for x in (6, 36):
        img.fill_rect(x, 20, 22, 36, (36, 36, 40, 255))
        img.fill_rect(x + 1, 21, 20, 34, (132, 136, 142, 255))
        for y in range(23, 55, 4):
            img.fill_rect(x + 1, y, 20, 1, (96, 100, 108, 255))
        img.fill_rect(x - 2, 46, 3, 8, (230, 184, 40, 255))
        img.fill_rect(x + 21, 46, 3, 8, (230, 184, 40, 255))
    img.fill_rect(0, 56, 64, 8, (112, 110, 104, 255))
    return img


def side_mural() -> Image:
    """Brightly painted neighbourhood mural on a brick party wall."""
    img = _bricks((150, 80, 60, 255), (120, 62, 48, 255), 741)
    for y in range(2, 60):  # dusk sky gradient
        img.fill_rect(0, y, 64, 1, lerp_color((246, 150, 80, 255), (70, 120, 190, 255), min(1.0, y / 40)))
    img.fill_rect(0, 2, 64, 1, (240, 196, 60, 255))
    img.fill_circle(32, 28, 12, (250, 184, 52, 255))
    for i in range(16):
        a = i * math.pi / 8
        img.draw_line(int(32 + math.cos(a) * 14), int(28 + math.sin(a) * 14),
                      int(32 + math.cos(a) * 20), int(28 + math.sin(a) * 20), (252, 210, 70, 255))
    img.fill_circle(32, 28, 8, (254, 232, 120, 255))
    img.fill_poly([(-2, 52), (12, 32), (28, 52)], (122, 62, 150, 255))
    img.fill_poly([(36, 52), (50, 34), (66, 52)], (122, 62, 150, 255))
    img.fill_poly([(12, 52), (32, 38), (52, 52)], (48, 138, 76, 255))
    img.fill_poly([(12, 52), (32, 38), (24, 52)], (36, 112, 62, 255))
    img.fill_rect(0, 46, 64, 14, (200, 58, 72, 255))
    img.fill_rect(0, 46, 64, 1, (140, 34, 48, 255))
    for x in range(0, 64, 8):  # flowers on stems
        img.fill_rect(x + 4, 50, 1, 8, (36, 110, 56, 255))
        img.fill_circle(x + 4, 50, 2, (252, 224, 70, 255))
        img.put(x + 4, 50, (210, 120, 40, 255))
        img.fill_circle(x + 1, 55, 1.5, (244, 130, 190, 255))
    img.fill_rect(0, 60, 64, 4, (84, 44, 38, 255))
    img.draw_rect(0, 2, 64, 58, (30, 24, 40, 255))
    return img


def _storefront(seed: int, upper: Color, sign_bg: Color, text: str, text_col: Color,
                awning: tuple[Color, Color] | None = None, interior: Color = (232, 196, 128, 255),
                bars: bool = False) -> Image:
    img = _bricks(upper, _shade(upper, 0.72), seed)
    img.fill_rect(0, 3, 64, 15, sign_bg)
    img.fill_rect(0, 3, 64, 1, _shade(sign_bg, 1.4))
    img.fill_rect(0, 17, 64, 1, _shade(sign_bg, 0.5))
    _sign(img, text, 32, 7, text_col)
    top = 18
    if awning:
        _awning(img, 0, 18, 64, 6, awning[0], awning[1])
        top = 25
    img.fill_rect(2, top + 1, 38, 58 - top, (40, 36, 34, 255))
    img.fill_rect(3, top + 2, 36, 56 - top, interior)
    img.fill_rect(3, top + 2 + (56 - top) * 2 // 3, 36, 2, _shade(interior, 0.6))  # counter
    img.fill_rect(44, top + 1, 16, 63 - top, (44, 38, 36, 255))  # door
    img.fill_rect(46, top + 3, 12, 14, _shade(interior, 0.9))
    if bars:
        for x in range(4, 40, 4):
            img.fill_rect(x, top + 2, 1, 56 - top, (60, 62, 68, 255))
        for x in range(46, 58, 3):
            img.fill_rect(x, top + 3, 1, 14, (60, 62, 68, 255))
    img.fill_rect(0, 59, 64, 5, (96, 92, 86, 255))
    return img


def side_storefront_hotdog() -> Image:
    img = _storefront(751, (140, 66, 48, 255), (246, 206, 40, 255), "HOT DOGS", (200, 30, 30, 255),
                      awning=((200, 30, 30, 255), (246, 206, 40, 255)))
    img.fill_rect(8, 34, 20, 5, (218, 160, 90, 255))  # the dog, dragged through the garden
    img.fill_rect(10, 33, 16, 3, (176, 70, 50, 255))
    img.fill_rect(11, 34, 14, 1, (250, 210, 40, 255))
    img.put(14, 33, (60, 150, 50, 255))
    img.put(20, 33, (60, 150, 50, 255))
    return img


def side_storefront_pizza() -> Image:
    return _storefront(752, (128, 64, 50, 255), (30, 110, 54, 255), "PIZZA", (250, 248, 236, 255),
                       awning=((200, 34, 40, 255), (246, 244, 232, 255)), interior=(240, 186, 110, 255))


def side_storefront_pawn() -> Image:
    img = _storefront(753, (110, 92, 80, 255), (28, 40, 96, 255), "PAWN", (246, 206, 70, 255),
                      interior=(200, 186, 150, 255), bars=True)
    for bx, by in ((6, 8), (12, 8), (9, 13)):  # the three golden balls
        img.fill_circle(bx, by, 2, (246, 206, 70, 255))
    return img


def side_storefront_taqueria() -> Image:
    img = _storefront(754, (214, 96, 136, 255), (36, 176, 170, 255), "TACOS", (250, 246, 230, 255),
                      interior=(246, 200, 120, 255))
    for i, x in enumerate(range(0, 64, 6)):  # papel picado
        c = [(250, 90, 140, 255), (250, 210, 60, 255), (80, 200, 120, 255), (90, 130, 250, 255)][i % 4]
        img.fill_poly([(x, 19), (x + 5, 19), (x + 2.5, 24)], c)
    return img


def side_storefront_chinatown() -> Image:
    img = _noise((176, 36, 36, 255), 6, 755)
    for y in range(2, 12, 3):  # glazed green tile eave
        for x in range(0, 64, 4):
            img.fill_rect(x, y, 4, 3, (40, 130, 84, 255) if (x // 4 + y) % 2 else (30, 104, 68, 255))
    img.fill_rect(0, 11, 64, 2, (224, 176, 50, 255))
    img.fill_poly([(-2, 2), (4, 2), (-2, -3)], (224, 176, 50, 255))
    img.fill_rect(14, 15, 36, 12, (224, 176, 50, 255))  # gilt name board
    img.fill_rect(16, 17, 32, 8, (150, 20, 24, 255))
    for k in range(4):
        x = 19 + k * 8
        img.fill_rect(x, 18, 4, 1, (240, 204, 90, 255))
        img.fill_rect(x + 1, 18, 1, 6, (240, 204, 90, 255))
        img.fill_rect(x, 21, 4, 1, (240, 204, 90, 255))
    img.fill_rect(4, 30, 36, 28, (46, 20, 20, 255))
    img.fill_rect(5, 31, 34, 26, (238, 190, 110, 255))
    img.fill_rect(44, 30, 14, 34, (70, 24, 20, 255))
    for lx in (7, 57):  # lanterns
        img.fill_rect(lx, 13, 1, 4, (40, 30, 20, 255))
        img.fill_ellipse(lx, 21, 4, 5, (236, 40, 34, 255))
        img.fill_rect(lx - 2, 16, 5, 1, (224, 176, 50, 255))
        img.fill_rect(lx - 2, 26, 5, 1, (224, 176, 50, 255))
        img.fill_ellipse(lx - 1, 20, 1.5, 2.5, (255, 120, 90, 255))
    img.fill_rect(0, 59, 64, 5, (96, 92, 86, 255))
    return img


def side_storefront_records() -> Image:
    img = _storefront(756, (60, 54, 58, 255), (16, 16, 18, 255), "RECORDS", (246, 246, 240, 255),
                      interior=(220, 186, 120, 255))
    for cx in (12, 30):
        img.fill_circle(cx, 40, 7, (16, 16, 18, 255))
        img.fill_circle(cx, 40, 2, (210, 40, 40, 255))
        img.fill_circle(cx - 2, 38, 1, (90, 90, 96, 255))
    return img


def side_storefront_liquor() -> Image:
    img = _storefront(757, (128, 112, 96, 255), (22, 22, 40, 255), "LIQUORS", (255, 70, 90, 255),
                      interior=(200, 200, 190, 255), bars=True)
    img.draw_rect(1, 4, 62, 13, (80, 170, 255, 255))
    return img


def side_firehouse() -> Image:
    """Red brick engine house with a tall red apparatus door."""
    img = _bricks((150, 56, 42, 255), (110, 40, 32, 255), 761)
    img.fill_rect(0, 2, 64, 11, (196, 188, 168, 255))
    _sign(img, "ENGINE", 32, 4, (150, 24, 24, 255), outline=None)
    img.fill_rect(10, 16, 44, 48, (196, 188, 168, 255))
    img.fill_rect(13, 19, 38, 45, (186, 28, 30, 255))
    for y in range(19, 64, 9):
        img.fill_rect(13, y, 38, 1, (130, 16, 20, 255))
    for x in range(16, 50, 8):
        img.fill_rect(x, 23, 6, 5, (200, 220, 236, 255))
    img.fill_rect(31, 19, 2, 45, (130, 16, 20, 255))
    return img


def side_hospital() -> Image:
    """Pale concrete hospital wing with ribbon windows and an EMERGENCY sign."""
    img = _noise((212, 210, 202, 255), 3, 771)
    for y in (4, 22):
        img.fill_rect(0, y, 64, 10, (52, 70, 90, 255))
        for x in range(0, 64, 8):
            img.fill_rect(x, y, 1, 10, (176, 178, 176, 255))
            if _chance(x, y, 772, 30):
                img.fill_rect(x + 1, y + 1, 7, 8, (226, 232, 210, 255))
    img.fill_rect(0, 38, 64, 10, (246, 246, 242, 255))
    _sign(img, "EMERGENCY", 32, 40, (210, 30, 36, 255), outline=None)
    img.fill_rect(20, 50, 24, 14, (60, 80, 100, 255))
    img.fill_rect(22, 52, 20, 12, (170, 210, 230, 255))
    img.fill_rect(4, 50, 10, 10, (26, 90, 180, 255))
    draw_text(img, "H", 9, 51, 1, 1, (250, 250, 250, 255), center=True)
    return img


def side_highrise_concrete() -> Image:
    """Exposed concrete frame apartment tower with recessed balconies."""
    img = Image(64, 64, (190, 186, 176, 255))
    for row in range(4):
        y = row * 16
        for col in range(4):
            x = col * 16
            img.fill_rect(x + 3, y + 3, 11, 10, (54, 58, 66, 255))
            _window(img, x + 4, y + 4, 4, 8, 781 + row, (70, 78, 92, 255), pct=30)
            _window(img, x + 9, y + 4, 4, 8, 782 + row, (70, 78, 92, 255), pct=30)
            img.fill_rect(x + 3, y + 11, 11, 2, (150, 146, 138, 255))  # balcony rail
        img.fill_rect(0, y, 64, 3, (206, 202, 192, 255))
    for x in range(0, 64, 16):
        img.fill_rect(x, 0, 3, 64, (210, 206, 196, 255))
        img.fill_rect(x + 2, 0, 1, 64, (150, 146, 138, 255))
    return img


def side_greenhouse() -> Image:
    """Victorian glasshouse wall with palms pressing against the panes."""
    img = Image(64, 64)
    img.fill_gradient_v((150, 196, 176, 255), (90, 140, 112, 255))
    for x, h in ((8, 44), (26, 34), (46, 48)):
        top = 64 - h
        img.fill_rect(x, top, 3, h, (90, 70, 46, 255))
        for k in range(-2, 3):  # drooping fronds
            img.draw_line(x + 1, top, x + 1 + k * 6, top + 4 + abs(k) * 3, (40, 110, 52, 255), thickness=3)
    for x in range(0, 64, 8):
        img.fill_rect(x, 0, 1, 64, (236, 240, 236, 255))
    for y in range(0, 64, 12):
        img.fill_rect(0, y, 64, 1, (236, 240, 236, 255))
    img.fill_rect(0, 58, 64, 6, (200, 196, 186, 255))
    return img


def side_thompson_glass() -> Image:
    """Sky-blue glass panels with salmon-red mullions (state government centre)."""
    img = Image(64, 64)
    img.fill_gradient_v((150, 190, 220, 255), (90, 136, 180, 255))
    for x in range(0, 64, 16):
        img.fill_rect(x, 0, 3, 64, (214, 108, 96, 255))
        img.fill_rect(x + 8, 0, 1, 64, (236, 236, 236, 255))
    for y in range(0, 64, 16):
        img.fill_rect(0, y, 64, 3, (214, 108, 96, 255))
        img.fill_rect(0, y + 8, 64, 1, (236, 236, 236, 255))
    for x in range(0, 64, 16):
        img.draw_line(x + 3, 3, x + 15, 15, (200, 224, 244, 255))
    return img


def side_corten() -> Image:
    """Rust-brown weathering steel frame with bronze glass (civic centre)."""
    img = Image(64, 64)
    img.fill_gradient_v((92, 70, 52, 255), (70, 52, 40, 255))
    for y in range(0, 64, 16):
        img.fill_rect(0, y + 12, 64, 4, (120, 62, 34, 255))
        img.fill_rect(0, y + 12, 64, 1, (150, 84, 48, 255))
        for x in range(0, 64, 16):
            if _chance(x, y, 1101, 18):
                img.fill_rect(x + 3, y + 1, 10, 10, (214, 176, 112, 255))
    for x in range(0, 64, 16):
        img.fill_rect(x, 0, 3, 64, (128, 66, 36, 255))
        img.fill_rect(x, 0, 1, 64, (162, 92, 54, 255))
        img.fill_rect(x + 2, 0, 1, 64, (84, 42, 24, 255))
    for i in range(30):  # rust streaks
        x, y = _h(i, 1, 1102) % 64, _h(i, 2, 1102) % 56
        img.fill_rect(x, y, 1, 6, (110, 58, 32, 160), blend=True)
    return img


def side_carbide() -> Image:
    """Dark green terra cotta with gold-leaf trim (the 1929 deco tower)."""
    img = _noise((30, 64, 46, 255), 4, 1111)
    for x in range(0, 64, 8):
        img.fill_rect(x, 0, 3, 64, (40, 84, 60, 255))
        img.fill_rect(x + 3, 0, 1, 64, (196, 160, 64, 255))
        img.fill_rect(x + 4, 0, 4, 64, (20, 30, 28, 255))
    for y in range(0, 64, 16):
        img.fill_rect(0, y, 64, 2, (210, 174, 70, 255))
        for x in range(0, 64, 8):
            img.fill_rect(x + 4, y + 7, 4, 2, (24, 46, 36, 255))
            if _chance(x, y, 1112, 22):
                img.fill_rect(x + 4, y + 3, 4, 4, (236, 200, 110, 255))
    return img


# ---------------------------------------------------------------------------
# Lids: parks, lakefront and ground
# ---------------------------------------------------------------------------


def lid_grass() -> Image:
    img = _noise((70, 124, 50, 255), 9, 801)
    for y in range(64):
        if (y // 8) % 2:
            for x in range(64):
                img.blend(x, y, (110, 160, 70, 40))
    for i in range(30):
        x, y = _h(i, 1, 802) % 64, _h(i, 2, 802) % 64
        img.put(x, y, (48, 96, 36, 255) if i % 2 else (124, 172, 84, 255))
    return img


def lid_grass_trees() -> Image:
    img = lid_grass()
    for cx, cy, r in ((17, 18, 12), (46, 40, 14), (14, 50, 9)):
        _canopy(img, cx, cy, r, 803)
    return img


def lid_tree_canopy() -> Image:
    img = _noise((34, 74, 30, 255), 6, 811)
    pts = [(8, 8, 13), (40, 6, 14), (24, 30, 15), (56, 32, 13), (8, 50, 13), (40, 54, 14), (60, 60, 9)]
    for cx, cy, r in pts:
        _canopy(img, cx, cy, r, 812, wrap=True)
    return img


def lid_park_path() -> Image:
    """Grass with a north-south gravel promenade and lamp posts (rotate for E-W)."""
    img = lid_grass()
    img.fill_rect(20, 0, 24, 64, (196, 182, 150, 255))
    for y in range(64):
        for x in range(20, 44):
            if _h(x, y, 821) % 9 == 0:
                img.put(x, y, (168, 154, 124, 255))
    img.fill_rect(19, 0, 1, 64, (150, 138, 110, 255))
    img.fill_rect(44, 0, 1, 64, (150, 138, 110, 255))
    for y in (10, 42):
        img.fill_circle(16, y, 2, (30, 34, 30, 255))
        img.fill_circle(16, y, 1, (250, 236, 170, 255))
    img.fill_rect(46, 26, 4, 12, (110, 80, 50, 255))  # bench
    img.fill_rect(46, 26, 1, 12, (70, 50, 30, 255))
    return img


def _fountain_px(fx: float, fy: float, phase: int) -> Color:
    """The tiered pink marble fountain on a 256 px canvas centred at (128, 128)."""
    dx, dy = fx - 128, fy - 128
    r = math.hypot(dx, dy)
    pink = (222, 172, 162, 255)
    pink_dk = (178, 128, 120, 255)
    ripple = (r + phase * 3.0) % 9.0
    if r > 124:
        return (204, 192, 172, 255) if (int(fx) // 16 + int(fy) // 16) % 2 else (192, 180, 160, 255)
    if r > 120:
        return pink if r > 122 else pink_dk
    if r > 64:
        return (72, 156, 184, 255) if ripple < 1.2 else (38, 118, 150, 255)
    for rim_out, rim_in, water in ((64, 58, (52, 138, 168, 255)), (46, 42, (64, 150, 178, 255)),
                                   (30, 26, (84, 166, 192, 255))):
        if rim_in < r <= rim_out:
            return pink if r > rim_in + 2 else pink_dk
    if r > 46:
        return (150, 210, 224, 255) if ripple < 1.5 else (52, 138, 168, 255)
    if r > 30:
        return (170, 222, 234, 255) if ripple < 2 else (64, 150, 178, 255)
    if r > 14:
        return (200, 236, 244, 255) if ripple < 3 else (84, 166, 192, 255)
    if r > 10:
        return pink
    return (240, 250, 252, 255) if (int(r * 2) + phase) % 3 else (186, 228, 238, 255)


def _fountain(col: int, row: int, phase: int) -> Image:
    """One 64 px cell (col, row) of the north-west quarter of the fountain."""
    img = Image(64, 64)
    for y in range(64):
        for x in range(64):
            img.put(x, y, _fountain_px(col * 64 + x + 0.5, row * 64 + y + 0.5, phase))
    ox, oy = col * 64, row * 64
    # bronze sea-horse group in the outer basin, on the diagonal
    sx, sy = 128 - 92 * math.cos(math.pi / 4) - ox, 128 - 92 * math.sin(math.pi / 4) - oy
    img.fill_circle(sx, sy, 7, (66, 112, 90, 255))
    img.fill_circle(sx - 2, sy - 2, 4, (112, 162, 132, 255))
    img.fill_circle(sx + 3, sy + 3, 2, (40, 76, 60, 255))
    for k in range(6):  # its spray arcing toward the centre
        d = 84 - k * 4 - phase * 2
        img.fill_circle(128 - d * 0.7071 - ox, 128 - d * 0.7071 - oy, 1.5, (236, 248, 250, 255))
    # the centre jet's spray ring
    for k in range(8):
        a = math.pi + k * (math.pi / 2) / 8 + phase * 0.05
        d = 18 + phase * 3
        img.fill_circle(128 + math.cos(a) * d - ox, 128 + math.sin(a) * d - oy, 1.2, (246, 252, 252, 255))
    return img


def lid_fountain_corner() -> Image:
    """Fountain 4x4, outer corner cell (see FOUNTAIN_LAYOUT)."""
    return _fountain(0, 0, 0)


def lid_fountain_edge_n() -> Image:
    return _fountain(1, 0, 0)


def lid_fountain_edge_w() -> Image:
    return _fountain(0, 1, 0)


def lid_fountain_center() -> Image:
    return _fountain(1, 1, 0)


# (col, row) in a 4x4 square -> (lid tile, lid_rotation)
FOUNTAIN_LAYOUT = {
    (0, 0): ("fountain_corner", 0), (1, 0): ("fountain_edge_n", 0),
    (2, 0): ("fountain_edge_w", 1), (3, 0): ("fountain_corner", 1),
    (0, 1): ("fountain_edge_w", 0), (1, 1): ("fountain_center", 0),
    (2, 1): ("fountain_center", 1), (3, 1): ("fountain_edge_n", 1),
    (0, 2): ("fountain_edge_n", 3), (1, 2): ("fountain_center", 3),
    (2, 2): ("fountain_center", 2), (3, 2): ("fountain_edge_w", 2),
    (0, 3): ("fountain_corner", 3), (1, 3): ("fountain_edge_w", 3),
    (2, 3): ("fountain_edge_n", 2), (3, 3): ("fountain_corner", 2),
}


def lid_flowerbed() -> Image:
    img = lid_grass()
    img.fill_rect(0, 29, 64, 6, (200, 186, 154, 255))
    img.fill_rect(29, 0, 6, 64, (200, 186, 154, 255))
    cols = [(220, 40, 56, 255), (250, 210, 50, 255), (150, 70, 190, 255), (250, 250, 240, 255)]
    for bi, (bx, by) in enumerate(((4, 4), (38, 4), (4, 38), (38, 38))):
        img.fill_rect(bx, by, 22, 22, (92, 66, 44, 255))
        for i in range(70):
            x = bx + 1 + _h(i, bi, 831) % 20
            y = by + 1 + _h(i, bi, 832) % 20
            img.put(x, y, cols[(i + bi) % 4])
            img.put(x + 1, y, (60, 120, 40, 255))
    return img


def lid_beach_sand() -> Image:
    img = _noise((226, 206, 158, 255), 7, 841)
    for y in range(0, 64, 9):
        for x in range(64):
            if (x + y * 3) % 17 < 6:
                img.put(x, y + (x // 9) % 2, (206, 186, 140, 255))
    for i in range(6):
        x, y = _h(i, 3, 842) % 60, _h(i, 4, 842) % 60
        img.put(x, y, (180, 160, 120, 255))
        img.put(x + 2, y + 3, (180, 160, 120, 255))
    return img


def lid_beach_umbrellas() -> Image:
    img = lid_beach_sand()
    for cx, cy, c1, c2 in ((18, 18, (236, 60, 60, 255), (250, 250, 240, 255)),
                           (46, 44, (40, 120, 220, 255), (250, 220, 60, 255))):
        img.fill_circle(cx + 4, cy + 4, 10, (150, 126, 86, 120), blend=True)
        for k in range(8):
            a0 = k * math.pi / 4
            img.fill_poly([(cx, cy), (cx + math.cos(a0) * 10, cy + math.sin(a0) * 10),
                           (cx + math.cos(a0 + math.pi / 4) * 10, cy + math.sin(a0 + math.pi / 4) * 10)],
                          c1 if k % 2 else c2)
        img.fill_circle(cx, cy, 1, (60, 60, 60, 255))
    img.fill_rect(40, 8, 7, 16, (250, 200, 60, 255))  # towels
    img.fill_rect(40, 12, 7, 2, (230, 90, 140, 255))
    img.fill_rect(10, 40, 7, 16, (60, 180, 200, 255))
    img.fill_rect(10, 46, 7, 2, (250, 250, 250, 255))
    return img


def lid_beach_surf() -> Image:
    """Sand to the west, breaking foam, lake to the east (rotate as needed)."""
    img = lid_beach_sand()
    for y in range(64):
        edge = 30 + int(4 * math.sin(y / 64 * math.pi * 4))
        for x in range(edge - 6, 64):
            if x < edge:
                img.put(x, y, (190, 168, 124, 255))
            elif x < edge + 3:
                img.put(x, y, (240, 246, 246, 255))
            elif x < edge + 8:
                img.put(x, y, (120, 184, 196, 255) if (x + y) % 3 else (220, 236, 240, 255))
            else:
                d = (_h(x, y, 851) % 9) - 4
                img.put(x, y, rgb(18 + d, 68 + d, 86 + d))
    return img


def lid_rail_tracks() -> Image:
    """Two north-south running tracks on ballast (rotate for east-west)."""
    img = _noise((104, 96, 88, 255), 12, 861)
    for tx in (8, 38):
        for y in range(0, 64, 6):
            img.fill_rect(tx, y, 18, 3, (88, 64, 44, 255))
            img.fill_rect(tx, y + 2, 18, 1, (62, 44, 30, 255))
        for rx in (tx + 4, tx + 13):
            img.fill_rect(rx, 0, 2, 64, (150, 154, 160, 255))
            img.fill_rect(rx, 0, 1, 64, (196, 200, 206, 255))
    return img


def lid_parking_lot() -> Image:
    """Striped surface lot with a few parked cars (rotate as needed)."""
    img = _noise((62, 64, 68, 255), 5, 871)
    for y0, y1 in ((0, 22), (42, 64)):
        for x in range(0, 64, 13):
            img.fill_rect(x, y0, 1, y1 - y0, (220, 222, 216, 255))
    img.fill_rect(0, 22, 64, 1, (220, 222, 216, 255))
    img.fill_rect(0, 41, 64, 1, (220, 222, 216, 255))
    paints = [(170, 30, 34, 255), (30, 70, 150, 255), (224, 220, 206, 255), (40, 40, 44, 255), (60, 120, 70, 255)]
    for i, x in enumerate(range(0, 64, 13)):
        for y0 in (2, 44):
            if _chance(i, y0, 872, 55):
                p = paints[_h(i, y0, 873) % len(paints)]
                img.fill_rect(x + 2, y0, 9, 18, p)
                img.fill_rect(x + 3, y0 + (4 if y0 == 2 else 11), 7, 4, (40, 50, 62, 255))
                img.fill_rect(x + 3, y0 + 1, 7, 1, _shade(p, 1.3))
    img.fill_rect(28, 29, 8, 2, (220, 222, 216, 255))
    img.fill_poly([(36, 26), (41, 30), (36, 34)], (220, 222, 216, 255))
    return img


def lid_runway() -> Image:
    """North-south airstrip asphalt with centreline dashes and edge stripes."""
    img = _noise((54, 56, 60, 255), 4, 881)
    img.fill_rect(4, 0, 2, 64, (230, 230, 226, 255))
    img.fill_rect(58, 0, 2, 64, (230, 230, 226, 255))
    img.fill_rect(31, 4, 2, 24, (236, 236, 232, 255))
    img.fill_rect(31, 40, 2, 20, (236, 236, 232, 255))
    for x in (22, 40):
        for y in range(64):
            if _h(x, y, 882) % 5 == 0:
                img.fill_rect(x, y, 3, 1, (40, 40, 42, 255))
    for y in (8, 40):
        img.fill_circle(1, y, 1.2, (250, 246, 200, 255))
        img.fill_circle(62, y, 1.2, (250, 246, 200, 255))
    return img


def lid_runway_threshold() -> Image:
    img = lid_runway()
    img.fill_rect(8, 0, 48, 64, (54, 56, 60, 255))
    for x in range(9, 56, 6):
        img.fill_rect(x, 2, 4, 22, (236, 236, 232, 255))
    draw_text(img, "36", 32, 32, 3, 3, (236, 236, 232, 255), center=True, spacing=3)
    return img


def lid_market_stalls() -> Image:
    """Open-air street market: tarps, carts and folding tables."""
    img = _noise((90, 88, 86, 255), 6, 891)
    tarps = [((40, 90, 190, 255), (30, 70, 150, 255)), ((210, 60, 50, 255), (240, 230, 220, 255)),
             ((60, 150, 80, 255), (240, 220, 80, 255)), ((240, 180, 50, 255), (220, 120, 40, 255))]
    for i, (x, y, w, h) in enumerate(((2, 2, 26, 18), (34, 4, 28, 16), (4, 40, 22, 20), (36, 38, 24, 22))):
        c1, c2 = tarps[i % 4]
        img.fill_rect(x + 2, y + 2, w, h, (40, 40, 40, 120), blend=True)
        for k in range(w):
            img.fill_rect(x + k, y, 1, h, c1 if (k // 3) % 2 else c2)
        img.fill_rect(x, y + h // 2, w, 1, _shade(c1, 0.6))
    for i in range(24):
        x, y = _h(i, 5, 892) % 62, 24 + _h(i, 6, 892) % 14
        img.put(x, y, [(240, 210, 170, 255), (60, 40, 30, 255), (200, 50, 50, 255)][i % 3])
    return img


def lid_basketball_court() -> Image:
    img = _noise((70, 112, 90, 255), 4, 901)
    w = (236, 236, 228, 255)
    img.draw_rect(3, 2, 58, 60, w)
    img.fill_rect(3, 31, 58, 1, w)
    for a in range(0, 360, 4):
        t = math.radians(a)
        img.put(int(32 + math.cos(t) * 8), int(31.5 + math.sin(t) * 8), w)
    for top in (True, False):
        y0 = 2 if top else 46
        img.fill_rect(24, y0, 16, 16, (150, 70, 50, 255))
        img.draw_rect(24, y0, 16, 16, w)
        ky = y0 + 16 if top else y0
        for a in range(0, 181, 6):
            t = math.radians(a)
            img.put(int(32 + math.cos(t) * 8), int(ky + (math.sin(t) * 8 if top else -math.sin(t) * 8)), w)
        by = 5 if top else 58
        img.fill_rect(28, by, 8, 1, (250, 250, 250, 255))
        img.fill_circle(32, by + (2 if top else -2), 1.5, (240, 120, 40, 255))
    return img


def lid_boardwalk() -> Image:
    img = _noise((150, 112, 76, 255), 8, 911)
    for y in range(0, 64, 8):
        img.fill_rect(0, y, 64, 1, (92, 64, 42, 255))
        off = (_h(0, y, 912) % 4) * 16
        img.fill_rect(off % 64, y, 1, 8, (92, 64, 42, 255))
        for x in range(4, 64, 16):
            img.put(x, y + 3, (70, 60, 50, 255))
            img.put(x, y + 5, (70, 60, 50, 255))
    return img


def lid_vacant_lot() -> Image:
    img = _noise((116, 100, 78, 255), 12, 921)
    for i in range(40):
        x, y = _h(i, 7, 922) % 62, _h(i, 8, 922) % 62
        img.fill_rect(x, y, 2, 2, (70, 120, 44, 255) if i % 3 else (96, 140, 60, 255))
    for i in range(10):
        x, y = _h(i, 9, 923) % 58, _h(i, 10, 923) % 58
        img.fill_rect(x, y, 4, 3, (150, 140, 128, 255))
        img.put(x + 1, y + 1, (100, 92, 84, 255))
    img.fill_circle(44, 18, 5, (24, 24, 26, 255))
    img.fill_circle(44, 18, 2.5, (116, 100, 78, 255))
    return img


def lid_sidewalk_tree() -> Image:
    """Scored sidewalk with a parkway tree in an iron-grated pit."""
    img = _noise((148, 146, 140, 255), 6, 931)
    for k in (0, 32):
        img.fill_rect(k, 0, 1, 64, (108, 106, 100, 255))
        img.fill_rect(0, k, 64, 1, (108, 106, 100, 255))
    img.fill_rect(24, 24, 16, 16, (70, 60, 48, 255))
    img.draw_rect(24, 24, 16, 16, (50, 52, 56, 255))
    _canopy(img, 32, 30, 17, 932)
    return img


def lid_sidewalk_planter() -> Image:
    """Avenue sidewalk with a raised flower planter."""
    img = _noise((156, 152, 144, 255), 5, 941)
    for k in (0, 32):
        img.fill_rect(0, k, 64, 1, (118, 114, 106, 255))
    img.fill_rect(14, 18, 36, 28, (120, 116, 110, 255))
    img.fill_rect(16, 20, 32, 24, (80, 62, 44, 255))
    cols = [(220, 40, 60, 255), (250, 200, 40, 255), (240, 240, 230, 255), (170, 70, 200, 255)]
    for i in range(90):
        x, y = 16 + _h(i, 1, 942) % 32, 20 + _h(i, 2, 942) % 24
        img.put(x, y, cols[i % 4] if i % 3 else (60, 130, 50, 255))
    img.fill_rect(16, 44, 34, 2, (90, 88, 84, 255))
    return img


# ---------------------------------------------------------------------------
# Lids: roofs
# ---------------------------------------------------------------------------


def _roof_border(img: Image, outer: Color, inner: Color) -> None:
    img.draw_rect(0, 0, 64, 64, outer)
    img.draw_rect(1, 1, 62, 62, inner)


def lid_helipad() -> Image:
    img = _noise((96, 98, 100, 255), 4, 951)
    _roof_border(img, (160, 160, 156, 255), (120, 120, 118, 255))
    img.fill_circle(32, 32, 26, (232, 196, 40, 255))
    img.fill_circle(32, 32, 23, (70, 72, 76, 255))
    draw_text(img, "H", 32, 18, 4, 4, (246, 246, 242, 255), center=True)
    for a in range(0, 360, 45):
        t = math.radians(a)
        img.fill_circle(32 + math.cos(t) * 29, 32 + math.sin(t) * 29, 1.5, (120, 220, 120, 255))
    return img


def lid_roof_watertank() -> Image:
    """Tar & gravel roof with a timber water tank on a steel stand."""
    img = _noise((72, 68, 66, 255), 9, 961)
    _roof_border(img, (132, 64, 50, 255), (112, 54, 42, 255))
    img.fill_circle(42, 42, 14, (20, 18, 18, 110), blend=True)
    for (lx, ly) in ((28, 28), (44, 28), (28, 44), (44, 44)):
        img.fill_rect(lx - 1, ly - 1, 3, 3, (40, 40, 44, 255))
    img.fill_circle(36, 36, 13, (120, 82, 48, 255))
    for k in range(16):  # conical roof boards
        a = k * math.pi / 8
        img.draw_line(36, 36, int(36 + math.cos(a) * 12), int(36 + math.sin(a) * 12), (96, 64, 38, 255))
    for a in range(0, 360, 3):
        t = math.radians(a)
        img.put(int(36 + math.cos(t) * 13), int(36 + math.sin(t) * 13), (60, 60, 64, 255))  # iron hoop
    img.fill_circle(34, 34, 3, (152, 110, 70, 255))
    img.fill_rect(10, 10, 10, 8, (92, 94, 98, 255))
    return img


def lid_roof_hvac_dark() -> Image:
    img = _noise((58, 60, 64, 255), 5, 971)
    _roof_border(img, (110, 112, 116, 255), (40, 42, 46, 255))
    for (x, y, w, h) in ((8, 8, 22, 14), (36, 8, 20, 20), (8, 34, 18, 22)):
        img.fill_rect(x + 2, y + 2, w, h, (20, 20, 22, 140), blend=True)
        img.fill_rect(x, y, w, h, (150, 154, 160, 255))
        img.draw_rect(x, y, w, h, (90, 94, 100, 255))
        img.fill_circle(x + w // 2, y + h // 2, min(w, h) // 2 - 2, (44, 48, 54, 255))
        img.draw_line(x + w // 2 - 3, y + h // 2, x + w // 2 + 3, y + h // 2, (110, 114, 120, 255))
    img.fill_rect(32, 40, 26, 3, (120, 124, 130, 255))
    img.fill_rect(56, 30, 3, 13, (120, 124, 130, 255))
    return img


def lid_roof_antenna() -> Image:
    """Black tower roof with a broadcast mast, its long shadow and a red beacon."""
    img = _noise((30, 30, 32, 255), 3, 981)
    _roof_border(img, (70, 70, 72, 255), (20, 20, 22, 255))
    img.draw_line(32, 32, 62, 62, (8, 8, 8, 200), thickness=3, blend=True)
    img.fill_circle(32, 32, 7, (224, 224, 220, 255))
    img.fill_circle(32, 32, 5, (200, 40, 36, 255))
    img.fill_circle(32, 32, 3, (230, 230, 226, 255))
    img.fill_circle(32, 32, 1.5, (255, 70, 60, 255))
    for x in (6, 52):
        img.fill_rect(x, 6, 6, 52, (44, 44, 46, 255))  # window-washer rails
    return img


def lid_roof_white() -> Image:
    img = _noise((198, 200, 198, 255), 4, 991)
    _roof_border(img, (150, 150, 148, 255), (176, 178, 176, 255))
    for x in range(16, 64, 16):
        img.fill_rect(x, 2, 1, 60, (176, 178, 176, 255))
    for (x, y) in ((10, 12), (40, 20), (26, 46), (52, 50)):
        img.fill_rect(x, y, 5, 5, (90, 92, 96, 255))
        img.fill_rect(x + 1, y + 1, 3, 3, (60, 62, 66, 255))
    img.fill_circle(32, 32, 2, (120, 122, 126, 255))
    return img


def lid_roof_sawtooth() -> Image:
    """North-light sawtooth factory roof (rotate for east-west ridges)."""
    img = Image(64, 64)
    for y in range(64):
        k = y % 16
        if k < 5:
            c = (90, 130, 150, 255) if (y + k) % 3 else (130, 170, 186, 255)
        else:
            t = (k - 5) / 11
            c = lerp_color((66, 62, 60, 255), (104, 98, 92, 255), t)
        img.fill_rect(0, y, 64, 1, c)
        if k == 4:
            img.fill_rect(0, y, 64, 1, (40, 40, 42, 255))
    for x in range(0, 64, 8):
        for y in range(0, 64, 16):
            img.fill_rect(x, y, 1, 5, (60, 64, 70, 255))
    return img


def lid_roof_copper() -> Image:
    img = _noise((92, 150, 126, 255), 7, 1001)
    for x in range(0, 64, 6):
        img.fill_rect(x, 0, 1, 64, (64, 112, 94, 255))
        img.fill_rect(x + 1, 0, 1, 64, (120, 176, 150, 255))
    for i in range(20):
        x, y = _h(i, 1, 1002) % 64, _h(i, 2, 1002) % 56
        img.fill_rect(x, y, 1, 8, (70, 126, 104, 255))
    _roof_border(img, (150, 146, 132, 255), (120, 116, 104, 255))
    return img


def lid_roof_slate() -> Image:
    img = Image(64, 64)
    for y in range(64):
        row = y // 6
        for x in range(64):
            shingle = (x + (row % 2) * 4) // 8
            d = (_h(shingle, row, 1011) % 14) - 7
            c = rgb(70 + d, 74 + d, 84 + d)
            if y % 6 == 5 or (x + (row % 2) * 4) % 8 == 0:
                c = rgb(44, 46, 54)
            img.put(x, y, c)
    img.fill_rect(44, 10, 8, 12, (130, 60, 46, 255))  # chimney
    img.fill_rect(45, 11, 6, 4, (40, 30, 30, 255))
    return img


def _dome(glass: bool) -> Image:
    def px(r: float, a: float, x: int, y: int) -> Color:
        if r > 60:
            c = (176, 170, 156, 255) if glass else (90, 92, 96, 255)
            return c
        if r > 57:
            return (130, 124, 110, 255) if glass else (70, 110, 92, 255)
        light = 0.65 + 0.35 * math.cos(a - math.pi / 4) * (r / 57)
        rib = (a * 12 / math.pi) % 1.0 < 0.08
        ring = (r % 10) < 1.0
        if glass:
            base = (110, 170, 170) if int(r / 10) % 2 else (220, 190, 110)
            if rib or ring:
                return rgb(70, 64, 52)
            return rgb(base[0] * light, base[1] * light, base[2] * light)
        if rib:
            return rgb(56 * light, 96 * light, 80 * light)
        return rgb(96 * light + 20, 160 * light, 132 * light)
    img = _quarter(px)
    if not glass:
        img.fill_circle(63, 63, 6, (200, 196, 184, 255))  # oculus / observatory slit cap
    return img


def lid_dome_copper() -> Image:
    return _dome(False)


def lid_dome_glass() -> Image:
    return _dome(True)


def lid_roof_glass_atrium() -> Image:
    img = Image(64, 64)
    for y in range(64):
        for x in range(64):
            t = ((x + y) % 64) / 64
            img.put(x, y, lerp_color((150, 186, 206, 255), (210, 230, 240, 255), 0.5 - abs(t - 0.5)))
    for k in range(0, 64, 8):
        img.fill_rect(k, 0, 1, 64, (238, 238, 236, 255))
        img.fill_rect(0, k, 64, 1, (238, 238, 236, 255))
    img.fill_rect(30, 0, 4, 64, (210, 108, 96, 255))
    return img


def lid_roof_pagoda() -> Image:
    img = Image(64, 64)
    for y in range(64):
        row = y // 4
        for x in range(64):
            k = (x + (row % 2) * 3) % 6
            c = (44, 138, 90, 255) if k < 4 else (30, 100, 66, 255)
            if k == 0:
                c = (62, 164, 112, 255)
            if y % 4 == 3:
                c = (22, 74, 50, 255)
            img.put(x, y, c)
    img.fill_rect(27, 0, 10, 64, (176, 26, 30, 255))  # ridge beam
    img.fill_rect(27, 0, 2, 64, (240, 96, 84, 255))
    img.fill_rect(35, 0, 2, 64, (104, 12, 18, 255))
    for y in (6, 30, 54):
        img.fill_rect(26, y, 12, 5, (232, 182, 52, 255))
        img.fill_rect(26, y + 4, 12, 1, (150, 110, 30, 255))
    img.draw_rect(0, 0, 64, 64, (176, 26, 30, 255))
    img.draw_rect(1, 1, 62, 62, (104, 12, 18, 255))
    return img


def lid_roof_corncob() -> Image:
    """Quarter of a round corncob tower top with scalloped balcony petals."""
    def px(r: float, a: float, x: int, y: int) -> Color:
        if r > 62:
            return (58, 62, 70, 255)
        petal = abs(((a * 16 / math.pi) % 2.0) - 1.0)
        edge = 54 + petal * 7
        if r > edge + 1:
            return (58, 62, 70, 255)  # drop to the street far below
        if r > edge:
            return (96, 98, 104, 255)  # balcony rail
        if r > edge - 4:
            return (232, 230, 222, 255) if r > edge - 2 else (190, 188, 180, 255)
        if r > 38:
            return (44, 48, 56, 255) if r % 5 < 1 else (172, 172, 168, 255)
        if r > 18:
            k = 0.9 + 0.1 * math.cos(a * 16)
            return rgb(200 * k, 198 * k, 190 * k)
        return (128, 132, 138, 255) if (x // 4 + y // 4) % 2 else (106, 110, 116, 255)
    return _quarter(px)


def lid_stadium_seats() -> Image:
    """Grandstand seating rows, lower rows to the south (rotate to face the field)."""
    img = Image(64, 64)
    for y in range(64):
        t = y / 63
        seat = lerp_color((26, 54, 124, 255), (58, 102, 188, 255), t)
        phase = y % 4
        if phase == 0:
            c = (140, 140, 144, 255)  # concrete riser
        elif phase == 3:
            c = _shade(seat, 0.7)
        else:
            c = seat
        img.fill_rect(0, y, 64, 1, c)
    for x in range(0, 64, 8):  # seat dividers
        for y in range(0, 64, 4):
            img.fill_rect(x, y + 1, 1, 2, _shade((26, 54, 124, 255), 0.6))
    for x in (0, 31, 32, 63):  # aisles
        img.fill_rect(x, 0, 1, 64, (186, 186, 182, 255))
    for i in range(90):
        x, y = _h(i, 3, 1021) % 64, (_h(i, 4, 1021) % 16) * 4
        img.fill_rect(x, y + 1, 2, 1, [(232, 204, 176, 255), (206, 44, 44, 255), (244, 244, 244, 255)][i % 3])
    return img


def lid_ballfield_grass() -> Image:
    img = Image(64, 64)
    for y in range(64):
        for x in range(64):
            light = ((x // 16) + (y // 16)) % 2 == 0
            d = _h(x, y, 1031) % 5
            img.put(x, y, rgb(64 + d, 140 + d, 56) if light else rgb(50 + d, 118 + d, 44))
    return img


def lid_infield() -> Image:
    """Quarter of a ball diamond (mound at bottom-right, bases at the edges)."""
    def px(r: float, a: float, x: int, y: int) -> Color:
        dx, dy = 64 - (x + 0.5), 64 - (y + 0.5)
        man = dx + dy
        d = _h(x, y, 1041) % 6
        dirt = rgb(176 + d, 120 + d, 78 + d)
        grass = rgb(56 + d, 128 + d, 50) if ((x // 8 + y // 8) % 2) else rgb(48 + d, 112 + d, 44)
        if r < 7:
            return dirt
        if man < 50:
            return grass
        if man < 53:
            return rgb(198 + d, 150 + d, 106 + d)  # worn base path
        if r < 78:
            return dirt
        return grass
    img = _quarter(px)
    img.fill_rect(9, 60, 6, 4, (250, 250, 246, 255))  # bases straddle the tile edges
    img.fill_rect(60, 9, 4, 6, (250, 250, 246, 255))
    img.fill_rect(61, 61, 3, 3, (250, 250, 246, 255))  # pitching rubber
    return img


def lid_plaza_granite() -> Image:
    img = Image(64, 64)
    for y in range(64):
        row = y // 8
        for x in range(64):
            slab = (x + (row % 2) * 8) // 16
            d = (_h(slab, row, 1051) % 12) - 6
            n = (_h(x, y, 1052) % 5) - 2
            c = rgb(164 + d + n, 162 + d + n, 156 + d + n)
            if y % 8 == 0 or (x + (row % 2) * 8) % 16 == 0:
                c = rgb(126, 124, 120)
            img.put(x, y, c)
    return img


def lid_plaza_picasso() -> Image:
    """Granite civic plaza with the rust-brown steel sculpture seen from above."""
    img = lid_plaza_granite()
    img.fill_poly([(30, 34), (62, 56), (56, 62), (26, 44)], (30, 30, 30, 120), blend=True)  # cast shadow
    img.fill_ellipse(36, 38, 8, 15, (30, 30, 30, 90), blend=True)
    dark = (96, 52, 30, 255)
    rust = (140, 78, 44, 255)
    lit = (184, 112, 64, 255)
    img.fill_poly([(22, 22), (6, 10), (10, 30), (24, 36)], dark)      # left plate
    img.fill_poly([(22, 22), (8, 11), (12, 24), (23, 28)], rust)
    img.fill_poly([(38, 22), (54, 10), (50, 30), (36, 36)], dark)     # right plate
    img.fill_poly([(38, 22), (52, 11), (48, 24), (37, 28)], rust)
    img.fill_ellipse(30, 28, 7, 17, dark)                              # central head
    img.fill_ellipse(29, 26, 5.5, 14, rust)
    img.fill_ellipse(28, 22, 3, 8, lit)
    img.fill_rect(27, 38, 6, 12, dark)                                 # the long nose
    img.fill_rect(27, 38, 3, 12, rust)
    for k in range(5):
        img.draw_line(24, 22 + k * 3, 36, 22 + k * 3, (82, 44, 26, 255))  # slotted eye bars
    img.fill_circle(24, 25, 2, (30, 22, 18, 255))
    img.fill_circle(36, 25, 2, (30, 22, 18, 255))
    return img


def lid_plaza_flamingo() -> Image:
    """Granite federal plaza with the vermilion stabile's arching legs."""
    img = lid_plaza_granite()
    red = (216, 48, 34, 255)
    redhi = (250, 112, 86, 255)
    redlo = (140, 24, 20, 255)
    legs = ((10, 10, 34, 22), (34, 22, 54, 10), (34, 22, 28, 54), (22, 40, 46, 48))
    for (x0, y0, x1, y1) in legs:  # soft cast shadows
        img.draw_line(x0 + 6, y0 + 6, x1 + 6, y1 + 6, (30, 30, 30, 90), thickness=5, blend=True)
    for (x0, y0, x1, y1) in legs:
        img.draw_line(x0, y0, x1, y1, redlo, thickness=6)
        img.draw_line(x0, y0, x1, y1, red, thickness=4)
        img.draw_line(x0 - 1, y0 - 1, x1 - 1, y1 - 1, redhi)
    img.fill_circle(34, 22, 5, redlo)
    img.fill_circle(34, 22, 4, red)
    img.fill_circle(33, 21, 2, redhi)
    return img


def lid_stage_shell() -> Image:
    """Quarter of an open-air band shell canopy (white segmented arcs)."""
    def px(r: float, a: float, x: int, y: int) -> Color:
        if r > 60:
            return (70, 124, 50, 255) if (_h(x, y, 1061) % 7) else (60, 110, 44, 255)
        band = int(r / 8)
        light = 0.75 + 0.25 * (band % 2)
        return rgb(236 * light, 234 * light, 226 * light)
    return _quarter(px)


# ---------------------------------------------------------------------------
# Animation frames (aux bank)
# ---------------------------------------------------------------------------


def aux_theatre_marquee(phase: int) -> Image:
    return _theatre_marquee(phase)


def aux_fountain_center(phase: int) -> Image:
    return _fountain(1, 1, phase)


GARAGE_DOOR_FRAMES = 8


def aux_garage_door(frame: int) -> Image:
    """The Gold Coast garage's roller door: frame 0 shut, the last frame fully raised."""
    img = _bricks((150, 142, 134, 255), (112, 104, 96, 255), 1401, amp=4)
    img.fill_rect(0, 3, 64, 14, (36, 44, 70, 255))
    img.fill_rect(0, 3, 64, 1, (110, 130, 190, 255))
    img.fill_rect(0, 16, 64, 1, (16, 20, 36, 255))
    _sign(img, "PARKING", 32, 7, (255, 230, 120, 255), outline=(10, 12, 24, 255))
    top, height = 22, 38
    img.fill_rect(4, top - 2, 56, height + 2, (30, 30, 36, 255))            # door frame
    img.fill_rect(6, top, 52, height, (14, 14, 18, 255))                    # the dark inside
    raised = round(height * frame / (GARAGE_DOOR_FRAMES - 1))
    for y in range(top + raised, top + height):                             # slats still down
        t = (y - top) / height
        c = lerp_color((176, 180, 188, 255), (112, 116, 126, 255), t)
        img.fill_rect(6, y, 52, 1, c if (y - top) % 4 else _shade(c, 0.7))
    if raised:
        img.fill_rect(6, top, 52, 3, (70, 72, 80, 255))                     # the rolled-up drum
    img.fill_rect(0, 59, 64, 5, (92, 88, 82, 255))
    img.fill_rect(0, 59, 64, 1, (136, 132, 124, 255))
    return img


# ---------------------------------------------------------------------------
# Spec lists (appended after the original tiles so their indices never move)
# ---------------------------------------------------------------------------


def landmark_side_specs() -> list[tuple[str, Image, bool]]:
    return [
        ("side_sears_black.png", side_sears_black(), False),
        ("side_sears_crown.png", side_sears_crown(), False),
        ("side_hancock_xbrace.png", side_hancock_xbrace(), False),
        ("side_amoco_marble.png", side_amoco_marble(), False),
        ("side_wrigley_terracotta.png", side_wrigley_terracotta(), False),
        ("side_wrigley_clock.png", side_wrigley_clock(), False),
        ("side_tribune_gothic.png", side_tribune_gothic(), False),
        ("side_water_tower.png", side_water_tower(), False),
        ("side_water_tower_base.png", side_water_tower_base(), False),
        ("side_theatre_marquee.png", side_theatre_marquee(), False),
        ("side_theatre_sign.png", side_theatre_sign(), False),
        ("side_marina_corncob.png", side_marina_corncob(), False),
        ("side_parking_garage.png", side_parking_garage(), False),
        ("side_colonnade_marble.png", side_colonnade_marble(), False),
        ("side_beaux_arts.png", side_beaux_arts(), False),
        ("side_glass_green.png", side_glass_green(), False),
        ("side_glass_blue.png", side_glass_blue(), False),
        ("side_mies_steel.png", side_mies_steel(), False),
        ("side_cbot_deco.png", side_cbot_deco(), False),
        ("side_dept_store.png", side_dept_store(), False),
        ("side_dept_store_clock.png", side_dept_store_clock(), False),
        ("side_chicago_window.png", side_chicago_window(), False),
        ("side_ivy_wall.png", side_ivy_wall(), False),
        ("side_ballpark_marquee.png", side_ballpark_marquee(), False),
        ("side_ballpark_concrete.png", side_ballpark_concrete(), False),
        ("side_arena_brick.png", side_arena_brick(), False),
        ("side_stadium_old.png", side_stadium_old(), False),
        ("side_greystone.png", side_greystone(), False),
        ("side_warehouse_loft.png", side_warehouse_loft(), False),
        ("side_loading_dock.png", side_loading_dock(), False),
        ("side_mural.png", side_mural(), False),
        ("side_storefront_hotdog.png", side_storefront_hotdog(), False),
        ("side_storefront_pizza.png", side_storefront_pizza(), False),
        ("side_storefront_pawn.png", side_storefront_pawn(), False),
        ("side_storefront_taqueria.png", side_storefront_taqueria(), False),
        ("side_storefront_chinatown.png", side_storefront_chinatown(), False),
        ("side_storefront_records.png", side_storefront_records(), False),
        ("side_storefront_liquor.png", side_storefront_liquor(), False),
        ("side_firehouse.png", side_firehouse(), False),
        ("side_hospital.png", side_hospital(), False),
        ("side_highrise_concrete.png", side_highrise_concrete(), False),
        ("side_greenhouse.png", side_greenhouse(), False),
        ("side_thompson_glass.png", side_thompson_glass(), False),
        ("side_corten.png", side_corten(), False),
        ("side_carbide.png", side_carbide(), False),
        ("side_spray_shop.png", side_spray_shop(), False),
        ("side_bomb_shop.png", side_bomb_shop(), False),
        ("side_container_red.png", side_container_red(), False),
        ("side_container_blue.png", side_container_blue(), False),
        ("side_container_green.png", side_container_green(), False),
    ]


def landmark_lid_specs() -> list[tuple[str, Image, bool]]:
    return [
        ("lid_grass.png", lid_grass(), False),
        ("lid_grass_trees.png", lid_grass_trees(), False),
        ("lid_tree_canopy.png", lid_tree_canopy(), False),
        ("lid_park_path.png", lid_park_path(), False),
        ("lid_fountain_corner.png", lid_fountain_corner(), False),
        ("lid_fountain_edge_n.png", lid_fountain_edge_n(), False),
        ("lid_fountain_edge_w.png", lid_fountain_edge_w(), False),
        ("lid_fountain_center.png", lid_fountain_center(), False),
        ("lid_flowerbed.png", lid_flowerbed(), False),
        ("lid_beach_sand.png", lid_beach_sand(), False),
        ("lid_beach_umbrellas.png", lid_beach_umbrellas(), False),
        ("lid_beach_surf.png", lid_beach_surf(), False),
        ("lid_rail_tracks.png", lid_rail_tracks(), False),
        ("lid_parking_lot.png", lid_parking_lot(), False),
        ("lid_runway.png", lid_runway(), False),
        ("lid_runway_threshold.png", lid_runway_threshold(), False),
        ("lid_market_stalls.png", lid_market_stalls(), False),
        ("lid_basketball_court.png", lid_basketball_court(), False),
        ("lid_boardwalk.png", lid_boardwalk(), False),
        ("lid_vacant_lot.png", lid_vacant_lot(), False),
        ("lid_sidewalk_tree.png", lid_sidewalk_tree(), False),
        ("lid_sidewalk_planter.png", lid_sidewalk_planter(), False),
        ("lid_helipad.png", lid_helipad(), False),
        ("lid_roof_watertank.png", lid_roof_watertank(), False),
        ("lid_roof_hvac_dark.png", lid_roof_hvac_dark(), False),
        ("lid_roof_antenna.png", lid_roof_antenna(), False),
        ("lid_roof_white.png", lid_roof_white(), False),
        ("lid_roof_sawtooth.png", lid_roof_sawtooth(), False),
        ("lid_roof_copper.png", lid_roof_copper(), False),
        ("lid_roof_slate.png", lid_roof_slate(), False),
        ("lid_dome_copper.png", lid_dome_copper(), False),
        ("lid_dome_glass.png", lid_dome_glass(), False),
        ("lid_roof_glass_atrium.png", lid_roof_glass_atrium(), False),
        ("lid_roof_pagoda.png", lid_roof_pagoda(), False),
        ("lid_roof_corncob.png", lid_roof_corncob(), False),
        ("lid_stadium_seats.png", lid_stadium_seats(), False),
        ("lid_ballfield_grass.png", lid_ballfield_grass(), False),
        ("lid_infield.png", lid_infield(), False),
        ("lid_plaza_granite.png", lid_plaza_granite(), False),
        ("lid_plaza_picasso.png", lid_plaza_picasso(), False),
        ("lid_plaza_flamingo.png", lid_plaza_flamingo(), False),
        ("lid_stage_shell.png", lid_stage_shell(), False),
        ("lid_pavement_cracked.png", lid_pavement_cracked(), False),
        ("lid_pavement_brick_herringbone.png", lid_pavement_brick_herringbone(), False),
        ("lid_kerb_gutter.png", lid_kerb_gutter(), False),
        ("lid_manhole.png", lid_manhole(), False),
        ("lid_storm_grate.png", lid_storm_grate(), False),
        ("lid_cellar_hatch.png", lid_cellar_hatch(), False),
        ("lid_hydrant.png", lid_hydrant(), False),
        ("lid_pavement_leaves.png", lid_pavement_leaves(), False),
        ("lid_pavement_bench.png", lid_pavement_bench(), False),
        ("lid_brick_street.png", lid_brick_street(), False),
        ("lid_alley_puddles.png", lid_alley_puddles(), False),
        ("lid_pavement_shadow_n.png", lid_pavement_shadow_n(), False),
        ("lid_pavement_newsstand.png", lid_pavement_newsstand(), False),
        ("lid_respray_bay.png", lid_respray_bay(), False),
        ("lid_bomb_bay.png", lid_bomb_bay(), False),
        ("lid_export_bay.png", lid_export_bay(), False),
        ("lid_quay.png", lid_quay(), False),
        ("lid_roof_container_red.png", lid_roof_container_red(), False),
        ("lid_roof_container_blue.png", lid_roof_container_blue(), False),
        ("lid_roof_container_green.png", lid_roof_container_green(), False),
    ]


def landmark_aux_specs() -> list[tuple[str, Image, bool]]:
    return [
        ("aux_theatre_marquee_1.png", aux_theatre_marquee(1), False),
        ("aux_theatre_marquee_2.png", aux_theatre_marquee(2), False),
        ("aux_fountain_center_1.png", aux_fountain_center(1), False),
        ("aux_fountain_center_2.png", aux_fountain_center(2), False),
    ] + [(f"aux_garage_door_{k + 1}.png", aux_garage_door(k), False) for k in range(GARAGE_DOOR_FRAMES)]


# (animation name, bank, tile file, speed, aux frame files)
LANDMARK_ANIMATIONS = [
    ("theatre_marquee", "side", "side_theatre_marquee.png", 4,
     ["aux_theatre_marquee_1.png", "aux_theatre_marquee_2.png"]),
    ("fountain_spray", "lid", "lid_fountain_center.png", 6,
     ["aux_fountain_center_1.png", "aux_fountain_center_2.png"]),
]


# ---------------------------------------------------------------------------
# Street-level dressing: pavements, kerbs and the clutter around buildings
# ---------------------------------------------------------------------------


def _pavement(seed: int, base: Color = (168, 166, 158, 255)) -> Image:
    """Poured concrete in 32px slabs with tooled joints, speckle and stains."""
    img = Image(64, 64)
    for y in range(64):
        for x in range(64):
            slab = _h(x // 32, y // 32, seed) % 10 - 5
            n = _h(x, y, seed + 1) % 7 - 3
            v = slab + n
            img.put(x, y, rgb(base[0] + v, base[1] + v, base[2] + v))
    for k in (0, 32):
        img.fill_rect(k, 0, 1, 64, (118, 116, 110, 255))
        img.fill_rect(k + 1, 0, 1, 64, (190, 188, 180, 255))
        img.fill_rect(0, k, 64, 1, (118, 116, 110, 255))
        img.fill_rect(0, k + 1, 64, 1, (190, 188, 180, 255))
    return img


def _stain(img: Image, cx: int, cy: int, r: int, c: Color) -> None:
    for ox in (-64, 0, 64):
        for oy in (-64, 0, 64):
            img.fill_circle(cx + ox, cy + oy, r, c, blend=True)


def lid_pavement_cracked() -> Image:
    """Weathered slabs with hairline cracks, gum spots and an oil stain."""
    img = _pavement(1101)
    _stain(img, 44, 18, 7, (60, 56, 52, 60))
    crack = (96, 94, 88, 255)
    pts = [(6, 4), (11, 12), (9, 19), (16, 27), (14, 31)]
    for a, b in zip(pts, pts[1:]):
        img.draw_line(a[0], a[1], b[0], b[1], crack)
    for a, b in (((40, 40), (46, 47)), ((46, 47), (45, 55)), ((46, 47), (53, 50))):
        img.draw_line(a[0], a[1], b[0], b[1], crack)
    for i in range(14):
        img.put(_h(i, 1, 1102) % 64, _h(i, 2, 1102) % 64, (98, 92, 88, 255))
    return img


def lid_pavement_brick_herringbone() -> Image:
    """Red brick pavers laid in herringbone (plaza fronts and old shopping streets)."""
    img = Image(64, 64)
    for y in range(64):
        for x in range(64):
            img.put(x, y, (84, 62, 54, 255))
    for cell in range(16):  # 16px cells, alternating horizontal/vertical pairs of bricks
        cx, cy = (cell % 4) * 16, (cell // 4) * 16
        horiz = (cell % 4 + cell // 4) % 2 == 0
        for i in range(4):
            tone = _h(cell, i, 1111) % 24
            c = (150 + tone, 70 + tone // 2, 54 + tone // 3, 255)
            if horiz:
                img.fill_rect(cx, cy + i * 4, 15, 3, c)
                img.fill_rect(cx, cy + i * 4, 15, 1, _shade(c, 1.15))
            else:
                img.fill_rect(cx + i * 4, cy, 3, 15, c)
                img.fill_rect(cx + i * 4, cy, 1, 15, _shade(c, 1.15))
    return img


def lid_kerb_gutter() -> Image:
    """Pavement meeting the road: concrete kerb, gutter strip with leaves (road to the south)."""
    img = _pavement(1121)
    img.fill_rect(0, 40, 64, 4, (206, 204, 196, 255))   # kerb top
    img.fill_rect(0, 44, 64, 3, (120, 118, 112, 255))   # kerb face in shadow
    img.fill_rect(0, 47, 64, 5, (92, 92, 94, 255))      # gutter pan
    img.fill_rect(0, 47, 64, 1, (60, 60, 62, 255))
    img.fill_rect(0, 52, 64, 12, (58, 58, 62, 255))     # asphalt
    for i in range(18):
        x, y = _h(i, 1, 1122) % 64, 47 + _h(i, 2, 1122) % 4
        img.put(x, y, [(130, 100, 40, 255), (140, 60, 36, 255), (70, 90, 40, 255)][i % 3])
    return img


def lid_manhole() -> Image:
    img = _pavement(1131)
    img.fill_circle(33, 33, 14, (40, 40, 42, 255))
    img.fill_circle(32, 32, 13, (74, 72, 70, 255))
    img.fill_circle(32, 32, 10, (60, 58, 56, 255))
    for k in range(-8, 9, 3):
        img.draw_line(24, 32 + k, 40, 32 + k, (96, 94, 90, 255))
        img.draw_line(32 + k, 24, 32 + k, 40, (44, 42, 40, 255))
    img.fill_circle(32, 32, 3, (100, 98, 94, 255))
    img.fill_rect(26, 14, 12, 3, (90, 88, 84, 255))
    return img


def lid_storm_grate() -> Image:
    img = _pavement(1141)
    img.fill_rect(8, 20, 48, 24, (30, 30, 32, 255))
    img.fill_rect(10, 22, 44, 20, (10, 10, 12, 255))
    for x in range(12, 54, 4):
        img.fill_rect(x, 22, 2, 20, (88, 86, 82, 255))
    img.fill_rect(8, 20, 48, 1, (130, 128, 122, 255))
    return img


def lid_cellar_hatch() -> Image:
    """Chicago sidewalk coal-hole hatch: steel double doors with a diamond tread plate."""
    img = _pavement(1151)
    img.fill_rect(6, 12, 52, 40, (36, 36, 40, 255))
    for x0 in (8, 33):
        img.fill_rect(x0, 14, 23, 36, (92, 94, 100, 255))
        for y in range(16, 48, 4):
            for x in range(x0 + 2, x0 + 21, 4):
                o = 2 if (y // 4) % 2 else 0
                img.put(x + o, y, (150, 152, 158, 255))
                img.put(x + o + 1, y + 1, (60, 62, 68, 255))
        img.fill_rect(x0, 14, 23, 1, (150, 152, 158, 255))
    img.fill_rect(30, 28, 4, 8, (140, 110, 50, 255))   # padlock hasp
    return img


def lid_hydrant() -> Image:
    img = _pavement(1161)
    img.fill_circle(36, 36, 9, (30, 30, 30, 70), blend=True)  # shadow
    img.fill_circle(32, 32, 8, (150, 24, 24, 255))
    img.fill_circle(32, 32, 6, (206, 38, 34, 255))
    img.fill_circle(30, 30, 3, (240, 110, 90, 255))
    img.fill_rect(22, 30, 20, 4, (176, 28, 28, 255))   # side nozzles
    img.fill_rect(21, 29, 3, 6, (230, 200, 60, 255))
    img.fill_rect(40, 29, 3, 6, (230, 200, 60, 255))
    img.fill_circle(32, 32, 2, (230, 200, 60, 255))
    return img


def lid_pavement_leaves() -> Image:
    """Autumn leaves drifting over the slabs, piled against the lower edge."""
    img = _pavement(1171)
    cols = [(196, 120, 36, 255), (170, 54, 30, 255), (214, 170, 50, 255), (120, 84, 40, 255)]
    for i in range(70):
        x = _h(i, 1, 1172) % 64
        y = int((_h(i, 2, 1172) % 100) ** 0.5 * 6.4)
        y = 63 - y if i % 3 else _h(i, 3, 1172) % 64
        c = cols[_h(i, 4, 1172) % 4]
        img.fill_rect(x, y, 2, 2, c)
        img.put(x + 1, y + 1, _shade(c, 0.7))
    return img


def lid_pavement_bench() -> Image:
    """Wooden slat bench and a litter bin on the pavement, seen from above."""
    img = _pavement(1181)
    img.fill_rect(13, 18, 40, 14, (30, 30, 30, 70), blend=True)
    for k in range(5):
        img.fill_rect(8, 14 + k * 3, 40, 2, (150 + k * 4, 100, 58, 255))
        img.fill_rect(8, 14 + k * 3, 40, 1, (190, 140, 84, 255))
    img.fill_rect(8, 12, 3, 17, (40, 40, 44, 255))
    img.fill_rect(45, 12, 3, 17, (40, 40, 44, 255))
    img.fill_circle(52, 48, 6, (30, 30, 30, 70), blend=True)
    img.fill_circle(50, 46, 5, (34, 74, 52, 255))
    img.fill_circle(50, 46, 3, (14, 20, 16, 255))
    return img


def lid_brick_street() -> Image:
    """Old granite-and-brick paved street, worn dark with tram scars."""
    img = Image(64, 64, (60, 56, 54, 255))
    for row in range(8):
        off = 4 if row % 2 else 0
        for col in range(-1, 9):
            x, y = col * 8 + off, row * 8
            t = _h(col, row, 1191) % 30
            c = (104 + t, 98 + t, 92 + t, 255)
            img.fill_rect(x + 1, y + 1, 7, 7, c)
            img.fill_rect(x + 1, y + 1, 7, 1, _shade(c, 1.18))
    img.fill_rect(20, 0, 2, 64, (70, 68, 66, 120), blend=True)  # worn wheel ruts
    img.fill_rect(42, 0, 2, 64, (70, 68, 66, 120), blend=True)
    return img


def lid_alley_puddles() -> Image:
    """Wet alley asphalt with oily puddles reflecting neon."""
    img = _noise((54, 54, 58, 255), 5, 1201)
    for (cx, cy, rx, ry) in ((16, 20, 11, 5), (44, 44, 13, 6), (50, 12, 6, 3)):
        img.fill_ellipse(cx, cy, rx, ry, (28, 34, 48, 255))
        img.fill_ellipse(cx - 1, cy - 1, rx - 2, max(1, ry - 2), (44, 62, 92, 255))
        img.fill_ellipse(cx - rx // 3, cy - 1, max(1, rx // 4), 1, (210, 80, 120, 255))
        img.fill_ellipse(cx + rx // 4, cy, max(1, rx // 5), 1, (70, 210, 220, 255))
    return img


def lid_pavement_shadow_n() -> Image:
    """Pavement in the shade of a tall building to the north."""
    img = _pavement(1211)
    for y in range(26):
        a = int(120 * (1 - y / 26))
        img.fill_rect(0, y, 64, 1, (12, 16, 30, a), blend=True)
    return img


def lid_pavement_newsstand() -> Image:
    """Kiosk roof with striped awning, newsbox and papers on the pavement."""
    img = _pavement(1221)
    img.fill_rect(20, 20, 30, 26, (30, 30, 30, 70), blend=True)
    for x in range(14, 44):
        img.fill_rect(x, 14, 1, 26, (190, 40, 40, 255) if (x // 4) % 2 else (240, 236, 224, 255))
    img.fill_rect(14, 14, 30, 1, (250, 120, 100, 255))
    img.fill_rect(14, 39, 30, 1, (110, 24, 24, 255))
    for i in range(4):
        img.fill_rect(14 + i * 7, 44, 6, 5, [(230, 230, 220, 255), (240, 200, 60, 255),
                                              (80, 130, 210, 255), (214, 80, 80, 255)][i])
    return img


# ---------------------------------------------------------------------------
# Service shops & the export dock: respray garages, bomb shops, container yard
# ---------------------------------------------------------------------------


def side_spray_shop() -> Image:
    """Pay-and-spray garage: pink fascia, a spray-can sign and a blue roller door."""
    img = _bricks((176, 168, 156, 255), (136, 128, 118, 255), 1301, amp=4)
    img.fill_rect(0, 3, 64, 16, (226, 60, 132, 255))
    img.fill_rect(0, 3, 64, 1, (255, 150, 200, 255))
    img.fill_rect(0, 18, 64, 1, (120, 20, 70, 255))
    _sign(img, "RESPRAY", 32, 8, (255, 246, 214, 255), outline=(90, 10, 50, 255))
    img.fill_rect(5, 23, 54, 36, (40, 40, 46, 255))              # door frame
    for y in range(25, 58):                                       # roller door slats
        t = (y - 25) / 33.0
        c = lerp_color((70, 150, 220, 255), (36, 86, 150, 255), t)
        img.fill_rect(7, y, 50, 1, c if y % 3 else _shade(c, 0.7))
    img.fill_rect(7, 25, 50, 2, (200, 220, 240, 255))
    for k in range(3):                                            # paint splashes on the wall
        img.fill_circle(60 + k - 1, 30 + k * 10, 1.5, [(250, 220, 40, 255), (60, 200, 90, 255), (240, 60, 60, 255)][k])
    img.fill_rect(0, 59, 64, 5, (98, 94, 88, 255))
    img.fill_rect(0, 59, 64, 1, (140, 136, 128, 255))
    return img


def side_bomb_shop() -> Image:
    """Back-alley bomb shop: black steel front, red name board, a bomb sign."""
    img = _noise((52, 50, 54, 255), 4, 1311)
    for x in range(0, 64, 8):
        img.fill_rect(x, 0, 1, 64, (34, 32, 36, 255))
    img.fill_rect(0, 3, 64, 16, (150, 20, 24, 255))
    img.fill_rect(0, 3, 64, 1, (230, 80, 70, 255))
    img.fill_rect(0, 18, 64, 1, (70, 8, 10, 255))
    _sign(img, "BOMBS", 38, 8, (255, 232, 120, 255), outline=(40, 4, 6, 255))
    img.fill_circle(10, 12, 5, (24, 24, 28, 255))                # the cartoon bomb
    img.fill_circle(9, 11, 2, (90, 90, 98, 255))
    img.fill_rect(9, 5, 3, 2, (60, 60, 66, 255))
    img.draw_line(12, 5, 15, 3, (200, 170, 90, 255))
    img.put(16, 2, (255, 190, 40, 255))
    img.put(15, 2, (255, 120, 30, 255))
    img.fill_rect(8, 23, 48, 36, (28, 28, 32, 255))              # steel shutter
    for y in range(25, 58, 3):
        img.fill_rect(10, y, 44, 1, (92, 94, 100, 255))
    for x in range(8, 56, 4):                                     # hazard chevrons along the foot
        img.fill_poly([(x, 59), (x + 2, 59), (x + 4, 63), (x + 2, 63)], (240, 196, 30, 255))
    img.fill_rect(0, 59, 64, 1, (20, 20, 22, 255))
    return img


def _container(base: Color, seed: int) -> Image:
    img = Image(64, 64, _shade(base, 0.7))
    for x in range(0, 64, 3):                                     # corrugation
        img.fill_rect(x, 0, 1, 64, _shade(base, 1.15))
        img.fill_rect(x + 1, 0, 1, 64, base)
        img.fill_rect(x + 2, 0, 1, 64, _shade(base, 0.78))
    for y in (0, 61):                                             # top and bottom rails
        img.fill_rect(0, y, 64, 3, _shade(base, 0.55))
    img.fill_rect(0, 0, 3, 64, _shade(base, 0.55))
    img.fill_rect(61, 0, 3, 64, _shade(base, 0.55))
    for k in range(0, 56, 20):                                    # rust streaks
        img.fill_rect(8 + k, 6, 1, 8 + _h(k, 1, seed) % 14, (120, 70, 40, 255))
    for x in (12, 51):                                            # door locking bars
        img.fill_rect(x, 6, 2, 52, (170, 170, 172, 255))
        img.fill_rect(x + 1, 6, 1, 52, (96, 96, 100, 255))
    img.fill_rect(24, 28, 16, 6, (240, 236, 224, 255))            # stencilled ID plate
    img.fill_rect(26, 30, 12, 2, _shade(base, 0.5))
    return img


def side_container_red() -> Image:
    return _container((170, 44, 36, 255), 1321)


def side_container_blue() -> Image:
    return _container((38, 86, 158, 255), 1322)


def side_container_green() -> Image:
    return _container((44, 124, 74, 255), 1323)


def lid_respray_bay() -> Image:
    """Paint-booth floor: cream concrete with a blue bay outline and spray splatter."""
    img = _pavement(1331, (210, 204, 188, 255))
    img.draw_rect(6, 6, 52, 52, (40, 110, 200, 255))
    img.draw_rect(7, 7, 50, 50, (40, 110, 200, 255))
    for i in range(34):
        x, y = 8 + _h(i, 1, 1332) % 48, 8 + _h(i, 2, 1332) % 48
        c = [(240, 60, 120, 255), (250, 220, 40, 255), (60, 200, 100, 255), (60, 140, 240, 255)][i % 4]
        img.fill_circle(x, y, 1 + i % 3, c)
    img.fill_rect(30, 8, 4, 48, (250, 250, 250, 255))
    img.fill_poly([(32, 8), (24, 20), (40, 20)], (250, 250, 250, 255))  # drive-in arrow
    return img


def lid_bomb_bay() -> Image:
    """Hazard-striped bay floor with a black bomb stencilled on it."""
    img = Image(64, 64, (58, 58, 62, 255))
    for i in range(-64, 64, 12):
        for k in range(5):
            img.draw_line(i + k, 0, i + 64 + k, 64, (236, 190, 30, 255))
    img.fill_rect(10, 10, 44, 44, (46, 46, 50, 255))
    img.draw_rect(10, 10, 44, 44, (236, 190, 30, 255))
    img.fill_circle(30, 36, 11, (14, 14, 16, 255))
    img.fill_circle(26, 32, 4, (70, 70, 78, 255))
    img.fill_rect(28, 22, 5, 4, (90, 90, 96, 255))
    img.draw_line(32, 22, 40, 14, (200, 170, 90, 255), thickness=2)
    img.fill_circle(41, 13, 3, (255, 150, 40, 255))
    img.fill_circle(41, 13, 1, (255, 240, 160, 255))
    return img


def lid_export_bay() -> Image:
    """Dock export bay: yellow outline, chevrons toward the quay and a crane hook mark."""
    img = _pavement(1341, (150, 150, 146, 255))
    img.draw_rect(4, 4, 56, 56, (240, 196, 30, 255))
    img.draw_rect(5, 5, 54, 54, (240, 196, 30, 255))
    for y in (14, 28, 42):
        img.fill_poly([(32, y), (44, y + 8), (38, y + 8), (32, y + 3), (26, y + 8), (20, y + 8)],
                      (240, 196, 30, 255))
    img.fill_circle(32, 54, 3, (240, 196, 30, 255))
    img.fill_circle(32, 54, 1, (40, 40, 40, 255))
    return img


def lid_quay() -> Image:
    """Dockside: tarred timber planking with iron bollards and a worn edge."""
    img = Image(64, 64)
    for y in range(64):
        for x in range(64):
            plank = y // 8
            d = (_h(plank, 0, 1351) % 20) - 10
            n = (_h(x, y, 1352) % 5) - 2
            img.put(x, y, rgb(96 + d + n, 78 + d + n, 62 + d + n))
    for y in range(0, 64, 8):
        img.fill_rect(0, y, 64, 1, (40, 32, 26, 255))
    for x, y in ((8, 4), (40, 12), (24, 28), (56, 36), (12, 52), (44, 60)):
        img.put(x, y, (50, 50, 54, 255))
    for cx in (16, 48):                                            # bollards
        img.fill_circle(cx + 2, 42, 5, (24, 20, 16, 130), blend=True)
        img.fill_circle(cx, 40, 5, (34, 34, 38, 255))
        img.fill_circle(cx, 40, 3, (84, 86, 92, 255))
        img.fill_circle(cx - 1, 39, 1, (150, 152, 158, 255))
    return img


def _container_roof(base: Color) -> Image:
    img = Image(64, 64, _shade(base, 0.8))
    for y in range(0, 64, 3):
        img.fill_rect(0, y, 64, 1, _shade(base, 1.2))
        img.fill_rect(0, y + 1, 64, 1, base)
        img.fill_rect(0, y + 2, 64, 1, _shade(base, 0.75))
    img.draw_rect(0, 0, 64, 64, _shade(base, 0.5))
    img.draw_rect(1, 1, 62, 62, _shade(base, 0.62))
    return img


def lid_roof_container_red() -> Image:
    return _container_roof((170, 44, 36, 255))


def lid_roof_container_blue() -> Image:
    return _container_roof((38, 86, 158, 255))


def lid_roof_container_green() -> Image:
    return _container_roof((44, 124, 74, 255))
