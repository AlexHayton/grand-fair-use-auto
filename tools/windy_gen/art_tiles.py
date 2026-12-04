"""Original 64x64 world tiles (side, lid, aux) for Windy City (1993 Chicago)."""

from __future__ import annotations

import json
import math
from pathlib import Path

from art_tiles_landmarks import (
    LANDMARK_ANIMATIONS,
    landmark_aux_specs,
    landmark_lid_specs,
    landmark_side_specs,
)
from font_glyphs import draw_text
from png_io import Color, Image, clamp8, lerp_color, rgb, write_text_file


def _h(x: int, y: int, seed: int = 1993) -> int:
    n = (x * 374761393 + y * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1103515245) & 0xFFFFFFFF
    return (n ^ (n >> 16)) & 0xFFFFFFFF


def _noise_tex(w: int, h: int, base: Color, amp: int, seed: int) -> Image:
    img = Image(w, h)
    for y in range(h):
        for x in range(w):
            d = (_h(x, y, seed) % (amp * 2 + 1)) - amp
            img.put(x, y, rgb(base[0] + d, base[1] + d, base[2] + d, base[3]))
    return img


def _side_loop_limestone() -> Image:
    img = _noise_tex(64, 64, (158, 150, 134, 255), 7, 10)
    # Ashlar limestone horizontal courses & subtle mortar
    for y in range(0, 64, 8):
        img.fill_rect(0, y, 64, 1, (124, 116, 102, 255))
    # Top cornice band
    img.fill_rect(0, 0, 64, 6, (182, 174, 156, 255))
    img.fill_rect(0, 6, 64, 2, (98, 90, 78, 255))
    # Base sill
    img.fill_rect(0, 59, 64, 5, (128, 120, 106, 255))
    # Chicago-school tripartite window bays (2 bays per 64px tile)
    for bx in (7, 36):
        img.fill_rect(bx, 13, 21, 38, (96, 88, 76, 255))  # recessed stone reveal
        img.fill_rect(bx + 2, 15, 17, 34, (22, 28, 42, 255))  # dark glass
        # Vertical mullions
        img.fill_rect(bx + 7, 15, 1, 34, (74, 70, 66, 255))
        img.fill_rect(bx + 13, 15, 1, 34, (74, 70, 66, 255))
        # Lit office panes
        if bx == 7:
            img.fill_rect(bx + 3, 17, 4, 14, (226, 184, 96, 255))
            img.fill_rect(bx + 8, 17, 5, 14, (198, 158, 80, 255))
        else:
            img.fill_rect(bx + 14, 33, 4, 14, (118, 192, 214, 255))
    return img


def _side_loop_granite() -> Image:
    img = _noise_tex(64, 64, (112, 98, 98, 255), 8, 20)
    # Granite vertical piers
    for px in (0, 20, 42, 60):
        img.fill_rect(px, 0, 4, 64, (132, 118, 118, 255))
        img.fill_rect(px + 3, 0, 1, 64, (84, 72, 74, 255))
    # Verdigris copper spandrel bands
    img.fill_rect(4, 0, 16, 10, (72, 116, 102, 255))
    img.fill_rect(24, 0, 18, 10, (72, 116, 102, 255))
    img.fill_rect(46, 0, 14, 10, (72, 116, 102, 255))
    img.fill_rect(4, 54, 16, 10, (62, 98, 86, 255))
    img.fill_rect(24, 54, 18, 10, (62, 98, 86, 255))
    img.fill_rect(46, 54, 14, 10, (62, 98, 86, 255))
    # Recessed dark window bays
    for bx, bw in ((5, 14), (25, 16), (47, 12)):
        img.fill_rect(bx, 12, bw, 40, (20, 26, 36, 255))
        img.fill_rect(bx, 31, bw, 2, (58, 66, 74, 255))
        if bx == 25:
            img.fill_rect(bx + 2, 14, 5, 15, (238, 192, 102, 255))
            img.fill_rect(bx + 9, 14, 5, 15, (216, 168, 86, 255))
    return img


