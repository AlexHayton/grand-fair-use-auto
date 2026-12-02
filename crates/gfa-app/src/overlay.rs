//! The egui debug menu: the frame counter and frame rate, the simulation's
//! and the renderer's counts, the player's state with an ammunition
//! top-up, the camera, the view mode and a block inspector. The backtick
//! key (`` ` ``) shows and hides it.

use std::sync::Arc;

use gfa_render::city::DebugView;
use gfa_render::hud::HudFilter;
use winit::window::Window;

/// The simulation's counts for the menu.
pub struct SimInfo {
    pub tick: u32,
    pub cars: usize,
    pub peds: usize,
    pub shots: usize,
    pub fires: usize,
    pub blasts: usize,
    /// Where he is and what he is doing.
    pub player: String,
    /// Health, gun, score and wanted level.
    pub status: String,
}

/// What the overlay shows this frame.
pub struct OverlayInfo<'a> {
    pub needs_setup: bool,
    pub launcher: &'a crate::LauncherInfo,
    pub show_notice: bool,
    pub fps: f32,
    /// Frames presented since the start.
    pub frames: u64,
    /// The last frame's time, milliseconds.
    pub frame_ms: f32,
    pub paused: bool,
    pub sim: Option<SimInfo>,
    /// The top-up is pressed and waiting for a tick (none run while paused).
    pub top_up_waiting: bool,
    pub level: Option<&'a str>,
    pub status: &'a str,
    pub camera: [f32; 3],
    pub target: [f32; 3],
    pub free_look: bool,
    pub flying: bool,
    pub draw: Option<gfa_render::city::DrawStats>,
    pub mesh: Option<gfa_render::city_mesh::MeshStats>,
    pub inspect: Option<String>,
    pub reticle: Option<crate::controls::Reticle>,
    /// Last mouse cursor position in physical window pixels (fallback when opening a menu via keyboard).
    pub cursor: Option<[f32; 2]>,
    pub gamepad_nav: crate::gamepad::GamepadNav,
}

/// What the menu's buttons asked for this frame.
#[derive(Debug, Default)]
pub struct OverlayActions {
    /// Every gun with 99 rounds (keypad `*`).
    pub top_up: bool,
    pub launch: Option<u32>,
    pub setup: Option<crate::SetupAction>,
    pub pause: crate::pause::PauseAction,
}

/// Everything the in-game Esc pause menu needs to draw this frame.
pub struct PauseDraw<'a> {
    pub pause: &'a mut crate::pause::PauseMenu,
    pub art: &'a mut crate::menu::art::Art,
    pub source: &'a dyn gfa_assets::AssetSource,
    pub world: &'a gfa_sim::world::World,
    pub style: &'a gfa_formats::style::Style,
    pub level_name: &'a str,
    pub bindings: &'a mut crate::controls::Bindings,
    pub can_return_to_title: bool,
}

pub struct Overlay {
    ctx: egui::Context,
    state: egui_winit::State,
    renderer: egui_wgpu::Renderer,
    pub visible: bool,
    pub debug_view: DebugView,
    pub hud_filter: HudFilter,
}

impl Overlay {
    pub fn new(
        window: &Arc<Window>,
        device: &gfa_render::wgpu::Device,
        format: gfa_render::wgpu::TextureFormat,
    ) -> Self {
        let ctx = egui::Context::default();
        let state = egui_winit::State::new(
            ctx.clone(),
            egui::ViewportId::ROOT,
            window.as_ref(),
            Some(window.scale_factor() as f32),
            None,
            Some(device.limits().max_texture_dimension_2d as usize),
        );
        let renderer = egui_wgpu::Renderer::new(
            device,
            format,
            egui_wgpu::RendererOptions {
                msaa_samples: 1,
                depth_stencil_format: None,
                dithering: false,
                ..Default::default()
            },
        );
        Overlay {
            ctx,
            state,
            renderer,
            visible: false,
            debug_view: DebugView::Normal,
            hud_filter: HudFilter::SmoothHd,
        }
    }

    /// Feed a window event. Returns whether egui wants it to itself.
    pub fn event(&mut self, window: &Window, event: &winit::event::WindowEvent) -> bool {
        self.state.on_window_event(window, event).consumed
    }

