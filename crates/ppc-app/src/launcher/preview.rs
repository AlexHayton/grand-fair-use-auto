//! Live cartridge thumbnails for the All-Stars launcher.
//!
//! - Card 1 (Windy City '93): decodes the repository's original `F_LOGO0.png`
//!   and `F_LOWER0.png` embedded at compile time (zero external files needed).
//! - External packs (Cards 2..4 & Custom): renders a `320×200` downtown
//!   tile-atlas + vehicle-sprite snapshot and optional front-end banner
//!   strictly from the user's own local files on disk/cache.

use std::io::Cursor;

use egui::{Color32, ColorImage};
use ppc_assets::packs::DetectedPack;
use ppc_assets::{AssetSource, Dataset, level};
use ppc_formats::cmp::{Cmp, Face, GroundType, MAP_DIM, MAP_LAYERS};
use ppc_formats::screen;
use ppc_formats::style::{Style, TILE_DIM, TileKind};
use ppc_render::sprites::{SpriteColours, sprite_palette};
use ppc_render::style_tables::StyleTables;

const WINDY_LOGO_PNG: &[u8] =
    include_bytes!("../../../../campaigns/windy_city/src/menu/F_LOGO0.png");
const WINDY_LOWER_PNG: &[u8] =
    include_bytes!("../../../../campaigns/windy_city/src/menu/F_LOWER0.png");
const LAUNCHER_BACKDROP_PNG: &[u8] = include_bytes!("../../../../assets/launcher/backdrop.png");

const THUMB_BLOCKS_W: usize = 40;
const THUMB_BLOCKS_H: usize = 25;
const BLOCK_PX: usize = 8;
pub const THUMB_W: usize = THUMB_BLOCKS_W * BLOCK_PX; // 320
pub const THUMB_H: usize = THUMB_BLOCKS_H * BLOCK_PX; // 200

/// Pre-decoded CPU preview images staged for GPU upload.
#[derive(Clone)]
pub struct PackPreview {
    pub city_thumb: Option<ColorImage>,
    pub logo_banner: Option<ColorImage>,
}

fn decode_png_image(bytes: &[u8]) -> Option<ColorImage> {
    let mut decoder = png::Decoder::new(Cursor::new(bytes));
    decoder.set_transformations(png::Transformations::EXPAND | png::Transformations::STRIP_16);
    let mut reader = decoder.read_info().ok()?;
    let buf_size = reader.output_buffer_size()?;
    let mut buf = vec![0u8; buf_size];
    let info = reader.next_frame(&mut buf).ok()?;
    let w = info.width as usize;
    let h = info.height as usize;
    let data = &buf[..info.buffer_size()];
    match info.color_type {
        png::ColorType::Rgba => Some(ColorImage::from_rgba_unmultiplied([w, h], data)),
        png::ColorType::Rgb => Some(ColorImage::from_rgb([w, h], data)),
        png::ColorType::GrayscaleAlpha => {
            let pixels = data
                .as_chunks::<2>()
                .0
                .iter()
                .map(|p| Color32::from_rgba_unmultiplied(p[0], p[0], p[0], p[1]))
                .collect();
            Some(ColorImage::new([w, h], pixels))
        }
        png::ColorType::Grayscale => {
            let pixels = data.iter().map(|&v| Color32::from_gray(v)).collect();
            Some(ColorImage::new([w, h], pixels))
        }
        png::ColorType::Indexed => None,
    }
}

/// Built-in cover art for Card 1 (`Windy City '93`), embedded directly from our
/// original campaign assets.
pub fn embedded_windy_cover() -> PackPreview {
    PackPreview {
        city_thumb: decode_png_image(WINDY_LOWER_PNG),
        logo_banner: decode_png_image(WINDY_LOGO_PNG),
    }
}

/// Embedded full-screen nocturnal Chicago street-scene backdrop for the launcher.
pub fn embedded_launcher_backdrop() -> Option<ColorImage> {
    decode_png_image(LAUNCHER_BACKDROP_PNG)
}

/// Generate a live thumbnail preview from the user's own local pack files.
pub fn generate_pack_preview(src: &dyn AssetSource, pack: &DetectedPack) -> PackPreview {
    let logo_banner = load_local_logo(src, pack.dataset);
    let city_thumb = build_downtown_snapshot(src, pack);
    PackPreview {
        city_thumb,
        logo_banner,
    }
}