def _side_brick_threeflat() -> Image:
    img = _noise_tex(64, 64, (136, 56, 42, 255), 9, 30)
    # Brick courses
    for y in range(0, 64, 4):
        img.fill_rect(0, y, 64, 1, (98, 42, 34, 255))
        off = 4 if (y // 4) % 2 else 0
        for x in range(off, 64, 8):
            img.fill_rect(x, y, 1, 4, (104, 46, 36, 255))
    # Limestone cornice & sill
    img.fill_rect(0, 0, 64, 5, (186, 178, 162, 255))
    img.fill_rect(0, 58, 64, 6, (152, 144, 130, 255))
    # Two tall three-flat sash windows
    for wx in (9, 39):
        img.fill_rect(wx - 1, 10, 18, 4, (186, 178, 162, 255))  # lintel
        img.fill_rect(wx, 14, 16, 34, (24, 26, 34, 255))
        img.fill_rect(wx - 1, 48, 18, 3, (176, 168, 152, 255))  # sill
        img.fill_rect(wx + 2, 16, 12, 13, (232, 188, 98, 255) if wx == 9 else (38, 46, 62, 255))
        img.fill_rect(wx + 2, 32, 12, 13, (34, 40, 56, 255))
        img.fill_rect(wx, 29, 16, 2, (206, 200, 188, 255))
    return img


def _side_wabash_diner(neon_phase: int = 0) -> Image:
    img = _noise_tex(64, 64, (44, 48, 58, 255), 4, 40)
    # Stainless steel diner cladding + glass block window
    img.fill_rect(0, 0, 64, 20, (24, 28, 38, 255))
    img.fill_rect(0, 20, 64, 3, (164, 176, 192, 255))
    img.fill_rect(0, 52, 64, 12, (82, 88, 102, 255))
    # Warm glowing diner interior behind front window
    img.fill_rect(6, 26, 34, 24, (198, 138, 62, 255))
    for gx in range(6, 40, 6):
        img.fill_rect(gx, 26, 1, 24, (74, 82, 96, 255))
    img.fill_rect(6, 37, 34, 2, (60, 68, 82, 255))
    # Entry door on right
    img.fill_rect(44, 26, 14, 36, (32, 38, 48, 255))
    img.fill_rect(46, 28, 10, 18, (144, 202, 214, 255))
    # Neon "DINER" sign in upper fascia
    img.draw_rect(3, 2, 58, 16, (214, 48, 58, 255) if neon_phase != 1 else (110, 28, 34, 255))
    top_col = (255, 224, 92, 255) if neon_phase == 0 else ((255, 120, 60, 255) if neon_phase == 2 else (130, 88, 44, 255))
    bot_col = (255, 92, 48, 255) if neon_phase != 1 else (110, 42, 28, 255)
    draw_text(img, "DINER", 32, 6, 1, 1, top_col, bot_col, outline=(12, 8, 14, 255), center=True)
    return img


def _side_mart_artdeco() -> Image:
    img = _noise_tex(64, 64, (172, 164, 148, 255), 6, 50)
    # Stepped vertical Art Deco pilasters & fluted mullions
    for x in range(0, 64, 16):
        img.fill_rect(x, 0, 5, 64, (194, 186, 168, 255))
        img.fill_rect(x + 5, 0, 2, 64, (124, 116, 102, 255))
        # Recessed bronze/dark window bay
        img.fill_rect(x + 7, 8, 9, 50, (32, 36, 44, 255))
        img.fill_rect(x + 11, 8, 1, 50, (148, 126, 76, 255))  # bronze mullion
        img.fill_rect(x + 7, 30, 9, 4, (122, 104, 64, 255))  # bronze spandrel
        if x in (16, 48):
            img.fill_rect(x + 8, 11, 3, 17, (236, 198, 112, 255))
    # Stepped crown cornice
    img.fill_rect(0, 0, 64, 4, (210, 202, 184, 255))
    img.fill_rect(0, 58, 64, 6, (132, 124, 110, 255))
    return img


def _side_el_viaduct() -> Image:
    img = _noise_tex(64, 64, (64, 70, 80, 255), 5, 60)
    # Top riveted steel plate girder (y=0..22)
    img.fill_rect(0, 0, 64, 3, (96, 104, 118, 255))
    img.fill_rect(0, 19, 64, 3, (38, 42, 50, 255))
    for rx in range(2, 64, 8):
        img.fill_rect(rx, 4, 2, 14, (46, 52, 62, 255))
        img.put(rx, 2, (132, 140, 152, 255))
        img.put(rx, 17, (112, 120, 132, 255))
    # Lower limestone/concrete masonry abutment
    img.fill_rect(0, 22, 64, 42, (92, 88, 82, 255))
    for y in range(22, 64, 10):
        img.fill_rect(0, y, 64, 1, (64, 60, 56, 255))
    for x in range(0, 64, 16):
        img.fill_rect(x, 22, 1, 42, (70, 66, 62, 255))
    return img


def _side_el_column() -> Image:
    """Riveted steel El support trestle with alpha=0 transparent openings."""
    img = Image(64, 64)  # transparent
    steel = (68, 76, 88, 255)
    steel_hi = (106, 116, 132, 255)
    steel_sh = (38, 44, 52, 255)
    # Top cross-girder beam
    img.fill_rect(0, 0, 64, 10, steel)
    img.fill_rect(0, 0, 64, 2, steel_hi)
    img.fill_rect(0, 8, 64, 2, steel_sh)
    # Twin vertical lattice columns
    for cx in (10, 44):
        img.fill_rect(cx, 10, 10, 54, steel)
        img.fill_rect(cx + 1, 10, 2, 54, steel_hi)
        img.fill_rect(cx + 8, 10, 2, 54, steel_sh)
        # Concrete plinth foot
        img.fill_rect(cx - 2, 58, 14, 6, (108, 106, 100, 255))
    # Diagonal knee braces
    img.draw_line(20, 10, 10, 26, steel, thickness=3)
    img.draw_line(44, 10, 54, 26, steel, thickness=3)
    img.draw_line(20, 18, 44, 42, steel_sh, thickness=2)
    img.draw_line(44, 18, 20, 42, steel_sh, thickness=2)
    return img


def _side_chainlink_fence() -> Image:
    """Galvanized chain-link alley fence with alpha=0 transparent gaps."""
    img = Image(64, 64)
    wire = (146, 156, 168, 255)
    wire_hi = (192, 202, 214, 255)
    post = (96, 104, 114, 255)
    # Top & bottom horizontal rails
    img.fill_rect(0, 6, 64, 3, post)
    img.fill_rect(0, 6, 64, 1, wire_hi)
    img.fill_rect(0, 58, 64, 3, post)
    # Diamond chain-link mesh (8px period)
    for y in range(9, 58):
        for x in range(64):
            a = (x + y) % 8
            b = (x - y) % 8
            if a == 0 or b == 0:
                img.put(x, y, wire_hi if (x + y) % 16 == 0 else wire)
    # Vertical fence posts
    for px in (0, 61):
        img.fill_rect(px, 2, 3, 62, post)
        img.fill_rect(px + 1, 2, 1, 62, wire_hi)
    return img


def _side_alley_brick() -> Image:
    img = _noise_tex(64, 64, (112, 58, 44, 255), 10, 70)
    for y in range(0, 64, 4):
        img.fill_rect(0, y, 64, 1, (78, 40, 32, 255))
        off = 4 if (y // 4) % 2 else 0
        for x in range(off, 64, 8):
            img.fill_rect(x, y, 1, 4, (84, 44, 36, 255))
    # Alley grime gradient near street level
    for y in range(44, 64):
        a = int(110 * (y - 44) / 20.0)
        img.fill_rect(0, y, 64, 1, (24, 22, 20, a), blend=True)
    # Galvanized utility conduit & vent grate
    img.fill_rect(48, 0, 4, 64, (74, 82, 92, 255))
    img.fill_rect(49, 0, 1, 64, (116, 124, 136, 255))
    img.fill_rect(12, 22, 18, 12, (36, 40, 46, 255))
    for vy in range(24, 33, 2):
        img.fill_rect(14, vy, 14, 1, (88, 94, 102, 255))
    return img


def _lid_road(vertical: bool, oneway_south: bool = False) -> Image:
    img = _noise_tex(64, 64, (52, 55, 62, 255), 5, 100)
    if vertical:
        # Subtle tire wear tracks
        img.fill_rect(11, 0, 8, 64, (44, 46, 52, 255))
        img.fill_rect(45, 0, 8, 64, (44, 46, 52, 255))
        # Curb edge lines
        img.fill_rect(1, 0, 2, 64, (170, 172, 168, 255))
        img.fill_rect(61, 0, 2, 64, (170, 172, 168, 255))
        if oneway_south:
            # White dashed lane divider + painted white south-pointing arrow
            for y in range(4, 64, 16):
                img.fill_rect(31, y, 2, 9, (218, 220, 214, 255))
            # South arrow on left/right lanes
            for cx in (16, 48):
                img.fill_rect(cx - 1, 18, 2, 18, (216, 218, 212, 255))
                img.fill_poly([(cx - 6, 34), (cx + 6, 34), (cx, 44)], (216, 218, 212, 255))
        else:
            # Yellow double/dashed center line
            for y in range(4, 64, 16):
                img.fill_rect(30, y, 2, 10, (224, 176, 52, 255))
                img.fill_rect(33, y, 2, 10, (224, 176, 52, 255))
    else:
        img.fill_rect(0, 11, 64, 8, (44, 46, 52, 255))
        img.fill_rect(0, 45, 64, 8, (44, 46, 52, 255))
        img.fill_rect(0, 1, 64, 2, (170, 172, 168, 255))
        img.fill_rect(0, 61, 64, 2, (170, 172, 168, 255))
        for x in range(4, 64, 16):
            img.fill_rect(x, 30, 10, 2, (224, 176, 52, 255))
            img.fill_rect(x, 33, 10, 2, (224, 176, 52, 255))
    return img


def _lid_crosswalk() -> Image:
    img = _noise_tex(64, 64, (50, 53, 60, 255), 5, 110)
    stripe = (224, 226, 222, 255)
    for k in range(4, 60, 10):
        img.fill_rect(k, 2, 5, 9, stripe)      # North zebra
        img.fill_rect(k, 53, 5, 9, stripe)     # South zebra
        img.fill_rect(2, k, 9, 5, stripe)      # West zebra
        img.fill_rect(53, k, 9, 5, stripe)     # East zebra
    # Center manhole cover
    img.fill_circle(32, 32, 4.5, (78, 82, 90, 255))
    img.draw_line(29, 32, 35, 32, (42, 44, 50, 255))
    return img


def _lid_sidewalk() -> Image:
    img = _noise_tex(64, 64, (148, 146, 140, 255), 6, 120)
    # Scored Chicago concrete slab seams
    for k in (0, 32):
        img.fill_rect(k, 0, 1, 64, (108, 106, 100, 255))
        img.fill_rect(0, k, 64, 1, (108, 106, 100, 255))
    img.draw_rect(0, 0, 64, 64, (118, 116, 110, 255))
    # Subtle cast-iron utility access plate in corner slab
    img.fill_rect(42, 42, 12, 12, (74, 78, 84, 255))
    img.draw_rect(42, 42, 12, 12, (48, 52, 58, 255))
    return img


def _lid_alley_cobble() -> Image:
    img = _noise_tex(64, 64, (68, 64, 60, 255), 7, 130)
    for y in range(0, 64, 8):
        img.fill_rect(0, y, 64, 1, (40, 38, 36, 255))
        off = 4 if (y // 8) % 2 else 0
        for x in range(off, 64, 8):
            img.fill_rect(x, y, 1, 8, (42, 40, 38, 255))
    # Center drainage channel & puddle stain
    img.fill_rect(29, 0, 6, 64, (46, 48, 52, 255))
    img.fill_ellipse(20, 40, 9, 6, (34, 42, 54, 160), blend=True)
    return img


def _lid_el_track() -> Image:
    """Transparent iron El track grate & rails (alpha=0 between ties/girders)."""
    img = Image(64, 64)
    steel = (74, 82, 94, 255)
    steel_hi = (114, 126, 142, 255)
    tie = (92, 66, 44, 255)
    tie_sh = (62, 44, 28, 255)
    rail = (182, 192, 206, 255)
    third_rail = (196, 142, 74, 255)

    # Outer structural plate girders (left & right edges)
    img.fill_rect(2, 0, 6, 64, steel)
    img.fill_rect(3, 0, 2, 64, steel_hi)
    img.fill_rect(56, 0, 6, 64, steel)
    img.fill_rect(57, 0, 2, 64, steel_hi)

    # Wooden railroad crossties with open transparent gaps between them
    for y in range(2, 64, 8):
        img.fill_rect(8, y, 48, 4, tie)
        img.fill_rect(8, y + 3, 48, 1, tie_sh)

    # Longitudinal steel stringers under rails
    img.fill_rect(17, 0, 4, 64, steel)
    img.fill_rect(43, 0, 4, 64, steel)
    # Polished steel running rails + third rail
    img.fill_rect(18, 0, 2, 64, rail)
    img.fill_rect(44, 0, 2, 64, rail)
    img.fill_rect(11, 0, 2, 64, third_rail)
    return img


def _lid_el_platform() -> Image:
    img = _noise_tex(64, 64, (118, 96, 74, 255), 6, 140)
    # Timber decking planks
    for y in range(0, 64, 6):
        img.fill_rect(0, y, 64, 1, (76, 60, 44, 255))
    # Yellow CTA tactile safety edge on east side
    img.fill_rect(54, 0, 8, 64, (226, 184, 48, 255))
    img.fill_rect(62, 0, 2, 64, (64, 68, 76, 255))
    for y in range(4, 64, 8):
        img.fill_rect(55, y, 2, 3, (178, 138, 30, 255))
        img.fill_rect(59, y, 2, 3, (178, 138, 30, 255))
    # Station column baseplates
    img.fill_rect(16, 12, 8, 8, (54, 62, 74, 255))
    img.fill_rect(16, 44, 8, 8, (54, 62, 74, 255))
    return img


def _lid_roof_limestone() -> Image:
    img = _noise_tex(64, 64, (96, 94, 90, 255), 5, 150)
    # Limestone parapet coping border
    img.draw_rect(0, 0, 64, 64, (164, 156, 140, 255))
    img.draw_rect(1, 1, 62, 62, (148, 140, 126, 255))
    img.draw_rect(2, 2, 60, 60, (118, 112, 102, 255))
    # Rooftop HVAC unit
    img.fill_rect(16, 18, 24, 18, (132, 138, 146, 255))
    img.draw_rect(16, 18, 24, 18, (74, 78, 86, 255))
    img.fill_circle(28, 27, 6.0, (54, 58, 66, 255))
    return img


def _lid_roof_tar_gravel() -> Image:
    img = _noise_tex(64, 64, (72, 68, 66, 255), 9, 160)
    # Brick parapet border
    img.draw_rect(0, 0, 64, 64, (132, 64, 50, 255))
    img.draw_rect(1, 1, 62, 62, (112, 54, 42, 255))
    # Tar skylight & roof access hatch
    img.fill_rect(38, 12, 14, 14, (44, 58, 72, 255))
    img.draw_rect(38, 12, 14, 14, (116, 120, 126, 255))
    img.fill_rect(14, 38, 12, 10, (92, 94, 98, 255))
    return img


def _lid_roof_mart_skylight() -> Image:
    img = _noise_tex(64, 64, (152, 146, 132, 255), 5, 170)
    img.draw_rect(0, 0, 64, 64, (186, 178, 162, 255))
    img.draw_rect(2, 2, 60, 60, (120, 114, 102, 255))
    # Stepped copper-ribbed skylight atrium
    img.fill_rect(10, 10, 44, 44, (54, 88, 96, 255))
    img.draw_rect(10, 10, 44, 44, (84, 134, 118, 255))
    for k in range(14, 52, 8):
        img.fill_rect(k, 10, 2, 44, (78, 118, 106, 255))
        img.fill_rect(10, k, 44, 2, (78, 118, 106, 255))
    return img


def _lid_water(phase: int = 0) -> Image:
    img = _noise_tex(64, 64, (18, 68, 86, 255), 4, 180 + phase)
    shift = phase * 4
    for y in range(2, 64, 6):
        for x in range(0, 64, 12):
            wx = (x + shift + (y % 12)) % 64
            for dx in range(5):
                img.put((wx + dx) % 64, y, (38, 108, 126, 255))
            img.put((wx + 2) % 64, y, (84, 158, 172, 255))
    return img


def _aux_el_signal(phase: int) -> Image:
    """Blinking El station wayside signal tile."""
    img = _lid_el_track()
    # Signal mast & lamp housing mounted beside east girder
    img.fill_rect(50, 20, 12, 24, (28, 32, 38, 255))
    img.draw_rect(50, 20, 12, 24, (84, 92, 104, 255))
    top_light = (64, 238, 112, 255) if phase == 0 else (28, 72, 40, 255)
    bot_light = (248, 176, 48, 255) if phase == 1 else (76, 52, 20, 255)
    img.fill_circle(56, 26, 3.0, top_light)
    img.fill_circle(56, 38, 3.0, bot_light)
    return img


def _side_lower_wacker_wall() -> Image:
    """Concrete tunnel wall with sodium-vapor amber strip lighting & structural ribs."""
    img = _noise_tex(64, 64, (84, 86, 90, 255), 6, 210)
    # Formwork horizontal joints
    for y in (10, 24, 38, 52):
        img.fill_rect(0, y, 64, 1, (60, 62, 66, 255))
    # Ceiling haunch & bottom Jersey barrier kickplate
    img.fill_rect(0, 0, 64, 8, (64, 66, 72, 255))
    img.fill_rect(0, 8, 64, 2, (42, 44, 48, 255))
    img.fill_rect(0, 56, 64, 8, (108, 108, 104, 255))
    for x in range(0, 64, 8):
        img.fill_rect(x, 58, 4, 4, (226, 176, 42, 255))
        img.fill_rect(x + 4, 58, 4, 4, (32, 34, 38, 255))
    # Sodium-vapor amber strip light fixture & warm downward wash
    for dy in range(18):
        alpha = int(84 * (1.0 - dy / 18.0))
        img.fill_rect(8, 18 + dy, 48, 1, (255, 168, 48, alpha), blend=True)
    img.fill_rect(8, 12, 48, 6, (40, 44, 50, 255))
    img.fill_rect(10, 14, 44, 3, (255, 198, 72, 255))
    img.fill_rect(12, 15, 40, 1, (255, 244, 176, 255))
    # Structural concrete ribs on left & right edges
    for rx in (0, 57):
        img.fill_rect(rx, 0, 7, 64, (98, 100, 104, 255))
        img.fill_rect(rx + 1, 0, 2, 64, (124, 126, 130, 255))
        img.fill_rect(rx + 6, 0, 1, 64, (52, 54, 58, 255))
    return img


def _side_precinct_brick(lantern_phase: int = 0) -> Image:
    """18th District brick police station facade with blue globe lantern."""
    img = _noise_tex(64, 64, (124, 52, 42, 255), 8, 220)
    for y in range(0, 64, 4):
        img.fill_rect(0, y, 64, 1, (86, 36, 30, 255))
        off = 4 if (y // 4) % 2 else 0
        for x in range(off, 64, 8):
            img.fill_rect(x, y, 1, 4, (92, 40, 34, 255))
    # Limestone cornice, sill & station lintel
    img.fill_rect(0, 0, 64, 6, (176, 170, 154, 255))
    img.fill_rect(0, 6, 64, 2, (112, 106, 94, 255))
    img.fill_rect(0, 59, 64, 5, (148, 142, 128, 255))
    # Central recessed precinct entry + limestone header
    img.fill_rect(18, 14, 28, 8, (176, 170, 154, 255))
    img.draw_rect(18, 14, 28, 8, (96, 90, 80, 255))
    draw_text(img, "18TH", 32, 15, 1, 1, (32, 48, 84, 255), center=True)
    img.fill_rect(21, 22, 22, 37, (28, 34, 46, 255))
    img.fill_rect(23, 24, 8, 16, (186, 218, 244, 255))
    img.fill_rect(33, 24, 8, 16, (186, 218, 244, 255))
    # Flanking barred windows
    for wx in (4, 48):
        img.fill_rect(wx, 18, 12, 22, (24, 28, 36, 255))
        img.fill_rect(wx + 2, 20, 8, 18, (214, 184, 104, 255) if wx == 4 else (58, 96, 134, 255))
        for bx in range(wx + 3, wx + 10, 3):
            img.fill_rect(bx, 18, 1, 22, (46, 52, 62, 255))
    # Iconic CPD blue globe lantern on wrought-iron bracket
    img.fill_rect(42, 31, 6, 2, (28, 32, 38, 255))
    glow = (64, 184, 255, 110) if lantern_phase != 1 else (112, 224, 255, 150)
    globe = (54, 158, 248, 255) if lantern_phase != 2 else (36, 116, 208, 255)
    core = (182, 238, 255, 255) if lantern_phase != 2 else (120, 198, 248, 255)
    img.fill_circle(51, 29, 7.0, glow, blend=True)
    img.fill_circle(51, 29, 4.0, globe)
    img.fill_circle(50, 28, 1.8, core)
    return img


def _side_blues_club(neon_phase: int = 0) -> Image:
    """Bronzeville dark brick + neon blue/magenta blues club marquee ('BLUES')."""
    img = _noise_tex(64, 64, (58, 34, 38, 255), 6, 230)
    for y in range(0, 64, 4):
        img.fill_rect(0, y, 64, 1, (38, 22, 26, 255))
        off = 4 if (y // 4) % 2 else 0
        for x in range(off, 64, 8):
            img.fill_rect(x, y, 1, 4, (42, 24, 28, 255))
    # Lower club entrance & warm amber glass doors
    img.fill_rect(0, 56, 64, 8, (42, 40, 44, 255))
    img.fill_rect(18, 28, 28, 36, (22, 20, 28, 255))
    img.fill_rect(21, 31, 10, 22, (218, 134, 58, 255))
    img.fill_rect(33, 31, 10, 22, (218, 134, 58, 255))
    # Side display posters
    for px in (5, 50):
        img.fill_rect(px, 32, 9, 14, (28, 36, 58, 255))
        img.draw_rect(px, 32, 9, 14, (198, 64, 152, 255))
    # Neon marquee fascia (y=4..22)
    img.fill_rect(2, 4, 60, 18, (16, 14, 26, 255))
    mag = (242, 62, 186, 255) if neon_phase != 1 else (140, 38, 112, 255)
    cyn = (68, 226, 255, 255) if neon_phase != 2 else (42, 146, 182, 255)
    img.draw_rect(2, 4, 60, 18, mag)
    img.draw_rect(4, 6, 56, 14, cyn)
    draw_text(img, "BLUES", 32, 9, 1, 1, cyn, (186, 246, 255, 255), outline=(10, 10, 18, 255), center=True)
    return img


def _side_pilsen_viaduct() -> Image:
    """Weathered Pilsen stone/brick rail viaduct arch & warehouse corrugated door."""
    img = _noise_tex(64, 64, (118, 72, 54, 255), 8, 240)
    for y in range(0, 64, 4):
        img.fill_rect(0, y, 64, 1, (82, 50, 38, 255))
    # Top steel viaduct girder cap & limestone arch voussoirs
    img.fill_rect(0, 0, 64, 5, (64, 70, 78, 255))
    img.fill_rect(0, 5, 64, 11, (132, 126, 114, 255))
    for x in range(0, 64, 8):
        img.fill_rect(x, 5, 1, 11, (88, 82, 74, 255))
    # Corrugated steel warehouse roll-up door inside stone piers
    img.fill_rect(10, 16, 44, 48, (32, 34, 38, 255))
    img.fill_rect(12, 18, 40, 46, (104, 110, 118, 255))
    for dy in range(20, 64, 4):
        img.fill_rect(12, dy, 40, 1, (68, 74, 82, 255))
        img.fill_rect(12, dy + 1, 40, 1, (134, 140, 148, 255))
    # Rust weathering near bottom of door
    for y in range(50, 64):
        a = int(120 * (y - 50) / 14.0)
        img.fill_rect(12, y, 40, 1, (112, 56, 30, a), blend=True)
    img.fill_rect(26, 56, 12, 3, (224, 178, 54, 255))  # handle/latch bar
    return img


def _side_scrapyard_fence() -> Image:
    """Corrugated rusty tin & scrapyard wall."""
    img = _noise_tex(64, 64, (92, 96, 102, 255), 7, 250)
    # Alternating corrugated sheet metal ribs & oxidized rust panels
    panel_tints = [(118, 66, 42), (88, 94, 100), (132, 74, 40), (76, 82, 88)]
    for x in range(64):
        p_idx = x // 16
        base = panel_tints[p_idx]
        rib = 18 if (x % 4) in (0, 1) else -16
        noise = (_h(x, 19, 251) % 9) - 4
        for y in range(6, 64):
            rust_patch = 14 if (_h(x // 2, y // 3, 252) % 7 == 0) else 0
            c = rgb(base[0] + rib + noise + rust_patch, base[1] + rib + noise, base[2] + rib + noise - rust_patch // 2)
            img.put(x, y, c)
    # Top timber beam & barbed wire strands
    img.fill_rect(0, 0, 64, 6, (28, 30, 34, 255))
    img.fill_rect(0, 2, 64, 1, (148, 156, 166, 255))
    img.fill_rect(0, 4, 64, 1, (124, 130, 140, 255))
    for bx in range(4, 64, 10):
        img.draw_line(bx - 1, 1, bx + 1, 5, (186, 194, 204, 255))
    img.fill_rect(0, 6, 64, 3, (64, 46, 34, 255))
    img.fill_rect(0, 56, 64, 8, (56, 48, 42, 255))
    # Yellow/black scrapyard warning sign
    img.fill_rect(22, 22, 20, 10, (228, 180, 44, 255))
    img.draw_rect(22, 22, 20, 10, (24, 24, 26, 255))
    img.fill_rect(25, 25, 14, 2, (24, 24, 26, 255))
    img.fill_rect(25, 28, 10, 2, (24, 24, 26, 255))
    return img


def _side_bridgehouse() -> Image:
    """Chicago limestone bascule bridge tender tower."""
    img = _noise_tex(64, 64, (166, 158, 140, 255), 6, 260)
    # Verdigris copper Beaux-Arts cornice & parapet
    img.fill_rect(0, 0, 64, 8, (66, 114, 98, 255))
    img.fill_rect(0, 8, 64, 2, (42, 74, 64, 255))
    # Rusticated limestone lower plinth
    img.fill_rect(0, 48, 64, 16, (132, 124, 110, 255))
    for y in range(12, 64, 8):
        img.fill_rect(0, y, 64, 1, (112, 104, 92, 255))
    # Wide tender control-room bay windows
    img.fill_rect(8, 15, 48, 28, (98, 90, 78, 255))
    img.fill_rect(10, 17, 44, 24, (24, 30, 42, 255))
    for mx in (24, 39):
        img.fill_rect(mx, 17, 2, 24, (152, 144, 128, 255))
    # Warm amber control booth glow
    img.fill_rect(12, 19, 11, 20, (234, 188, 92, 255))
    img.fill_rect(27, 19, 11, 20, (214, 168, 82, 255))
    img.fill_rect(42, 19, 10, 20, (78, 134, 156, 255))
    # Stone bridge medallion below bay
    img.fill_circle(32, 55, 4.0, (176, 168, 150, 255))
    img.fill_circle(32, 55, 2.0, (88, 82, 72, 255))
    return img


def _lid_lower_wacker_road() -> Image:
    """Dark concrete subterranean roadway with double yellow line & pillar bases."""
    img = _noise_tex(64, 64, (46, 48, 52, 255), 5, 270)
    # Concrete slab seams
    for k in (0, 32):
        img.fill_rect(0, k, 64, 1, (34, 36, 40, 255))
        img.fill_rect(k, 0, 1, 64, (36, 38, 42, 255))
    # Double yellow centerline
    img.fill_rect(30, 0, 2, 64, (226, 176, 46, 255))
    img.fill_rect(33, 0, 2, 64, (226, 176, 46, 255))
    # Structural concrete pillar plinths along outer curb shoulders
    for px in (2, 54):
        img.fill_rect(px, 24, 8, 16, (94, 96, 100, 255))
        img.draw_rect(px, 24, 8, 16, (28, 30, 34, 255))
        img.fill_rect(px + 1, 25, 6, 3, (228, 178, 46, 255))
        img.fill_rect(px + 1, 36, 6, 3, (228, 178, 46, 255))
    return img


def _lid_bridge_grate() -> Image:
    """Open-grid steel bascule drawbridge deck with yellow caution stripes."""
    img = _noise_tex(64, 64, (36, 48, 58, 255), 4, 280)
    steel = (104, 112, 124, 255)
    steel_hi = (146, 156, 170, 255)
    # Steel grate lattice
    for y in range(0, 64, 4):
        img.fill_rect(6, y, 52, 1, steel)
    for x in range(6, 58, 4):
        img.fill_rect(x, 0, 1, 64, steel_hi if x % 8 == 0 else steel)
    # Center bascule leaf joint plate
    img.fill_rect(6, 30, 52, 4, (74, 80, 90, 255))
    img.fill_rect(6, 31, 52, 1, steel_hi)
    # Outer caution curbs (yellow/black diagonal hazard blocks)
    for cx in (0, 58):
        img.fill_rect(cx, 0, 6, 64, (228, 180, 44, 255))
        for y in range(0, 64, 8):
            img.fill_rect(cx + 1, y, 4, 4, (26, 28, 32, 255))
    return img


def _lid_lsd_asphalt() -> Image:
    """Wide Lake Shore Drive coastal highway asphalt with crisp dashed lanes & shoulder."""
    img = _noise_tex(64, 64, (40, 44, 52, 255), 5, 290)
    # Subtle lane tire wear
    for lx in (13, 30, 47):
        img.fill_rect(lx - 3, 0, 6, 64, (34, 38, 46, 255))
    # Left white edge line & right lakefront yellow/concrete shoulder
    img.fill_rect(3, 0, 2, 64, (226, 228, 224, 255))
    img.fill_rect(55, 0, 2, 64, (232, 184, 52, 255))
    img.fill_rect(57, 0, 7, 64, (118, 120, 118, 255))
    # Crisp dashed multi-lane dividers
    for y in range(4, 64, 16):
        img.fill_rect(21, y, 2, 10, (228, 230, 224, 255))
        img.fill_rect(38, y, 2, 10, (228, 230, 224, 255))
    return img


def _lid_lsd_scurve() -> Image:
    """Angled/chevron highway lane markings for the Drive S-curve."""
    img = _noise_tex(64, 64, (40, 44, 52, 255), 5, 300)
    # Outer edge lines
    img.fill_rect(3, 0, 2, 64, (226, 228, 224, 255))
    img.fill_rect(57, 0, 2, 64, (232, 184, 52, 255))
    # Diagonal S-curve white lane dashes & bright amber chevron warning bars
    for k in range(0, 64, 16):
        img.draw_line(16, k, 28, k + 10, (228, 230, 224, 255), thickness=2)
        img.draw_line(36, k, 48, k + 10, (228, 230, 224, 255), thickness=2)
    # Center painted chevron gore markings
    for cy in (8, 26, 44):
        img.draw_line(26, cy + 6, 32, cy, (236, 188, 52, 255), thickness=2)
        img.draw_line(32, cy, 38, cy + 6, (236, 188, 52, 255), thickness=2)
    return img


def _lid_scrapyard_dirt() -> Image:
    """Gritty Western Ave scrapyard oil-stained gravel & tire tracks."""
    img = _noise_tex(64, 64, (92, 80, 66, 255), 11, 310)
    # Scattered gravel stones
    for i in range(40):
        gx = _h(i, 1, 311) % 62
        gy = _h(i, 2, 311) % 62
        col = (122, 108, 92, 255) if i % 2 == 0 else (64, 56, 46, 255)
        img.fill_rect(gx, gy, 2, 2, col)
    # Twin muddy tire ruts
    for tx in (14, 40):
        img.fill_rect(tx, 0, 9, 64, (64, 54, 44, 255))
        img.fill_rect(tx + 2, 0, 5, 64, (50, 42, 34, 255))
    # Oil stain puddles
    img.fill_ellipse(28, 24, 10, 7, (24, 22, 26, 190), blend=True)
    img.fill_ellipse(27, 23, 5, 3, (46, 54, 66, 140), blend=True)
    img.fill_ellipse(44, 48, 7, 5, (28, 24, 24, 175), blend=True)
    return img


def _lid_plaza_brick() -> Image:
    """Near North / Bronzeville patterned brick plaza sidewalk."""
    img = _noise_tex(64, 64, (144, 84, 66, 255), 7, 320)
    # Basketweave / herringbone brick plaza pattern
    for y in range(0, 64, 8):
        img.fill_rect(0, y, 64, 1, (92, 54, 44, 255))
        off = 4 if (y // 8) % 2 else 0
        for x in range(off, 64, 8):
            img.fill_rect(x, y, 1, 8, (92, 54, 44, 255))
            if (x + y) % 16 == 0:
                img.fill_rect(x + 2, y + 2, 5, 5, (158, 98, 76, 255))
    # Limestone plaza border trim
    img.draw_rect(0, 0, 64, 64, (166, 158, 144, 255))
    img.draw_rect(2, 2, 60, 60, (124, 118, 108, 255))
    # Ornamental cast-iron plaza medallion in center
    img.fill_circle(32, 32, 7.0, (54, 58, 64, 255))
    img.fill_circle(32, 32, 4.0, (84, 88, 96, 255))
    return img


def generate_tiles(tiles_dir: Path, *, overwrite: bool = False) -> list[str]:
    """Generate all 64x64 side, lid, and aux tiles plus manifest.json."""
    tiles_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    side_specs = [
        ("side_loop_limestone.png", _side_loop_limestone(), False),
        ("side_loop_granite.png", _side_loop_granite(), False),
        ("side_brick_threeflat.png", _side_brick_threeflat(), False),
        ("side_wabash_diner.png", _side_wabash_diner(0), False),
        ("side_mart_artdeco.png", _side_mart_artdeco(), False),
        ("side_el_viaduct.png", _side_el_viaduct(), False),
        ("side_el_column.png", _side_el_column(), True),
        ("side_chainlink_fence.png", _side_chainlink_fence(), True),
        ("side_alley_brick.png", _side_alley_brick(), False),
        ("side_lower_wacker_wall.png", _side_lower_wacker_wall(), False),
        ("side_precinct_brick.png", _side_precinct_brick(0), False),
        ("side_blues_club.png", _side_blues_club(0), False),
        ("side_pilsen_viaduct.png", _side_pilsen_viaduct(), False),
        ("side_scrapyard_fence.png", _side_scrapyard_fence(), False),
        ("side_bridgehouse.png", _side_bridgehouse(), False),
    ]
    lid_specs = [
        ("lid_road_ns.png", _lid_road(True, False), False),
        ("lid_road_ew.png", _lid_road(False, False), False),
        ("lid_wabash_oneway.png", _lid_road(True, True), False),
        ("lid_crosswalk.png", _lid_crosswalk(), False),
        ("lid_sidewalk.png", _lid_sidewalk(), False),
        ("lid_alley_cobble.png", _lid_alley_cobble(), False),
        ("lid_el_track.png", _lid_el_track(), True),
        ("lid_el_platform.png", _lid_el_platform(), False),
        ("lid_roof_limestone.png", _lid_roof_limestone(), False),
        ("lid_roof_tar_gravel.png", _lid_roof_tar_gravel(), False),
        ("lid_roof_mart_skylight.png", _lid_roof_mart_skylight(), False),
        ("lid_water.png", _lid_water(0), False),
        ("lid_lower_wacker_road.png", _lid_lower_wacker_road(), False),
        ("lid_bridge_grate.png", _lid_bridge_grate(), False),
        ("lid_lsd_asphalt.png", _lid_lsd_asphalt(), False),
        ("lid_lsd_scurve.png", _lid_lsd_scurve(), False),
        ("lid_scrapyard_dirt.png", _lid_scrapyard_dirt(), False),
        ("lid_plaza_brick.png", _lid_plaza_brick(), False),
    ]
    aux_specs = [
        ("aux_water_1.png", _lid_water(1), False),
        ("aux_water_2.png", _lid_water(2), False),
        ("aux_water_3.png", _lid_water(3), False),
        ("aux_diner_neon_1.png", _side_wabash_diner(1), False),
        ("aux_diner_neon_2.png", _side_wabash_diner(2), False),
        ("aux_el_signal_1.png", _aux_el_signal(0), True),
        ("aux_el_signal_2.png", _aux_el_signal(1), True),
        ("aux_blues_neon_1.png", _side_blues_club(1), False),
        ("aux_blues_neon_2.png", _side_blues_club(2), False),
        ("aux_precinct_lantern_1.png", _side_precinct_brick(1), False),
        ("aux_precinct_lantern_2.png", _side_precinct_brick(2), False),
    ]
    # Landmark & neighbourhood tiles go after the originals so existing indices never move.
    side_specs += landmark_side_specs()
    lid_specs += landmark_lid_specs()
    aux_specs += landmark_aux_specs()

    manifest = {"tile_dim": 64, "side": [], "lid": [], "aux": [], "animations": []}
    for bank, specs in (("side", side_specs), ("lid", lid_specs), ("aux", aux_specs)):
        for idx, (fname, img, has_alpha) in enumerate(specs):
            p = tiles_dir / fname
            img.write_png(p, overwrite=overwrite)
            written.append(str(p))
            manifest[bank].append({"index": idx, "file": fname, "has_alpha": has_alpha})

    manifest["animations"] = [
        {"name": "water_ripples", "which": "lid", "tile": 11, "speed": 6, "frames": [0, 1, 2]},
        {"name": "diner_neon", "which": "side", "tile": 3, "speed": 5, "frames": [3, 4]},
        {"name": "el_signal", "which": "lid", "tile": 6, "speed": 8, "frames": [5, 6]},
        {"name": "blues_neon", "which": "side", "tile": 11, "speed": 6, "frames": [7, 8]},
        {"name": "precinct_lantern", "which": "side", "tile": 10, "speed": 8, "frames": [9, 10]},
    ]
    index = {bank: {e["file"]: e["index"] for e in manifest[bank]} for bank in ("side", "lid", "aux")}
    for name, bank, tile_file, speed, frame_files in LANDMARK_ANIMATIONS:
        manifest["animations"].append({
            "name": name,
            "which": bank,
            "tile": index[bank][tile_file],
            "speed": speed,
            "frames": [index["aux"][f] for f in frame_files],
        })
    # The manifest is derived entirely from the lists above, so keep it in step
    # with them even when existing PNGs are preserved.
    write_text_file(tiles_dir / "manifest.json", json.dumps(manifest, indent=2) + "\n", overwrite=True)
    return written