    /// Build the overlay and draw it over `view`.
    #[allow(clippy::too_many_arguments)]
    pub fn draw(
        &mut self,
        window: &Window,
        gpu: &gfa_render::Gpu,
        encoder: &mut gfa_render::wgpu::CommandEncoder,
        view: &gfa_render::wgpu::TextureView,
        size: (u32, u32),
        info: &OverlayInfo<'_>,
        mut menu: Option<&mut crate::menu::Menu>,
        mut pause: Option<PauseDraw<'_>>,
    ) -> OverlayActions {
        let mut actions = OverlayActions::default();
        let pause_open = pause.as_ref().is_some_and(|p| p.pause.open);
        let draw_reticle =
            info.reticle.is_some() && menu.is_none() && !pause_open && !info.needs_setup;
        if !self.visible
            && menu.is_none()
            && !info.needs_setup
            && !pause_open
            && !info.show_notice
            && !draw_reticle
        {
            return actions;
        }
        let (device, queue) = (&gpu.device, &gpu.queue);
        let mut input = self.state.take_egui_input(window);
        if info.needs_setup || menu.is_some() || pause_open {
            inject_gamepad_nav(&mut input.events, info.gamepad_nav);
        }
        let mut debug_view = self.debug_view;
        let mut hud_filter = self.hud_filter;
        let show_debug = self.visible;
        let show_ui_cursor = info.needs_setup || menu.is_some() || pause_open || show_debug;
        let mut output = self.ctx.run_ui(input, |ui| {
            if draw_reticle
                && !show_debug
                && let Some(reticle) = info.reticle
            {
                draw_aim_reticle(ui.ctx(), reticle);
            }
            if info.show_notice {
                egui::Area::new(egui::Id::unique("checkpoint-status"))
                    .order(egui::Order::Tooltip)
                    .anchor(egui::Align2::CENTER_TOP, [0., 12.])
                    .interactable(false)
                    .show(ui.ctx(), |ui| {
                        egui::Frame::popup(ui.style()).show(ui, |ui| ui.label(info.status));
                    });
            }
            if info.needs_setup {
                draw_main_menu(ui, info, &mut actions);
            } else if let Some(menu) = menu.as_deref_mut() {
                actions.launch = menu.draw(ui, info.status);
            } else {
                if let Some(p) = pause.as_mut()
                    && p.pause.open
                {
                    actions.pause = p.pause.draw(
                        ui,
                        p.art,
                        p.source,
                        p.world,
                        p.style,
                        p.level_name,
                        p.bindings,
                        p.can_return_to_title,
                    );
                }
                if show_debug {
                    let ctx = ui.ctx().clone();
                    egui::Window::new("debug")
                        .default_pos([12.0, 12.0])
                        .resizable(false)
                        .show(&ctx, |ui| {
                            panel(ui, info, &mut debug_view, &mut hud_filter, &mut actions)
                        });
                }
            }
            if show_ui_cursor {
                let (hover_pos, primary_down) = ui
                    .ctx()
                    .input(|i| (i.pointer.hover_pos(), i.pointer.primary_down()));
                let cursor_pos = hover_pos.or_else(|| {
                    info.cursor.map(|p| {
                        let ppp = ui.ctx().pixels_per_point().max(1.0);
                        egui::pos2(p[0] / ppp, p[1] / ppp)
                    })
                });
                if let Some(pos) = cursor_pos {
                    draw_custom_cursor(ui.ctx(), pos, primary_down);
                }
            }
        });
        self.debug_view = debug_view;
        self.hud_filter = hud_filter;
        // Keep the OS cursor hidden over our window; we render our own cursor / aim reticle.
        output.platform_output.cursor_icon = egui::CursorIcon::None;
        self.state
            .handle_platform_output(window, output.platform_output);

        let jobs = self.ctx.tessellate(output.shapes, output.pixels_per_point);
        let screen = egui_wgpu::ScreenDescriptor {
            size_in_pixels: [size.0, size.1],
            pixels_per_point: output.pixels_per_point,
        };
        // epaint insists every delta is consumed, so drain them.
        let mut textures = output.textures_delta;
        for (id, deltas) in textures.set.drain() {
            for delta in &deltas {
                self.renderer.update_texture(device, queue, id, delta);
            }
        }
        let extra = self
            .renderer
            .update_buffers(device, queue, encoder, &jobs, &screen);
        if !extra.is_empty() {
            queue.submit(extra);
        }
        {
            let pass = encoder.begin_render_pass(&gfa_render::wgpu::RenderPassDescriptor {
                label: Some("overlay"),
                color_attachments: &[Some(gfa_render::wgpu::RenderPassColorAttachment {
                    view,
                    depth_slice: None,
                    resolve_target: None,
                    ops: gfa_render::wgpu::Operations {
                        load: gfa_render::wgpu::LoadOp::Load,
                        store: gfa_render::wgpu::StoreOp::Store,
                    },
                })],
                ..Default::default()
            });
            self.renderer
                .render(&mut pass.forget_lifetime(), &jobs, &screen);
        }
        for id in textures.free.drain() {
            self.renderer.free_texture(&id);
        }
        actions
    }
}