fn load_local_logo(src: &dyn AssetSource, ds: Dataset) -> Option<ColorImage> {
    let dir = ds.base_dir();
    let stems: &[&str] = match ds {
        Dataset::London61 => &["F_LOGOE0", "F_LOGO0"],
        _ => &["F_LOGO0"],
    };
    let pal = src
        .read(&format!("{dir}/F_PAL.RAW"))
        .ok()
        .and_then(|b| screen::parse_palette(&b).ok());
    for stem in stems {
        if let Some(pal) = pal.as_ref()
            && let Ok(rat) = src.read(&format!("{dir}/{stem}.RAT"))
            && let Ok(img) = screen::parse_rat(&rat, stem)
        {
            let pixels = img
                .pixels
                .iter()
                .map(|&v| {
                    let [r, g, b] = pal[usize::from(v)].map(|c| (c & 0xfc) | (c >> 6));
                    Color32::from_rgb(r, g, b)
                })
                .collect();
            return Some(ColorImage::new([img.width, img.height], pixels));
        }

        if let Ok(raw) = src.read(&format!("{dir}/{stem}.RAW"))
            && let Ok(img) = screen::parse_raw(&raw, stem)
        {
            let pixels = img
                .pixels
                .iter()
                .map(|&[r, g, b]| Color32::from_rgb(r, g, b))
                .collect();
            return Some(ColorImage::new([img.width, img.height], pixels));
        }
    }
    None
}

fn focal_block(src: &dyn AssetSource, pack: &DetectedPack) -> (usize, usize) {
    if let Some(section_id) = pack.primary_section
        && let Ok(files) = level::find(src, pack.dataset, section_id)
        && let Some(player) = files
            .mission
            .decls
            .iter()
            .find(|d| d.kind.eq_ignore_ascii_case("PLAYER"))
    {
        let bx =
            (player.pos[0].max(0) as usize).clamp(THUMB_BLOCKS_W / 2, MAP_DIM - THUMB_BLOCKS_W / 2);
        let by =
            (player.pos[1].max(0) as usize).clamp(THUMB_BLOCKS_H / 2, MAP_DIM - THUMB_BLOCKS_H / 2);
        return (bx, by);
    }
    (128, 128)
}

fn build_downtown_snapshot(src: &dyn AssetSource, pack: &DetectedPack) -> Option<ColorImage> {
    let map_path = pack.primary_map.as_deref()?;
    let (cmp, _, style) = level::load_map(src, map_path, pack.dataset).ok()?;
    let tables = StyleTables::new(&style);
    let (cx, cy) = focal_block(src, pack);
    let start_bx = cx
        .saturating_sub(THUMB_BLOCKS_W / 2)
        .min(MAP_DIM - THUMB_BLOCKS_W);
    let start_by = cy
        .saturating_sub(THUMB_BLOCKS_H / 2)
        .min(MAP_DIM - THUMB_BLOCKS_H);

    let mut pixels = vec![Color32::from_rgb(12, 16, 24); THUMB_W * THUMB_H];
    render_tile_window(&cmp, &style, &tables, start_bx, start_by, &mut pixels);
    stamp_local_cars(&cmp, &style, &tables, start_bx, start_by, &mut pixels);
    apply_subtle_vignette(&mut pixels);

    Some(ColorImage::new([THUMB_W, THUMB_H], pixels))
}

fn rotate_uv(x: usize, y: usize, rot: u8) -> (usize, usize) {
    let max = BLOCK_PX - 1;
    match rot & 3 {
        0 => (x, y),
        1 => (y, max - x),
        2 => (max - x, max - y),
        _ => (max - y, x),
    }
}

fn fallback_rgb(ground: Option<GroundType>) -> [u8; 3] {
    match ground {
        Some(GroundType::Water) => [18, 44, 78],
        Some(GroundType::Road) => [54, 58, 66],
        Some(GroundType::Pavement) => [92, 92, 98],
        Some(GroundType::Field) => [44, 78, 42],
        Some(GroundType::Building) => [118, 110, 102],
        _ => [16, 20, 28],
    }
}

