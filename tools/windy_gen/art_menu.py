"""Original 1993 Chicago Windy City menu art and bitmap font sheet generators."""

from __future__ import annotations

import json
import math
from pathlib import Path

from font_glyphs import GLYPHS_5X7, draw_text, glyph_tight_width, render_7seg_digit, render_glyph
from png_io import Color, Image, clamp8, lerp_color, rgb, write_text_file


def _hash2(x: int, y: int, seed: int = 1993) -> int:
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) & 0xFFFFFFFF


def _draw_chicago_star(img: Image, cx: int, cy: int, r_out: float, r_in: float, col: Color) -> None:
    """Draw a 6-pointed Chicago municipal star."""
    pts: list[tuple[float, float]] = []
    for i in range(12):
        ang = -math.pi / 2 + i * math.pi / 6
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    img.fill_poly(pts, col, blend=True)


def _draw_skyline_base(w: int, h: int) -> Image:
    """Render the static moody 1993 Chicago Loop nighttime skyline (640x168)."""
    img = Image(w, h)
    # Twilight to sodium-vapor horizon gradient
    for y in range(h):
        t = y / (h - 1)
        if t < 0.68:
            c = lerp_color((7, 11, 24, 255), (17, 25, 48, 255), t / 0.68)
        else:
            c = lerp_color((17, 25, 48, 255), (46, 28, 22, 255), (t - 0.68) / 0.32)
        for x in range(w):
            # Subtle ordered dither on gradient bands
            d = ((x & 1) ^ (y & 1)) * 2 - 1
            img.put(x, y, rgb(c[0] + d, c[1] + d, c[2] + d))

    # Stars in upper sky
    for i in range(48):
        sx = _hash2(i, 1, 101) % w
        sy = _hash2(i, 2, 101) % 72
        b = 110 + (_hash2(i, 3, 101) % 110)
        img.put(sx, sy, rgb(b, b + 8, min(255, b + 24)))

    # Sodium-vapor horizon glow haze behind towers
    for y in range(95, 138):
        alpha = int(42 * (1.0 - abs(y - 122) / 28.0))
        if alpha > 0:
            img.fill_rect(0, y, w, 1, (220, 125, 45, alpha), blend=True)

    # Distant background towers
    bg_towers = [
        (12, 74, 34), (48, 56, 28), (82, 82, 32), (124, 44, 42),
        (170, 68, 30), (220, 48, 38), (268, 64, 34), (344, 54, 40),
        (392, 66, 32), (434, 42, 46), (486, 60, 36), (534, 72, 30),
        (572, 52, 38), (612, 76, 28),
    ]
    for idx, (bx, top_y, bw) in enumerate(bg_towers):
        col = (14, 20, 36, 255)
        img.fill_rect(bx, top_y, bw, 136 - top_y, col)
        # Sparse lit windows
        for wy in range(top_y + 4, 126, 4):
            for wx in range(bx + 3, bx + bw - 3, 4):
                hv = _hash2(wx, wy, 300 + idx)
                if hv % 11 == 0:
                    wcol = (210, 165, 85, 255) if hv % 3 else (100, 185, 210, 255)
                    img.fill_rect(wx, wy, 2, 2, wcol)

    # Hero foreground Chicago silhouettes
    # 1. Willis/Sears-inspired stepped bundled-tube tower (left-center)
    sx, sw = 104, 44
    img.fill_rect(sx, 36, sw, 100, (9, 13, 24, 255))
    img.fill_rect(sx + 6, 22, sw - 12, 16, (9, 13, 24, 255))
    img.fill_rect(sx + 12, 12, sw - 24, 12, (9, 13, 24, 255))
    # Twin spires
    img.fill_rect(sx + 16, 2, 2, 10, (40, 48, 66, 255))
    img.fill_rect(sx + 26, 2, 2, 10, (40, 48, 66, 255))
    for wy in range(18, 124, 3):
        for wx in range(sx + 4, sx + sw - 4, 5):
            if wy < 24 and (wx < sx + 14 or wx > sx + sw - 16):
                continue
            if wy < 38 and (wx < sx + 8 or wx > sx + sw - 10):
                continue
            if _hash2(wx, wy, 701) % 7 == 0:
                img.fill_rect(wx, wy, 2, 1, (245, 196, 102, 255))

    # 2. Aon/Amoco-inspired vertical pinstripe monolith (right-center)
    ax, aw = 458, 38
    img.fill_rect(ax, 24, aw, 112, (11, 16, 29, 255))
    for rx in range(ax + 3, ax + aw - 2, 4):
        img.fill_rect(rx, 26, 1, 104, (22, 31, 52, 255))
    for wy in range(30, 122, 4):
        for wx in range(ax + 4, ax + aw - 4, 4):
            if _hash2(wx, wy, 702) % 9 == 0:
                img.fill_rect(wx, wy, 2, 2, (150, 225, 245, 255))

    # 3. Hancock-inspired tapered X-braced tower (far right)
    hx = 532
    img.fill_poly([(hx + 6, 18), (hx + 34, 18), (hx + 40, 136), (hx, 136)], (10, 14, 25, 255))
    img.fill_rect(hx + 11, 4, 2, 14, (45, 55, 72, 255))
    img.fill_rect(hx + 27, 4, 2, 14, (45, 55, 72, 255))
    # X-braces
    for band_y in range(24, 120, 24):
        img.draw_line(hx + 4, band_y, hx + 36, band_y + 22, (24, 34, 54, 255))
        img.draw_line(hx + 36, band_y, hx + 4, band_y + 22, (24, 34, 54, 255))
    for wy in range(22, 122, 4):
        for wx in range(hx + 8, hx + 32, 4):
            if _hash2(wx, wy, 703) % 8 == 0:
                img.put(wx, wy, (248, 186, 86, 255))

    # 4. Marina-style twin scalloped towers (mid-left)
    for mx in (198, 224):
        img.fill_rect(mx, 48, 18, 88, (12, 17, 30, 255))
        for wy in range(52, 124, 3):
            col = (24, 32, 50, 255) if (wy // 3) % 2 == 0 else (9, 13, 22, 255)
            img.fill_rect(mx + 2, wy, 14, 1, col)
            if _hash2(mx, wy, 704) % 5 == 0:
                img.fill_rect(mx + 4 + (_hash2(wy, mx, 705) % 8), wy, 2, 1, (255, 200, 110, 255))

    # Chicago River dark reflection strip (y=124..136)
    img.fill_rect(0, 124, w, 14, (8, 14, 24, 255))
    for rx in range(0, w, 6):
        if _hash2(rx, 128, 709) % 3 == 0:
            img.fill_rect(rx, 127 + (_hash2(rx, 2, 709) % 6), 4, 1, (190, 120, 48, 140), blend=True)

    # Elevated "El" steel trestle foreground (y=134..168)
    img.fill_rect(0, 138, w, 10, (18, 22, 30, 255))
    img.fill_rect(0, 138, w, 2, (48, 56, 70, 255))  # top running rail
    img.fill_rect(0, 147, w, 2, (10, 12, 18, 255))  # lower girder chord
    # Lattice cross-braces & support piers
    for gx in range(0, w, 16):
        img.draw_line(gx, 140, gx + 15, 147, (32, 38, 50, 255))
        img.draw_line(gx + 15, 140, gx, 147, (28, 34, 44, 255))
    for px in range(24, w, 96):
        img.fill_rect(px, 148, 10, 20, (14, 18, 26, 255))
        img.fill_rect(px + 2, 149, 2, 19, (34, 42, 56, 255))
        img.fill_rect(px - 6, 148, 22, 3, (28, 34, 46, 255))

    return img


def _draw_neon_title(img: Image, frame: int) -> None:
    """Overlay pulsing 1993 neon 'WINDY CITY' display typography."""
    pulse = 0.5 + 0.5 * math.sin(frame * math.pi / 4.0)
    amber_top = lerp_color((255, 190, 64, 255), (255, 232, 128, 255), pulse)
    amber_bot = lerp_color((224, 96, 28, 255), (255, 136, 48, 255), pulse)
    cyan_top = lerp_color((64, 220, 245, 255), (140, 248, 255, 255), 1.0 - pulse)
    cyan_bot = lerp_color((24, 130, 190, 255), (48, 170, 225, 255), 1.0 - pulse)

    # Soft multi-step radial neon halo behind title
    for step in range(6, 0, -1):
        frac = step / 6.0
        a1 = int((8 + 5 * pulse) * (1.15 - frac * 0.6))
        a2 = int((6 + 4 * (1.0 - pulse)) * (1.15 - frac * 0.6))
        img.fill_ellipse(320, 56, 250 * frac, 42 * frac, (255, 130, 36, a1), blend=True)
        img.fill_ellipse(320, 88, 185 * frac, 22 * frac, (40, 210, 245, a2), blend=True)

    # "WINDY CITY" big neon letters (scale 7x7 -> ~49px tall)
    draw_text(
        img,
        "WINDY CITY",
        320,
        24,
        scale_x=7,
        scale_y=7,
        top_col=amber_top,
        bot_col=amber_bot,
        outline=(12, 8, 18, 255),
        spacing=5,
        center=True,
    )
    # Subtitle bar with Chicago stars
    draw_text(
        img,
        "CHICAGO 1993",
        320,
        88,
        scale_x=2,
        scale_y=2,
        top_col=cyan_top,
        bot_col=cyan_bot,
        outline=(8, 12, 22, 255),
        spacing=3,
        center=True,
    )
    star_col = lerp_color((220, 64, 64, 255), (255, 110, 90, 255), pulse)
    _draw_chicago_star(img, 190, 95, 6.0, 2.5, star_col)
    _draw_chicago_star(img, 450, 95, 6.0, 2.5, star_col)


def generate_menu_art(menu_dir: Path, *, overwrite: bool = False) -> list[str]:
    """Generate all F_LOGO*, F_LOWER*, F_PLAY*, F_PLAYN, F_BMG, F_DMA PNGs."""
    menu_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    need_logo = overwrite or any(
        not (menu_dir / f"F_LOGO{frame}.png").exists() for frame in range(8)
    )
    if need_logo:
        base_sky = _draw_skyline_base(640, 168)
        for frame in range(8):
            p = menu_dir / f"F_LOGO{frame}.png"
            if not overwrite and p.exists():
                written.append(str(p))
                continue
            img = base_sky.copy()
            pulse = 0.5 + 0.5 * math.sin(frame * math.pi / 4.0)

            # Blinking skyscraper beacons
            beacon = lerp_color((140, 20, 20, 255), (255, 70, 50, 255), pulse)
            img.fill_circle(121, 2, 1.5, beacon)
            img.fill_circle(131, 2, 1.5, beacon)
            img.fill_circle(544, 4, 1.5, beacon)
            img.fill_circle(560, 4, 1.5, beacon)

            # Animated El train gliding along trestle (y=127..138)
            train_x = (frame * 68 + 80) % 720 - 110
            for car in range(3):
                cx = train_x + car * 44
                img.fill_rect(cx, 128, 40, 10, (148, 162, 178, 255))
                img.fill_rect(cx, 134, 40, 2, (118, 62, 34, 255))  # CTA stripe
                img.fill_rect(cx, 128, 40, 1, (205, 218, 232, 255))
                for wx in range(cx + 4, cx + 36, 7):
                    img.fill_rect(wx, 130, 4, 3, (255, 224, 128, 255))
            # El headlight beam on leading car
            hx = train_x + 3 * 44 - 4
            img.fill_poly([(hx, 132), (hx + 34, 125), (hx + 34, 141)], (255, 236, 150, 55), blend=True)
            img.fill_rect(hx - 1, 132, 2, 2, (255, 248, 200, 255))

            _draw_neon_title(img, frame)
            img.write_png(p, overwrite=overwrite)
            written.append(str(p))
    else:
        for frame in range(8):
            written.append(str(menu_dir / f"F_LOGO{frame}.png"))

    # F_LOWER0 & F_LOWER1 (640x312)
    for variant in range(2):
        p = menu_dir / f"F_LOWER{variant}.png"
        if not overwrite and p.exists():
            written.append(str(p))
            continue
        lower = Image(640, 312)
        for y in range(312):
            t = y / 311.0
            c = lerp_color((10, 14, 24, 255), (6, 9, 16, 255), t)
            if variant == 1:
                c = lerp_color((10, 16, 32, 255), (7, 11, 22, 255), t)
            lower.fill_rect(0, y, 640, 1, c)

        # Lake Michigan shoreline on eastern edge
        for y in range(312):
            shore = 520 + int(18 * math.sin(y * 0.03))
            water_col = (10, 24, 42, 255) if variant == 0 else (12, 28, 52, 255)
            lower.fill_rect(shore, y, 640 - shore, 1, water_col)
            lower.put(shore, y, (44, 68, 92, 255))

        # Chicago street grid & sodium-vapor streetlamp pools
        grid_col = (24, 30, 46, 255) if variant == 0 else (30, 44, 72, 255)
        for gx in range(40, 520, 48):
            lower.fill_rect(gx, 0, 2, 312, grid_col)
        for gy in range(24, 312, 42):
            lower.fill_rect(0, gy, 525, 2, grid_col)

        # Elevated Loop rectangle highlight
        loop_col = (68, 46, 28, 255) if variant == 0 else (48, 86, 130, 255)
        lower.draw_rect(136, 66, 240, 168, loop_col)
        lower.draw_rect(138, 68, 236, 164, loop_col)

        # Sodium-vapor pools at major intersections
        for gy in range(24, 312, 84):
            for gx in range(40, 500, 96):
                pool_col = (228, 132, 44, 32) if variant == 0 else (64, 180, 230, 28)
                lower.fill_circle(gx + 1, gy + 1, 18, pool_col, blend=True)
                lower.fill_circle(gx + 1, gy + 1, 3, (255, 200, 110, 120), blend=True)

        # Subtle dark edges for seamless reflection
        for y in range(16):
            a = int(160 * (1.0 - y / 16.0))
            lower.fill_rect(0, y, 640, 1, (8, 11, 20, a), blend=True)

        lower.write_png(p, overwrite=overwrite)
        written.append(str(p))

    # F_PLAY1..8 (102x141): 8 original Chicago noir antiheroes
    # (skin, hair, jacket, accent/shirt, bg_tint, hat_type, glasses, facial)
    profiles = [
        ((226, 178, 144, 255), (78, 46, 32, 255), (138, 118, 86, 255), (210, 155, 58, 255), (34, 26, 22, 255), "fedora", False, "lashes"),
        ((212, 164, 128, 255), (42, 32, 28, 255), (146, 36, 36, 255), (225, 220, 205, 255), (38, 18, 20, 255), "buzz", True, "stubble"),
        ((232, 186, 152, 255), (168, 72, 34, 255), (42, 106, 74, 255), (242, 186, 62, 255), (18, 34, 28, 255), "beanie", False, "lashes"),
        ((194, 144, 108, 255), (120, 124, 134, 255), (44, 54, 72, 255), (180, 42, 46, 255), (20, 26, 40, 255), "slick", False, "stache"),
        ((140, 94, 68, 255), (26, 22, 26, 255), (104, 46, 124, 255), (245, 205, 88, 255), (32, 18, 38, 255), "bob", True, "lashes"),
        ((218, 168, 134, 255), (68, 42, 24, 255), (156, 74, 38, 255), (46, 52, 62, 255), (34, 24, 18, 255), "cap", False, "beard"),
        ((224, 176, 140, 255), (48, 38, 30, 255), (38, 52, 86, 255), (96, 198, 228, 255), (16, 24, 44, 255), "slick", False, "clean"),
        ((164, 114, 82, 255), (30, 28, 34, 255), (34, 122, 142, 255), (245, 136, 52, 255), (16, 32, 38, 255), "bandana", True, "clean"),
    ]
    for idx, (skin, hair, jacket, accent, bg, hat, glasses, facial) in enumerate(profiles, start=1):
        p = menu_dir / f"F_PLAY{idx}.png"
        if not overwrite and p.exists():
            written.append(str(p))
            continue
        img = Image(102, 141)
        img.fill_gradient_v(bg, (10, 12, 18, 255))
        # Moody halftone streetlamp diagonal backlight
        img.fill_poly([(0, 0), (62, 0), (18, 141), (0, 141)], (255, 190, 95, 22), blend=True)
        # Shoulders & jacket lapels
        img.fill_poly([(10, 141), (18, 96), (84, 96), (92, 141)], jacket)
        img.fill_poly([(38, 96), (64, 96), (51, 136)], accent)  # shirt/tie V
        img.fill_poly([(28, 96), (38, 96), (44, 130), (30, 120)], lerp_color(jacket, (0, 0, 0, 255), 0.35))
        img.fill_poly([(74, 96), (64, 96), (58, 130), (72, 120)], lerp_color(jacket, (0, 0, 0, 255), 0.35))
        # Neck & head
        skin_sh = lerp_color(skin, (20, 10, 8, 255), 0.28)
        img.fill_rect(42, 82, 18, 18, skin_sh)
        img.fill_ellipse(51, 58, 20, 26, skin)
        # Jawline shadow
        img.fill_ellipse(56, 60, 15, 22, skin_sh)
        img.fill_ellipse(49, 57, 17, 23, skin)
        # Ears
        img.fill_ellipse(30, 59, 3, 6, skin_sh)
        img.fill_ellipse(72, 59, 3, 6, skin_sh)
        # Eyes / brows / sunglasses
        if glasses:
            img.fill_rect(35, 51, 14, 7, (14, 18, 26, 255))
            img.fill_rect(53, 51, 14, 7, (14, 18, 26, 255))
            img.fill_rect(49, 53, 4, 2, (190, 175, 110, 255))
            img.draw_line(37, 52, 43, 52, (110, 220, 245, 255))
            img.draw_line(55, 52, 61, 52, (110, 220, 245, 255))
        else:
            img.fill_rect(37, 52, 9, 4, (242, 242, 245, 255))
            img.fill_rect(56, 52, 9, 4, (242, 242, 245, 255))
            img.fill_rect(40, 52, 4, 4, (36, 48, 64, 255))
            img.fill_rect(59, 52, 4, 4, (36, 48, 64, 255))
            img.draw_line(36, 49, 46, 50, hair, thickness=2)
            img.draw_line(56, 50, 66, 49, hair, thickness=2)
        # Nose & mouth
        img.fill_rect(50, 56, 2, 10, skin_sh)
        img.fill_rect(48, 65, 5, 2, skin_sh)
        img.fill_rect(44, 73, 14, 2, (115, 58, 52, 255))
        # Facial hair / styling
        if facial == "stubble":
            for sy in range(68, 82, 2):
                for sx in range(36, 66, 3):
                    if (sx + sy) % 2 == 0:
                        img.put(sx, sy, skin_sh)
        elif facial == "stache":
            img.fill_rect(43, 69, 16, 3, hair)
        elif facial == "beard":
            img.fill_ellipse(51, 74, 17, 11, hair)
            img.fill_rect(45, 73, 12, 2, (145, 80, 72, 255))

        # Hair & headwear
        if hat == "fedora":
            img.fill_ellipse(51, 37, 22, 10, (70, 62, 52, 255))
            img.fill_ellipse(51, 41, 34, 5, (52, 46, 38, 255))
            img.fill_rect(33, 37, 36, 3, (175, 52, 42, 255))
        elif hat == "beanie":
            img.fill_ellipse(51, 38, 22, 14, accent)
            img.fill_rect(30, 39, 42, 6, lerp_color(accent, (0, 0, 0, 255), 0.25))
        elif hat == "cap":
            img.fill_ellipse(51, 38, 21, 11, (36, 52, 82, 255))
            img.fill_ellipse(54, 43, 25, 4, (24, 36, 58, 255))
        elif hat == "bandana":
            img.fill_ellipse(51, 40, 21, 10, accent)
            img.fill_rect(30, 38, 42, 6, accent)
        elif hat == "bob":
            img.fill_ellipse(51, 46, 24, 22, hair)
            img.fill_ellipse(51, 58, 18, 22, skin)
            # Re-draw eyes/mouth over inner face
            img.fill_rect(35, 51, 14, 7, (14, 18, 26, 255))
            img.fill_rect(53, 51, 14, 7, (14, 18, 26, 255))
            img.fill_rect(49, 53, 4, 2, (190, 175, 110, 255))
            img.fill_rect(50, 56, 2, 10, skin_sh)
            img.fill_rect(44, 73, 14, 2, (155, 52, 62, 255))
        else:
            img.fill_ellipse(51, 38, 21, 11, hair)
            img.fill_rect(31, 40, 6, 12, hair)
            img.fill_rect(65, 40, 6, 12, hair)

        # Steel dossier frame border
        img.draw_rect(0, 0, 102, 141, (54, 62, 78, 255))
        img.draw_rect(1, 1, 100, 139, (22, 26, 34, 255))
        for rx, ry in ((3, 3), (97, 3), (3, 136), (97, 136)):
            img.fill_rect(rx, ry, 2, 2, (186, 144, 72, 255))
        draw_text(img, f"NO.0{idx}", 8, 128, 1, 1, (196, 168, 92, 255), outline=(8, 10, 14, 255))

        img.write_png(p, overwrite=overwrite)
        written.append(str(p))

    # F_PLAYN (180x50): Riveted Chicago transit nameplate badge
    p = menu_dir / "F_PLAYN.png"
    if overwrite or not p.exists():
        playn = Image(180, 50)
        playn.fill_gradient_v((38, 44, 58, 255), (20, 24, 34, 255))
        playn.draw_rect(0, 0, 180, 50, (186, 138, 56, 255))
        playn.draw_rect(2, 2, 176, 46, (82, 62, 30, 255))
        playn.fill_rect(5, 5, 170, 40, (12, 15, 24, 255))
        for rx, ry in ((6, 6), (171, 6), (6, 41), (171, 41)):
            playn.fill_rect(rx, ry, 3, 3, (220, 176, 86, 255))
        playn.write_png(p, overwrite=overwrite)
    written.append(str(p))

    # F_BMG (100x50): Original Windy City Edition badge
    p = menu_dir / "F_BMG.png"
    if overwrite or not p.exists():
        bmg = Image(100, 50)
        bmg.fill_gradient_v((16, 22, 36, 255), (10, 14, 24, 255))
        bmg.draw_rect(0, 0, 100, 50, (66, 178, 214, 255))
        bmg.draw_rect(2, 2, 96, 46, (26, 74, 102, 255))
        _draw_chicago_star(bmg, 18, 25, 9.0, 4.0, (228, 68, 56, 255))
        draw_text(bmg, "WINDY", 62, 10, 2, 2, (255, 206, 84, 255), (214, 112, 38, 255), (8, 10, 16, 255), center=True)
        draw_text(bmg, "93 ED.", 62, 28, 1, 1, (118, 228, 248, 255), outline=(8, 10, 16, 255), center=True)
        bmg.write_png(p, overwrite=overwrite)
    written.append(str(p))

    # F_DMA (78x109): Original GFA Chicago Shield Emblem
    p = menu_dir / "F_DMA.png"
    if overwrite or not p.exists():
        dma = Image(78, 109)
        dma.fill_gradient_v((14, 18, 30, 255), (8, 10, 18, 255))
        # Shield polygon
        shield = [(10, 10), (68, 10), (68, 68), (39, 98), (10, 68)]
        dma.fill_poly(shield, (28, 38, 58, 255))
        dma.fill_poly([(14, 14), (64, 14), (64, 65), (39, 92), (14, 65)], (16, 22, 36, 255))
        # Horizontal municipal stripes + stars
        dma.fill_rect(16, 24, 46, 5, (72, 184, 224, 255))
        dma.fill_rect(16, 52, 46, 5, (72, 184, 224, 255))
        _draw_chicago_star(dma, 27, 40, 7.0, 3.0, (228, 68, 58, 255))
        _draw_chicago_star(dma, 51, 40, 7.0, 3.0, (228, 68, 58, 255))
        draw_text(dma, "GFA", 39, 64, 2, 2, (255, 204, 78, 255), (218, 108, 34, 255), (8, 10, 16, 255), center=True)
        draw_text(dma, "CHI", 39, 100, 1, 1, (140, 175, 205, 255), center=True)
        dma.draw_rect(0, 0, 78, 109, (52, 66, 92, 255))
        dma.write_png(p, overwrite=overwrite)
    written.append(str(p))

    return written


def _generate_ascii_font_sheet(
    fonts_dir: Path,
    name: str,
    cell_w: int,
    cell_h: int,
    scale_x: int,
    scale_y: int,
    top_col: Color,
    bot_col: Color,
    outline: Color,
    shadow: Color | None = None,
    *,
    overwrite: bool = False,
) -> tuple[str, dict]:
    """Generate a 16x6 grid PNG for ASCII 0x21..=0x7E (94 glyphs) with tight widths."""
    cols = 16
    rows = 6
    sheet = Image(cols * cell_w, rows * cell_h)
    widths: list[int] = []

    for idx in range(94):
        ch = chr(0x21 + idx)
        g = render_glyph(ch, scale_x, scale_y, top_col, bot_col, outline=outline, shadow=shadow)
        gw = min(cell_w, g.width)
        gh = min(cell_h, g.height)
        cx = (idx % cols) * cell_w
        cy = (idx // cols) * cell_h + (cell_h - gh) // 2
        sheet.blit(g, cx, cy, blend=False)
        widths.append(gw)

    png_path = fonts_dir / f"{name}.png"
    sheet.write_png(png_path, overwrite=overwrite)
    meta = {
        "name": name,
        "file": f"{name}.png",
        "mode": "ascii",
        "first_codepoint": 0x21,
        "count": 94,
        "cols": cols,
        "rows": rows,
        "cell_width": cell_w,
        "cell_height": cell_h,
        "glyph_height": cell_h,
        "glyph_widths": widths,
    }
    write_text_file(fonts_dir / f"{name}.json", json.dumps(meta, indent=2) + "\n", overwrite=overwrite)
    return str(png_path), meta


def _generate_digit_font_sheet(
    fonts_dir: Path,
    name: str,
    cell_w: int,
    cell_h: int,
    top_col: Color,
    bot_col: Color,
    outline: Color,
    *,
    overwrite: bool = False,
) -> tuple[str, dict]:
    """Generate a 10x1 7-segment LCD digit sheet (`0`..`9` at indices 0..=9) for SCORE1."""
    sheet = Image(10 * cell_w, cell_h)
    widths: list[int] = []
    for d in range(10):
        ch = chr(ord("0") + d)
        g = render_7seg_digit(ch, top_col, bot_col, outline=outline, shadow=(0, 0, 0, 255))
        gw = min(cell_w, g.width)
        cy = (cell_h - min(cell_h, g.height)) // 2
        sheet.blit(g, d * cell_w, cy, blend=False)
        widths.append(gw)

    png_path = fonts_dir / f"{name}.png"
    sheet.write_png(png_path, overwrite=overwrite)
    meta = {
        "name": name,
        "file": f"{name}.png",
        "mode": "indices",
        "chars": "0123456789",
        "count": 10,
        "cols": 10,
        "rows": 1,
        "cell_width": cell_w,
        "cell_height": cell_h,
        "glyph_height": cell_h,
        "glyph_widths": widths,
    }
    write_text_file(fonts_dir / f"{name}.json", json.dumps(meta, indent=2) + "\n", overwrite=overwrite)
    return str(png_path), meta


def _generate_icon_font_sheet(
    fonts_dir: Path,
    name: str,
    cell_w: int,
    cell_h: int,
    frames: int,
    kind: str,
    *,
    overwrite: bool = False,
) -> tuple[str, dict]:
    """Generate animated multi-frame icon fonts (F_KEY, F_CITY1, F_CITY3, F_CITY4)."""
    sheet = Image(frames * cell_w, cell_h)
    for f in range(frames):
        frame_img = Image(cell_w, cell_h)
        pulse = 0.5 + 0.5 * math.sin(f * 2.0 * math.pi / frames)
        if kind == "key":
            # Spinning/pulsing Chicago 6-point star transit cursor
            r_out = 14.0 + 2.0 * pulse
            r_in = 6.5 + 1.0 * pulse
            col = lerp_color((235, 168, 48, 255), (255, 232, 128, 255), pulse)
            _draw_chicago_star(frame_img, 24, 20, r_out, r_in, (16, 12, 8, 255))
            _draw_chicago_star(frame_img, 24, 20, r_out - 2.0, r_in - 1.0, col)
            frame_img.fill_circle(24, 20, 3.0, (220, 56, 48, 255))
        elif kind == "city1":
            # South Loop / Pilsen rail yard & watertower badge (64x64)
            frame_img.fill_circle(32, 32, 29, (14, 22, 34, 235))
            frame_img.fill_circle(32, 32, 27, (22, 34, 52, 255))
            # Watertower silhouette
            frame_img.fill_rect(22, 18, 20, 16, (176, 126, 78, 255))
            frame_img.fill_poly([(20, 18), (32, 8), (44, 18)], (134, 62, 46, 255))
            frame_img.draw_line(24, 34, 20, 50, (92, 104, 124, 255), thickness=2)
            frame_img.draw_line(40, 34, 44, 50, (92, 104, 124, 255), thickness=2)
            # Beacon on top
            bcol = lerp_color((160, 40, 30, 255), (255, 110, 64, 255), pulse)
            frame_img.fill_circle(32, 8, 3.0, bcol)
        elif kind == "city3":
            # Lakefront / Navy Pier Ferris wheel badge (64x64)
            frame_img.fill_circle(32, 32, 29, (12, 24, 40, 235))
            frame_img.fill_circle(32, 32, 27, (18, 38, 64, 255))
            # Wheel rim & spokes
            for i in range(16):
                a = i * math.pi / 8.0 + f * math.pi / 16.0
                px = int(round(32 + math.cos(a) * 18))
                py = int(round(29 + math.sin(a) * 18))
                frame_img.draw_line(32, 29, px, py, (120, 198, 230, 255))
                gcol = (255, 220, 90, 255) if (i + f) % 2 == 0 else (64, 230, 255, 255)
                frame_img.fill_circle(px, py, 2.0, gcol)
            frame_img.fill_rect(10, 50, 44, 5, (32, 120, 170, 255))
        elif kind == "city4":
            # The Loop / Downtown Skyline badge (64x64)
            frame_img.fill_circle(32, 32, 29, (18, 16, 30, 235))
            frame_img.fill_circle(32, 32, 27, (28, 24, 44, 255))
            frame_img.fill_rect(14, 28, 10, 22, (74, 88, 118, 255))
            frame_img.fill_rect(26, 14, 12, 36, (98, 114, 148, 255))
            frame_img.fill_rect(31, 6, 2, 8, (180, 195, 220, 255))
            frame_img.fill_rect(40, 24, 10, 26, (66, 78, 106, 255))
            win = lerp_color((210, 140, 42, 255), (255, 228, 110, 255), pulse)
            for wy in range(18, 46, 5):
                frame_img.fill_rect(28, wy, 3, 2, win)
                frame_img.fill_rect(33, wy, 3, 2, win)
            frame_img.fill_rect(10, 48, 44, 4, (220, 150, 52, 255))

        sheet.blit(frame_img, f * cell_w, 0, blend=False)

    png_path = fonts_dir / f"{name}.png"
    sheet.write_png(png_path, overwrite=overwrite)
    meta = {
        "name": name,
        "file": f"{name}.png",
        "mode": "frames",
        "first_codepoint": 0x21,
        "count": frames,
        "cols": frames,
        "rows": 1,
        "cell_width": cell_w,
        "cell_height": cell_h,
        "glyph_height": cell_h,
        "glyph_widths": [cell_w] * frames,
    }
    write_text_file(fonts_dir / f"{name}.json", json.dumps(meta, indent=2) + "\n", overwrite=overwrite)
    return str(png_path), meta


def generate_fonts(fonts_dir: Path, *, overwrite: bool = False) -> list[str]:
    """Generate all 7 menu font sheets and 4 HUD font sheets plus metrics JSON."""
    fonts_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    manifest_fonts: dict[str, dict] = {}

    specs = [
        ("F_MHEAD", 24, 28, 3, 3, (255, 222, 92, 255), (235, 118, 34, 255), (10, 8, 16, 255), (0, 0, 0, 255)),
        ("F_MTEXT", 14, 18, 2, 2, (252, 236, 178, 255), (236, 166, 56, 255), (10, 10, 16, 255), (0, 0, 0, 255)),
        ("F_MMISS", 9, 10, 1, 1, (168, 232, 250, 255), (96, 176, 214, 255), (8, 12, 20, 255), None),
        ("PAGER1", 9, 10, 1, 1, (218, 255, 118, 255), (120, 232, 84, 255), (8, 26, 14, 255), None),
        ("BIG1", 24, 28, 3, 3, (255, 240, 124, 255), (236, 98, 34, 255), (12, 8, 14, 255), (0, 0, 0, 255)),
        ("STREET1", 9, 10, 1, 1, (214, 255, 236, 255), (112, 224, 198, 255), (8, 18, 20, 255), None),
    ]
    for name, cw, ch, sx, sy, tc, bc, oc, sc in specs:
        p, meta = _generate_ascii_font_sheet(
            fonts_dir, name, cw, ch, sx, sy, tc, bc, oc, sc, overwrite=overwrite
        )
        written.append(p)
        manifest_fonts[name] = meta

    p, meta = _generate_digit_font_sheet(
        fonts_dir, "SCORE1", 14, 17, (255, 236, 114, 255), (232, 162, 46, 255), (10, 10, 14, 255),
        overwrite=overwrite,
    )
    written.append(p)
    manifest_fonts["SCORE1"] = meta

    for name, cw, ch, frames, kind in [
        ("F_KEY", 48, 40, 8, "key"),
        ("F_CITY1", 64, 64, 8, "city1"),
        ("F_CITY3", 64, 64, 8, "city3"),
        ("F_CITY4", 64, 64, 8, "city4"),
    ]:
        p, meta = _generate_icon_font_sheet(
            fonts_dir, name, cw, ch, frames, kind, overwrite=overwrite
        )
        written.append(p)
        manifest_fonts[name] = meta

    write_text_file(
        fonts_dir / "manifest.json",
        json.dumps({"fonts": manifest_fonts}, indent=2) + "\n",
        overwrite=overwrite,
    )
    return written