fn inject_gamepad_nav(events: &mut Vec<egui::Event>, nav: crate::gamepad::GamepadNav) {
    let mut tap = |key: egui::Key| {
        for pressed in [true, false] {
            events.push(egui::Event::Key {
                key,
                physical_key: None,
                pressed,
                repeat: false,
                modifiers: egui::Modifiers::NONE,
            });
        }
    };
    if nav.dx < 0 {
        tap(egui::Key::ArrowLeft);
    } else if nav.dx > 0 {
        tap(egui::Key::ArrowRight);
    }
    if nav.dy < 0 {
        tap(egui::Key::ArrowUp);
    } else if nav.dy > 0 {
        tap(egui::Key::ArrowDown);
    }
    if nav.confirm {
        tap(egui::Key::Enter);
    }
    if nav.cancel || nav.pause {
        tap(egui::Key::Escape);
    }
}

fn draw_aim_reticle(ctx: &egui::Context, reticle: crate::controls::Reticle) {
    let ppp = ctx.pixels_per_point().max(1.0);
    let center = egui::pos2(reticle.pos[0] / ppp, reticle.pos[1] / ppp);
    let painter = ctx.layer_painter(egui::LayerId::new(
        egui::Order::Foreground,
        egui::Id::unique("aim-reticle"),
    ));
    let (inner, outer) = if reticle.firing {
        (6.0, 14.0)
    } else {
        (4.5, 11.5)
    };
    let color = if reticle.firing {
        egui::Color32::from_rgb(255, 120, 70)
    } else {
        egui::Color32::from_rgb(242, 193, 78)
    };
    let shadow = egui::Stroke::new(3.0, egui::Color32::from_black_alpha(170));
    let stroke = egui::Stroke::new(1.6, color);
    let dirs = [
        egui::vec2(1.0, 0.0),
        egui::vec2(-1.0, 0.0),
        egui::vec2(0.0, 1.0),
        egui::vec2(0.0, -1.0),
    ];
    for d in dirs {
        let a = center + d * inner;
        let b = center + d * outer;
        painter.line_segment([a, b], shadow);
        painter.line_segment([a, b], stroke);
    }
    painter.circle_filled(center, 2.2, egui::Color32::from_black_alpha(180));
    painter.circle_filled(center, 1.4, color);
}

/// Custom GTA-styled pointer cursor drawn on top of menus, pause screens, maps, and debug UI.
fn draw_custom_cursor(ctx: &egui::Context, pos: egui::Pos2, primary_down: bool) {
    let painter = ctx.layer_painter(egui::LayerId::new(
        egui::Order::Debug,
        egui::Id::unique("custom-cursor"),
    ));
    let scale = if primary_down { 0.92 } else { 1.0 };
    let fill = if primary_down {
        egui::Color32::from_rgb(255, 168, 66)
    } else {
        egui::Color32::from_rgb(242, 193, 78)
    };
    let pt = |dx: f32, dy: f32| pos + egui::vec2(dx, dy) * scale;
    let p0 = pt(0.0, 0.0);
    let p1 = pt(13.0, 11.5);
    let p2 = pt(7.2, 12.2);
    let p3 = pt(10.2, 18.8);
    let p4 = pt(7.4, 20.0);
    let p5 = pt(4.4, 13.4);
    let p6 = pt(0.0, 16.8);

    // Subtle drop shadow for contrast over bright menu/map pixels.
    let shadow_off = egui::vec2(1.5, 2.0);
    let shadow_color = egui::Color32::from_black_alpha(130);
    let shadow_parts = [
        vec![p0 + shadow_off, p1 + shadow_off, p2 + shadow_off],
        vec![p0 + shadow_off, p5 + shadow_off, p6 + shadow_off],
        vec![
            p0 + shadow_off,
            p2 + shadow_off,
            p3 + shadow_off,
            p4 + shadow_off,
            p5 + shadow_off,
        ],
    ];
    for pts in shadow_parts {
        painter.add(egui::Shape::convex_polygon(
            pts,
            shadow_color,
            egui::Stroke::NONE,
        ));
    }

    // Main arrow body composed of 3 strictly convex polygons.
    let body_parts = [vec![p0, p1, p2], vec![p0, p5, p6], vec![p0, p2, p3, p4, p5]];
    for pts in body_parts {
        painter.add(egui::Shape::convex_polygon(pts, fill, egui::Stroke::NONE));
    }

    // Crisp black outline around the entire arrow.
    painter.add(egui::Shape::closed_line(
        vec![p0, p1, p2, p3, p4, p5, p6],
        egui::Stroke::new(1.8, egui::Color32::BLACK),
    ));

    // Subtle warm highlight along the inner spine.
    painter.line_segment(
        [pt(2.4, 3.6), pt(5.5, 10.6)],
        egui::Stroke::new(
            1.2,
            egui::Color32::from_rgba_unmultiplied(255, 248, 214, 190),
        ),
    );
}