fn render_tile_window(
    cmp: &Cmp,
    style: &Style,
    tables: &StyleTables,
    start_bx: usize,
    start_by: usize,
    pixels: &mut [Color32],
) {
    let step = TILE_DIM / BLOCK_PX; // 8
    let mut heights = [0u8; THUMB_BLOCKS_W * THUMB_BLOCKS_H];
    for ly in 0..THUMB_BLOCKS_H {
        for lx in 0..THUMB_BLOCKS_W {
            let bx = start_bx + lx;
            let by = start_by + ly;
            let mut top_z = 0usize;
            for z in (0..MAP_LAYERS).rev() {
                if let Some(b) = cmp.block(bx, by, z)
                    && b.face(Face::Lid) != 0
                {
                    top_z = z;
                    break;
                }
            }
            heights[ly * THUMB_BLOCKS_W + lx] = top_z as u8;
        }
    }

    for ly in 0..THUMB_BLOCKS_H {
        for lx in 0..THUMB_BLOCKS_W {
            let bx = start_bx + lx;
            let by = start_by + ly;
            let top_z = heights[ly * THUMB_BLOCKS_W + lx] as usize;
            let east_lower =
                lx + 1 < THUMB_BLOCKS_W && (heights[ly * THUMB_BLOCKS_W + lx + 1] as usize) < top_z;
            let south_lower = ly + 1 < THUMB_BLOCKS_H
                && (heights[(ly + 1) * THUMB_BLOCKS_W + lx] as usize) < top_z;

            let shade = match top_z {
                0 => 0.88_f32,
                1 => 0.95,
                2 => 1.02,
                3 => 1.07,
                _ => 1.12,
            };

            let fallback = fallback_rgb(cmp.block(bx, by, top_z).map(|b| b.ground_type()));
            let mut block_rgb = [[fallback; BLOCK_PX]; BLOCK_PX];
            let mut resolved = [[false; BLOCK_PX]; BLOCK_PX];
            let mut remaining = BLOCK_PX * BLOCK_PX;

            for z in (0..=top_z).rev() {
                if remaining == 0 {
                    break;
                }
                let Some(b) = cmp.block(bx, by, z) else {
                    continue;
                };
                let lid = b.face(Face::Lid) as usize;
                if lid == 0 {
                    continue;
                }
                let Some(tile) = style.tile_linear(TileKind::Lid, lid) else {
                    continue;
                };
                let (ax, ay) = ppc_render::style_tables::atlas_origin(tile);
                let remap = (b.remap() as usize).min(3);
                let pal_idx = tables
                    .tile_palettes
                    .get(tile)
                    .map_or(0, |r| usize::from(r[remap]));
                let Some(pal) = tables.palettes.get(pal_idx) else {
                    continue;
                };
                let rot = b.lid_rotation() & 3;
                let flat = b.is_flat();

                for sy in 0..BLOCK_PX {
                    for sx in 0..BLOCK_PX {
                        if resolved[sy][sx] {
                            continue;
                        }
                        let (u, v) = rotate_uv(sx, sy, rot);
                        let mut sum = [0u32; 3];
                        let mut count = 0u32;
                        for oy in [step / 4, (step * 3) / 4] {
                            let row_off =
                                (ay + v * step + oy) * ppc_render::style_tables::ATLAS_WIDTH + ax;
                            for ox in [step / 4, (step * 3) / 4] {
                                let idx = tables.atlas[row_off + u * step + ox];
                                if flat && idx == 0 {
                                    continue;
                                }
                                let rgba = pal[usize::from(idx)];
                                sum[0] += u32::from(rgba[0]);
                                sum[1] += u32::from(rgba[1]);
                                sum[2] += u32::from(rgba[2]);
                                count += 1;
                            }
                        }
                        if let Some(n) = std::num::NonZeroU32::new(count) {
                            block_rgb[sy][sx] =
                                [(sum[0] / n) as u8, (sum[1] / n) as u8, (sum[2] / n) as u8];
                            resolved[sy][sx] = true;
                            remaining -= 1;
                        }
                    }
                }
            }

            let base_px = lx * BLOCK_PX;
            let base_py = ly * BLOCK_PX;
            for (sy, row) in block_rgb.iter().enumerate() {
                let row_idx = (base_py + sy) * THUMB_W + base_px;
                let south_edge = south_lower && sy >= BLOCK_PX - 2;
                for (sx, rgb) in row.iter().enumerate() {
                    let edge_dark = if south_edge || (east_lower && sx >= BLOCK_PX - 2) {
                        0.60
                    } else {
                        1.0
                    };
                    let m = shade * edge_dark;
                    pixels[row_idx + sx] = Color32::from_rgb(
                        (f32::from(rgb[0]) * m).clamp(0.0, 255.0) as u8,
                        (f32::from(rgb[1]) * m).clamp(0.0, 255.0) as u8,
                        (f32::from(rgb[2]) * m).clamp(0.0, 255.0) as u8,
                    );
                }
            }
        }
    }
}