fn panel(
    ui: &mut egui::Ui,
    info: &OverlayInfo<'_>,
    debug_view: &mut DebugView,
    hud_filter: &mut HudFilter,
    actions: &mut OverlayActions,
) {
    // The counter line: frames drawn, the simulation's tick, the rate.
    let tick = info
        .sim
        .as_ref()
        .map_or(String::new(), |s| format!("  tick {}", s.tick));
    ui.monospace(format!(
        "frame {}{tick}  {:.0} fps  {:.1} ms{}",
        info.frames,
        info.fps,
        info.frame_ms,
        if info.paused { "  PAUSED" } else { "" }
    ));
    ui.label(info.level.unwrap_or("no level loaded"));
    if !info.status.is_empty() {
        ui.colored_label(egui::Color32::YELLOW, info.status);
    }

    if let Some(sim) = &info.sim {
        ui.separator();
        ui.label(&sim.player);
        ui.label(&sim.status);
        ui.horizontal(|ui| {
            let button = ui
                .button("Top up ammo")
                .on_hover_text("Every gun with 99 rounds, as keypad * does");
            if button.clicked() {
                actions.top_up = true;
            }
            if info.top_up_waiting {
                ui.weak("waiting for a tick");
            }
        });
    }

    egui::CollapsingHeader::new("stats")
        .default_open(true)
        .show(ui, |ui| {
            if let Some(sim) = &info.sim {
                ui.label(format!(
                    "sim: {} cars, {} people, {} shots, {} fires, {} explosions",
                    sim.cars, sim.peds, sim.shots, sim.fires, sim.blasts
                ));
            }
            if let Some(d) = info.draw {
                ui.label(format!(
                    "draw: {} chunks in {} draws, {} triangles",
                    d.chunks, d.draws, d.triangles
                ));
            }
            if let Some(m) = info.mesh {
                ui.label(format!(
                    "map: {} faces, {} flat, {} sloped blocks",
                    m.faces, m.flat_blocks, m.sloped_blocks
                ));
            }
        });

    egui::CollapsingHeader::new("camera")
        .default_open(false)
        .show(ui, |ui| {
            let blocks =
                |p: [f32; 3]| format!("{:.2}, {:.2}, {:.2}", p[0] / 64.0, p[1] / 64.0, p[2] / 64.0);
            ui.label(format!("camera {}", blocks(info.camera)));
            ui.label(format!("target {}", blocks(info.target)));
            ui.label(match (info.flying, info.free_look) {
                (_, true) => "free look: right-drag to tilt and turn, R resets",
                (true, false) => "flying: arrows/WASD pan, C returns to the player",
                (false, false) => "arrows/WASD run, Shift walks, wheel zooms, F free look, C fly",
            });
            ui.horizontal(|ui| {
                ui.label("view");
                ui.selectable_value(debug_view, DebugView::Normal, "normal");
                ui.selectable_value(debug_view, DebugView::Faces, "faces");
                ui.selectable_value(debug_view, DebugView::Flat, "flat");
            });
            ui.horizontal(|ui| {
                ui.label("HUD fonts");
                for mode in [HudFilter::Original, HudFilter::Epx, HudFilter::SmoothHd] {
                    ui.selectable_value(hud_filter, mode, mode.name());
                }
            });
        });

    if let Some(text) = &info.inspect {
        ui.separator();
        ui.monospace(text);
    }
}

fn launcher_card_frame(border: egui::Color32) -> egui::Frame {
    egui::Frame::new()
        .fill(egui::Color32::from_rgb(21, 25, 34))
        .stroke(egui::Stroke::new(1.5, border))
        .corner_radius(egui::CornerRadius::same(8))
        .inner_margin(egui::Margin::symmetric(20, 16))
}