fn stamp_local_cars(
    cmp: &Cmp,
    style: &Style,
    tables: &StyleTables,
    start_bx: usize,
    start_by: usize,
    pixels: &mut [Color32],
) {
    // Collect up to 3 road-level positions inside the window; fallback to showcase positions.
    let mut spots: Vec<(f32, f32, f32)> = Vec::new();
    for ly in (4..THUMB_BLOCKS_H.saturating_sub(4)).step_by(3) {
        for lx in (6..THUMB_BLOCKS_W.saturating_sub(6)).step_by(5) {
            if let Some(b) = cmp.block(start_bx + lx, start_by + ly, 0)
                && b.ground_type() == GroundType::Road
            {
                let angle = match spots.len() {
                    0 => 0.15,
                    1 => std::f32::consts::FRAC_PI_2,
                    _ => -0.25,
                };
                spots.push((
                    (lx * BLOCK_PX + BLOCK_PX / 2) as f32,
                    (ly * BLOCK_PX + BLOCK_PX / 2) as f32,
                    angle,
                ));
                if spots.len() >= 3 {
                    break;
                }
            }
        }
        if spots.len() >= 3 {
            break;
        }
    }
    if spots.is_empty() {
        spots = vec![
            (THUMB_W as f32 * 0.30, THUMB_H as f32 * 0.68, 0.25),
            (THUMB_W as f32 * 0.52, THUMB_H as f32 * 0.56, -0.35),
            (THUMB_W as f32 * 0.72, THUMB_H as f32 * 0.70, 1.35),
        ];
    }

    let total_cars = style.cars.len();
    if total_cars == 0 {
        return;
    }
    let indices = [
        0,
        (total_cars / 3).min(total_cars - 1),
        ((total_cars * 2) / 3).min(total_cars - 1),
    ];

    for (slot, (cx, cy, angle)) in spots.into_iter().enumerate() {
        let car_idx = indices[slot % indices.len()];
        let Some(car) = style.cars.get(car_idx) else {
            continue;
        };
        let Some(sprite_idx) = style.car_sprite(car) else {
            continue;
        };
        let Some(img) = style.sprite(sprite_idx) else {
            continue;
        };
        let remap = ((slot * 3 + 1) % 12).max(1) as u8;
        let pal_idx = sprite_palette(
            style,
            sprite_idx,
            SpriteColours::Car {
                car: car_idx,
                remap,
            },
        ) as usize;
        let Some(pal) = tables.palettes.get(pal_idx) else {
            continue;
        };

        // Draw car sprite at 0.55x source pixels so it sits crisply on the 8px/block grid.
        let scale = 0.55_f32;
        let sw = img.width as f32 * scale;
        let sh = img.height as f32 * scale;
        let bound = (sw.hypot(sh) * 0.6).ceil() as i32;
        let (sin_a, cos_a) = angle.sin_cos();

        for dy in -bound..=bound {
            for dx in -bound..=bound {
                let px = cx as i32 + dx;
                let py = cy as i32 + dy;
                if px < 0 || py < 0 || px >= THUMB_W as i32 || py >= THUMB_H as i32 {
                    continue;
                }
                let rx = (dx as f32 * cos_a + dy as f32 * sin_a) / scale + img.width as f32 * 0.5;
                let ry = (-dx as f32 * sin_a + dy as f32 * cos_a) / scale + img.height as f32 * 0.5;
                if rx < 0.0 || ry < 0.0 || rx >= img.width as f32 || ry >= img.height as f32 {
                    continue;
                }
                let ci = img.pixel(rx as usize, ry as usize);
                if ci == 0 {
                    continue;
                }
                // Drop shadow slightly down-right before car body.
                let sh_x = px + 2;
                let sh_y = py + 2;
                if sh_x >= 0 && sh_y >= 0 && sh_x < THUMB_W as i32 && sh_y < THUMB_H as i32 {
                    let idx = sh_y as usize * THUMB_W + sh_x as usize;
                    let bg = pixels[idx];
                    pixels[idx] = Color32::from_rgb(bg.r() / 2, bg.g() / 2, bg.b() / 2);
                }
                let [r, g, b, _] = pal[usize::from(ci)];
                pixels[py as usize * THUMB_W + px as usize] = Color32::from_rgb(r, g, b);
            }
        }
    }
}

fn apply_subtle_vignette(pixels: &mut [Color32]) {
    for y in 0..THUMB_H {
        let ny = (y as f32 / (THUMB_H - 1) as f32) * 2.0 - 1.0;
        let edge_y = (ny * ny).powi(2);
        for x in 0..THUMB_W {
            let nx = (x as f32 / (THUMB_W - 1) as f32) * 2.0 - 1.0;
            let edge = (edge_y * 0.45 + (nx * nx).powi(2) * 0.25).clamp(0.0, 0.55);
            let k = 1.0 - edge;
            let p = &mut pixels[y * THUMB_W + x];
            *p = Color32::from_rgb(
                (f32::from(p.r()) * k) as u8,
                (f32::from(p.g()) * k) as u8,
                (f32::from(p.b()) * k) as u8,
            );
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn embedded_windy_cover_decodes_cleanly() {
        let cover = embedded_windy_cover();
        let logo = cover.logo_banner.expect("F_LOGO0.png must decode");
        let lower = cover.city_thumb.expect("F_LOWER0.png must decode");
        assert_eq!(logo.size, [640, 168]);
        assert_eq!(lower.size, [640, 312]);
    }
}