fn dataset_play_label(ds: gfa_assets::Dataset) -> &'static str {
    match ds {
        gfa_assets::Dataset::Gta => "Play Classic Grand Theft Auto",
        gfa_assets::Dataset::London69 => "Play GTA London 1969",
        gfa_assets::Dataset::London61 => "Play GTA London 1961",
        gfa_assets::Dataset::WindyCity => "Play Payphone City",
    }
}

fn draw_main_menu(ui: &mut egui::Ui, info: &OverlayInfo<'_>, actions: &mut OverlayActions) {
    let gold = egui::Color32::from_rgb(242, 193, 78);
    let emerald = egui::Color32::from_rgb(76, 224, 138);
    let muted = egui::Color32::from_rgb(162, 165, 174);
    let text_primary = egui::Color32::from_rgb(235, 236, 240);
    let border_subtle = egui::Color32::from_rgb(43, 46, 54);
    let border_featured = egui::Color32::from_rgba_unmultiplied(76, 224, 138, 120);

    egui::CentralPanel::default()
        .frame(egui::Frame::new().fill(egui::Color32::from_rgb(13, 15, 20)))
        .show(ui, |ui| {
            egui::ScrollArea::vertical().show(ui, |ui| {
                let avail_w = ui.available_width();
                let card_w = (avail_w - 48.0).clamp(320.0, 600.0);
                let side_pad = ((avail_w - card_w) * 0.5).max(16.0);
                ui.add_space(28.0);
                ui.horizontal(|ui| {
                    ui.add_space(side_pad);
                    ui.allocate_ui_with_layout(
                        egui::vec2(card_w, 0.0),
                        egui::Layout::top_down(egui::Align::Min),
                        |ui| {
                            ui.set_width(card_w);
                            ui.label(
                                egui::RichText::new("GRAND FAIR USE AUTO")
                                    .size(30.0)
                                    .strong()
                                    .color(gold),
                            );
                            ui.add_space(4.0);
                            ui.label(
                                egui::RichText::new(
                                    "Play the built-in Payphone City campaign or bring your own 1997 game data.",
                                )
                                .size(14.5)
                                .color(muted),
                            );
                            ui.add_space(20.0);

                            // Section 1: Payphone City (built-in campaign)
                            launcher_card_frame(border_featured).show(ui, |ui| {
                                ui.set_width(ui.available_width());
                                ui.horizontal(|ui| {
                                    ui.label(
                                        egui::RichText::new("PAYPHONE CITY")
                                            .size(19.0)
                                            .strong()
                                            .color(text_primary),
                                    );
                                    ui.add_space(6.0);
                                    egui::Frame::new()
                                        .fill(egui::Color32::from_rgba_unmultiplied(76, 224, 138, 30))
                                        .stroke(egui::Stroke::new(1.0, border_featured))
                                        .corner_radius(egui::CornerRadius::same(4))
                                        .inner_margin(egui::Margin::symmetric(8, 2))
                                        .show(ui, |ui| {
                                            ui.label(
                                                egui::RichText::new("BUILT-IN")
                                                    .size(11.5)
                                                    .strong()
                                                    .color(emerald),
                                            );
                                        });
                                });
                                ui.add_space(6.0);
                                ui.label(
                                    egui::RichText::new(
                                        "Original 1993 Chicago-inspired campaign — 5 payphone missions, elevated El tracks, Lower Wacker, and original 5-station radio.",
                                    )
                                    .size(13.5)
                                    .color(muted),
                                );
                                ui.add_space(12.0);
                                let play_btn = egui::Button::new(
                                    egui::RichText::new("  Play Payphone City  ")
                                        .size(15.5)
                                        .strong()
                                        .color(egui::Color32::from_rgb(17, 19, 24)),
                                )
                                .fill(gold)
                                .corner_radius(egui::CornerRadius::same(6))
                                .min_size(egui::vec2(200.0, 38.0));
                                if ui
                                    .add_enabled(info.launcher.has_payphone_city, play_btn)
                                    .clicked()
                                {
                                    actions.setup =
                                        Some(crate::SetupAction::PlayPayphoneCity);
                                }
                                if !info.launcher.has_payphone_city {
                                    ui.add_space(6.0);
                                    ui.label(
                                        egui::RichText::new(
                                            "Built-in campaign not packed yet. Run: cargo run -p gfa-tool -- pack campaigns/windy_city",
                                        )
                                        .size(12.5)
                                        .color(muted),
                                    );
                                }
                            });

                            ui.add_space(14.0);

                            // Section 2: Bring Your Own Game
                            launcher_card_frame(border_subtle).show(ui, |ui| {
                                ui.set_width(ui.available_width());
                                ui.label(
                                    egui::RichText::new("BRING YOUR OWN GAME")
                                        .size(17.5)
                                        .strong()
                                        .color(text_primary),
                                );
                                ui.add_space(4.0);
                                ui.label(
                                    egui::RichText::new(
                                        "Supports Classic Grand Theft Auto, GTA London 1969, and GTA London 1961.",
                                    )
                                    .size(13.5)
                                    .color(egui::Color32::from_rgb(220, 222, 230)),
                                );

                                if let Some(label) = &info.launcher.saved_label
                                    && !info.launcher.saved_datasets.is_empty()
                                {
                                    ui.add_space(10.0);
                                    ui.label(
                                        egui::RichText::new(format!("Ready to play: {label}"))
                                            .size(13.0)
                                            .color(emerald),
                                    );
                                    ui.add_space(6.0);
                                    ui.horizontal_wrapped(|ui| {
                                        for &ds in &info.launcher.saved_datasets {
                                            let btn = egui::Button::new(
                                                egui::RichText::new(dataset_play_label(ds))
                                                    .size(13.5)
                                                    .strong()
                                                    .color(text_primary),
                                            )
                                            .fill(egui::Color32::from_rgb(38, 43, 56))
                                            .stroke(egui::Stroke::new(1.0, gold.gamma_multiply(0.6)))
                                            .corner_radius(egui::CornerRadius::same(5))
                                            .min_size(egui::vec2(0.0, 32.0));
                                            if ui.add(btn).clicked() {
                                                actions.setup =
                                                    Some(crate::SetupAction::PlaySaved(ds));
                                            }
                                        }
                                    });
                                }

                                ui.add_space(12.0);
                                egui::Frame::new()
                                    .fill(egui::Color32::from_rgb(15, 18, 25))
                                    .stroke(egui::Stroke::new(1.5, egui::Color32::from_rgb(70, 76, 90)))
                                    .corner_radius(egui::CornerRadius::same(6))
                                    .inner_margin(egui::Margin::symmetric(16, 14))
                                    .show(ui, |ui| {
                                        ui.set_width(ui.available_width());
                                        ui.label(
                                            egui::RichText::new(
                                                "Drop a game folder, .rar, or .zip archive here",
                                            )
                                            .size(13.5)
                                            .color(muted),
                                        );
                                    });

                                ui.add_space(10.0);
                                ui.horizontal(|ui| {
                                    let btn_archive = egui::Button::new(
                                        egui::RichText::new("Choose .rar / .zip…").size(13.5),
                                    )
                                    .min_size(egui::vec2(0.0, 32.0));
                                    if ui.add(btn_archive).clicked() {
                                        actions.setup = Some(crate::SetupAction::ChooseArchive);
                                    }
                                    let btn_folder = egui::Button::new(
                                        egui::RichText::new("Choose game folder…").size(13.5),
                                    )
                                    .min_size(egui::vec2(0.0, 32.0));
                                    if ui.add(btn_folder).clicked() {
                                        actions.setup = Some(crate::SetupAction::ChooseFolder);
                                    }
                                });

                                ui.add_space(8.0);
                                if ui
                                    .link(
                                        egui::RichText::new("Search Google for GTA 1 Directors Cut")
                                            .size(13.0)
                                            .color(gold),
                                    )
                                    .clicked()
                                {
                                    actions.setup = Some(crate::SetupAction::Search);
                                }
                            });

                            if !info.status.is_empty() {
                                ui.add_space(12.0);
                                launcher_card_frame(egui::Color32::from_rgb(220, 120, 76)).show(
                                    ui,
                                    |ui| {
                                        ui.set_width(ui.available_width());
                                        ui.colored_label(
                                            egui::Color32::from_rgb(255, 196, 130),
                                            info.status,
                                        );
                                    },
                                );
                            }

                            ui.add_space(14.0);
                            ui.horizontal(|ui| {
                                if ui
                                    .button(egui::RichText::new("Quit (Esc)").size(13.0).color(muted))
                                    .clicked()
                                {
                                    actions.setup = Some(crate::SetupAction::Quit);
                                }
                            });
                            ui.add_space(24.0);
                        },
                    );
                });
            });
        });
}
