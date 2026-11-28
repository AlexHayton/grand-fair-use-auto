//! Keys and mouse: the player's controls, and the camera.
//!
//! The original's keys do what they did in the DOS game's default layout
//! (its README, decision log 2026-11-21), and our own keys keep off them:
//! - Arrows: run forward and back, turn (WASD too). Shift walks (ours).
//! - Return gets in and out of cars; Space is the handbrake and jump;
//!   Ctrl fires; Tab is the special key (horn, siren); Z and X change
//!   weapon; F6 pauses; Esc quits.
//! - Keypad `*` gives every gun 99 rounds, which the original did only with
//!   a name-entry cheat on; until the cheats come (M8) it is always on.
//! - Kept for what they did there, not built yet: F5 retunes the radio
//!   (M8), F7 repeats the last pager message, F9 shows the area's name,
//!   F10 repeats the last message (M7), F8 the frame limiter and F11 the
//!   screen mode (M12). F1 to F4 sent messages in network games, which are
//!   out of scope.
//!
//! Ours, on keys the original leaves free:
//! - Scroll wheel, `+`/`-` or PageUp/PageDown zoom (camera height). In
//!   normal play the zoom-out stops where the picture would show more than
//!   the simulation's view; free look and flying are not capped.
//! - `F` toggles free look: drag with the right mouse button to tilt and
//!   turn. `R` returns to straight down.
//! - `C` detaches the camera to fly over the city with the movement keys
//!   (Shift is faster); the player stands still meanwhile.
//! - `` ` `` shows and hides the debug menu (in the app's event loop); it
//!   starts hidden. Its buttons reach the simulation as presses queued here
//!   ([`Controls::tap`]), held until a tick has run, so a recording replays
//!   them.
//!
//! On a touch screen the web page draws buttons along the bottom for the
//! keys above ([`touch_button`] names them) and holds them here
//! ([`Controls::touch`]) for as long as a finger is on them.
//!
//! The keys reach the simulation only as a [`TickInput`] per tick.

use std::collections::HashSet;

use gfa_render::camera::{Camera, FollowCamera};
use gfa_render::city_mesh::BLOCK_PX;
use gfa_render::glam::{Vec2, Vec3};
use gfa_sim::input::{Buttons, TickInput};
use winit::event::{ElementState, MouseButton, MouseScrollDelta, WindowEvent};
use winit::keyboard::{KeyCode, PhysicalKey};

const PX: f32 = BLOCK_PX as f32;
/// Top of the tallest column: the eye never goes below the rooftops.
const ROOF_Z: f32 = 6.0 * PX;
/// The lowest the eye goes: a block above the rooftops.
pub(crate) const MIN_EYE_Z: f32 = ROOF_Z + PX;

/// Physical keys for game actions. Missing overrides use the default layout.
pub type Bindings = std::collections::BTreeMap<Action, KeyCode>;

#[derive(
    Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, serde::Serialize, serde::Deserialize,
)]
#[serde(rename_all = "snake_case")]
pub enum Action {
    Forward,
    Back,
    Left,
    Right,
    Walk,
    EnterCar,
    Handbrake,
    Fire,
    Special,
    PreviousWeapon,
    NextWeapon,
    Map,
    Quicksave,
    Quickload,
    RadioNext,
    Pause,
    RepeatPager,
    ShowArea,
    RepeatBrief,
    ZoomIn,
    ZoomOut,
    FreeLook,
    FlyCamera,
    ResetCamera,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ActionGroup {
    Movement,
    Combat,
    Hud,
    Camera,
}

impl ActionGroup {
    pub const ALL: [Self; 4] = [Self::Movement, Self::Combat, Self::Hud, Self::Camera];

    pub const fn title(self) -> &'static str {
        match self {
            Self::Movement => "Movement",
            Self::Combat => "Vehicle & Combat",
            Self::Hud => "Map & HUD",
            Self::Camera => "Camera",
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ControlPreset {
    Default,
    ClassicDos,
    WasdModern,
}

impl ControlPreset {
    pub const ALL: [Self; 3] = [Self::Default, Self::ClassicDos, Self::WasdModern];

    pub const fn name(self) -> &'static str {
        match self {
            Self::Default => "Default (Arrows + WASD)",
            Self::ClassicDos => "Classic DOS",
            Self::WasdModern => "WASD Modern",
        }
    }

    pub fn bindings(self) -> Bindings {
        use KeyCode::*;
        match self {
            Self::Default => Bindings::new(),
            Self::ClassicDos => Bindings::from([
                (Action::Forward, ArrowUp),
                (Action::Back, ArrowDown),
                (Action::Left, ArrowLeft),
                (Action::Right, ArrowRight),
                (Action::Walk, ShiftLeft),
                (Action::EnterCar, Enter),
                (Action::Handbrake, Space),
                (Action::Fire, ControlLeft),
                (Action::Special, Tab),
                (Action::PreviousWeapon, KeyZ),
                (Action::NextWeapon, KeyX),
            ]),
            Self::WasdModern => Bindings::from([
                (Action::Forward, KeyW),
                (Action::Back, KeyS),
                (Action::Left, KeyA),
                (Action::Right, KeyD),
                (Action::Walk, ShiftLeft),
                (Action::EnterCar, KeyE),
                (Action::Handbrake, Space),
                (Action::Fire, ControlLeft),
                (Action::Special, Tab),
                (Action::PreviousWeapon, KeyQ),
                (Action::NextWeapon, KeyX),
            ]),
        }
    }
}

impl Action {
    /// Simulation-bound actions (those that map to `gfa_sim::input::Buttons`).
    pub const SIM: [Self; 11] = [
        Self::Forward,
        Self::Back,
        Self::Left,
        Self::Right,
        Self::Walk,
        Self::EnterCar,
        Self::Handbrake,
        Self::Fire,
        Self::Special,
        Self::PreviousWeapon,
        Self::NextWeapon,
    ];

    /// Every rebindable action.
    pub const ALL: [Self; 24] = [
        Self::Forward,
        Self::Back,
        Self::Left,
        Self::Right,
        Self::Walk,
        Self::EnterCar,
        Self::Handbrake,
        Self::Fire,
        Self::Special,
        Self::PreviousWeapon,
        Self::NextWeapon,
        Self::Map,
        Self::Quicksave,
        Self::Quickload,
        Self::RadioNext,
        Self::Pause,
        Self::RepeatPager,
        Self::ShowArea,
        Self::RepeatBrief,
        Self::ZoomIn,
        Self::ZoomOut,
        Self::FreeLook,
        Self::FlyCamera,
        Self::ResetCamera,
    ];

    pub const fn group(self) -> ActionGroup {
        match self {
            Self::Forward | Self::Back | Self::Left | Self::Right | Self::Walk => {
                ActionGroup::Movement
            }
            Self::EnterCar
            | Self::Handbrake
            | Self::Fire
            | Self::Special
            | Self::PreviousWeapon
            | Self::NextWeapon => ActionGroup::Combat,
            Self::Map
            | Self::Quicksave
            | Self::Quickload
            | Self::RadioNext
            | Self::Pause
            | Self::RepeatPager
            | Self::ShowArea
            | Self::RepeatBrief => ActionGroup::Hud,
            Self::ZoomIn | Self::ZoomOut | Self::FreeLook | Self::FlyCamera | Self::ResetCamera => {
                ActionGroup::Camera
            }
        }
    }

    pub fn layout(self) -> (&'static str, Buttons, &'static [KeyCode]) {
        use KeyCode::*;
        match self {
            Self::Forward => ("Forward", Buttons::UP, &Controls::UP),
            Self::Back => ("Back", Buttons::DOWN, &Controls::DOWN),
            Self::Left => ("Left", Buttons::LEFT, &Controls::LEFT),
            Self::Right => ("Right", Buttons::RIGHT, &Controls::RIGHT),
            Self::Walk => ("Walk", Buttons::WALK, &Controls::SHIFT),
            Self::EnterCar => ("Enter / exit car", Buttons::ENTER, &[Enter, NumpadEnter]),
            Self::Handbrake => ("Jump / handbrake", Buttons::HANDBRAKE, &[Space]),
            Self::Fire => ("Fire", Buttons::FIRE, &[ControlLeft, ControlRight]),
            Self::Special => ("Special / horn", Buttons::SPECIAL, &[Tab]),
            Self::PreviousWeapon => ("Previous weapon", Buttons::WEAPON_PREV, &[KeyZ]),
            Self::NextWeapon => ("Next weapon", Buttons::WEAPON_NEXT, &[KeyX]),
            Self::Map => ("City map", Buttons::NONE, &[KeyM]),
            Self::Quicksave => ("Quicksave", Buttons::NONE, &[F2]),
            Self::Quickload => ("Quickload", Buttons::NONE, &[F3]),
            Self::RadioNext => ("Next radio station", Buttons::NONE, &[F5]),
            Self::Pause => ("Quick pause", Buttons::NONE, &[F6]),
            Self::RepeatPager => ("Repeat pager", Buttons::NONE, &[F7]),
            Self::ShowArea => ("Show district name", Buttons::NONE, &[F9]),
            Self::RepeatBrief => ("Repeat mission brief", Buttons::NONE, &[F10]),
            Self::ZoomIn => ("Camera zoom in", Buttons::NONE, &[Equal, NumpadAdd, PageUp]),
            Self::ZoomOut => (
                "Camera zoom out",
                Buttons::NONE,
                &[Minus, NumpadSubtract, PageDown],
            ),
            Self::FreeLook => ("Toggle free look", Buttons::NONE, &[KeyF]),
            Self::FlyCamera => ("Toggle fly camera", Buttons::NONE, &[KeyC]),
            Self::ResetCamera => ("Reset camera", Buttons::NONE, &[KeyR]),
        }
    }

    pub fn keys(self, bindings: &Bindings) -> &[KeyCode] {
        bindings
            .get(&self)
            .map_or(self.layout().2, std::slice::from_ref)
    }

    pub fn matches(self, bindings: &Bindings, code: KeyCode) -> bool {
        self.keys(bindings).contains(&code)
    }

    pub fn label_for(self, bindings: &Bindings) -> String {
        self.keys(bindings)
            .iter()
            .map(|&k| key_label(k))
            .collect::<Vec<_>>()
            .join(" / ")
    }
}

/// Human-readable short label for a physical key.
pub fn key_label(key: KeyCode) -> String {
    use KeyCode::*;
    let s = match key {
        ArrowUp => "Up",
        ArrowDown => "Down",
        ArrowLeft => "Left",
        ArrowRight => "Right",
        Space => "Space",
        Enter => "Enter",
        NumpadEnter => "Num Enter",
        Tab => "Tab",
        Backspace => "Backspace",
        Delete => "Del",
        ShiftLeft => "L-Shift",
        ShiftRight => "R-Shift",
        ControlLeft => "L-Ctrl",
        ControlRight => "R-Ctrl",
        AltLeft => "L-Alt",
        AltRight => "R-Alt",
        Equal => "+",
        Minus => "-",
        NumpadAdd => "Num +",
        NumpadSubtract => "Num -",
        NumpadMultiply => "Num *",
        PageUp => "PgUp",
        PageDown => "PgDn",
        Escape => "Esc",
        Backquote => "`",
        BracketLeft => "[",
        BracketRight => "]",
        Semicolon => ";",
        Quote => "'",
        Comma => ",",
        Period => ".",
        Slash => "/",
        Backslash => "\\",
        other => {
            let raw = format!("{other:?}");
            if let Some(ch) = raw.strip_prefix("Key") {
                return ch.to_string();
            }
            if let Some(d) = raw.strip_prefix("Digit") {
                return d.to_string();
            }
            return raw;
        }
    };
    s.to_string()
}

/// Bind `key` to `action`, rejecting only system-reserved keys and duplicates.
pub fn assign_binding(bindings: &mut Bindings, action: Action, key: KeyCode) -> Result<(), String> {
    if reserved_key(key) {
        return Err(format!("{} is reserved by the system.", key_label(key)));
    }
    if let Some(conflict) = Action::ALL
        .into_iter()
        .find(|&a| a != action && a.matches(bindings, key))
    {
        return Err(format!(
            "{} is already bound to {}.",
            key_label(key),
            conflict.layout().0
        ));
    }
    bindings.insert(action, key);
    Ok(())
}

pub struct Controls {
    held: HashSet<KeyCode>,
    pub bindings: Bindings,
    pub follow: FollowCamera,
    /// What the camera looks at, map pixels: the player, or in fly mode a
    /// point moved with the keys.
    pub target: Vec3,
    pub free_look: bool,
    /// The camera is detached from the player.
    pub flying: bool,
    /// F6: the simulation is stopped. The camera still moves.
    pub paused: bool,
    /// F5: cycle radio station (consumed once per press).
    radio_next: bool,
    /// M: toggle city map screen (consumed once per press).
    map_toggle: bool,
    /// F7 / F9 / F10: repeat last pager, show area name, repeat last brief.
    hud_repeat_pager: bool,
    hud_show_area: bool,
    hud_repeat_brief: bool,
    pub pitch: f32,
    pub yaw: f32,
    dragging: bool,
    last_cursor: Option<Vec2>,
    /// Cursor in window pixels, for the inspector.
    pub cursor: Option<Vec2>,
    /// Buttons pressed from the debug menu, held until a tick has run
    /// with them, so they reach the simulation (and its recording) as a
    /// key press would.
    queued: Buttons,
    /// On-screen buttons a finger is holding.
    touched: Buttons,
}

/// The on-screen button for each key, by the name the page uses.
#[cfg_attr(not(target_arch = "wasm32"), allow(dead_code))]
pub fn touch_button(name: &str) -> Option<Buttons> {
    Some(match name {
        "up" => Buttons::UP,
        "down" => Buttons::DOWN,
        "left" => Buttons::LEFT,
        "right" => Buttons::RIGHT,
        "fire" => Buttons::FIRE,
        "enter" => Buttons::ENTER,
        "jump" => Buttons::HANDBRAKE,
        "special" => Buttons::SPECIAL,
        "prev" => Buttons::WEAPON_PREV,
        "next" => Buttons::WEAPON_NEXT,
        _ => return None,
    })
}

pub fn reserved_key(key: KeyCode) -> bool {
    use KeyCode::*;
    matches!(key, Escape | Backquote | NumpadMultiply)
}

impl Controls {
    pub fn new(target: Vec3) -> Self {
        let mut follow = FollowCamera::new(target);
        follow.snap(MIN_EYE_Z);
        Controls {
            held: HashSet::new(),
            bindings: Bindings::new(),
            follow,
            target,
            free_look: false,
            flying: false,
            paused: false,
            radio_next: false,
            map_toggle: false,
            hud_repeat_pager: false,
            hud_show_area: false,
            hud_repeat_brief: false,
            pitch: 0.0,
            yaw: 0.0,
            dragging: false,
            last_cursor: None,
            cursor: None,
            queued: Buttons::NONE,
            touched: Buttons::NONE,
        }
    }

    /// Release any held keys and active mouse drag (e.g. when opening the pause menu).
    pub fn clear_held(&mut self) {
        self.held.clear();
        self.queued = Buttons::NONE;
        self.map_toggle = false;
        self.radio_next = false;
        let _ = self.take_hud_keys();
        self.touched = Buttons::NONE;
        self.dragging = false;
        self.last_cursor = None;
    }

    /// Consume a pending map-screen hotkey press (`M` by default).
    pub fn take_map_toggle(&mut self) -> bool {
        std::mem::take(&mut self.map_toggle)
    }

    /// A finger went down on (`down`) or came off an on-screen button.
    pub fn touch(&mut self, b: Buttons, down: bool) {
        self.touched.set(b, down);
    }

    /// Press `b` for the next tick that runs (a debug menu button).
    pub fn tap(&mut self, b: Buttons) {
        self.queued.set(b, true);
    }

    /// Is a debug menu press waiting for a tick?
    pub fn tapped(&self, b: Buttons) -> bool {
        self.queued.contains(b)
    }

    /// Ticks have run with the queued presses: let them go.
    pub fn ticked(&mut self) {
        self.queued = Buttons::NONE;
    }

    /// Consume a pending F5 radio-station press.
    pub fn take_radio_next(&mut self) -> bool {
        std::mem::take(&mut self.radio_next)
    }

    /// Consume pending HUD hotkeys: `(F7 repeat_pager, F9 show_area, F10 repeat_brief)`.
    pub fn take_hud_keys(&mut self) -> (bool, bool, bool) {
        (
            std::mem::take(&mut self.hud_repeat_pager),
            std::mem::take(&mut self.hud_show_area),
            std::mem::take(&mut self.hud_repeat_brief),
        )
    }

    pub fn jump_to(&mut self, target: Vec3) {
        self.target = target;
        self.follow.target = target;
        self.follow.snap(MIN_EYE_Z);
    }

    /// Feed a window event. Returns whether it was used.
    pub fn event(&mut self, event: &WindowEvent) -> bool {
        match event {
            WindowEvent::KeyboardInput { event, .. } => {
                let PhysicalKey::Code(code) = event.physical_key else {
                    return false;
                };
                match event.state {
                    ElementState::Pressed => {
                        let first = self.held.insert(code);
                        if first {
                            self.pressed(code);
                        }
                    }
                    ElementState::Released => {
                        self.held.remove(&code);
                    }
                }
                true
            }
            WindowEvent::MouseWheel { delta, .. } => {
                let lines = match delta {
                    MouseScrollDelta::LineDelta(_, y) => *y,
                    MouseScrollDelta::PixelDelta(p) => p.y as f32 / 40.0,
                };
                self.follow.zoom(0.9f32.powf(lines));
                true
            }
            WindowEvent::MouseInput {
                state,
                button: MouseButton::Right,
                ..
            } => {
                self.dragging = *state == ElementState::Pressed && self.free_look;
                self.last_cursor = None;
                true
            }
            WindowEvent::CursorMoved { position, .. } => {
                let p = Vec2::new(position.x as f32, position.y as f32);
                self.cursor = Some(p);
                if self.dragging {
                    if let Some(last) = self.last_cursor {
                        let d = p - last;
                        self.yaw += d.x * 0.005;
                        self.pitch = (self.pitch + d.y * 0.005).clamp(0.0, 1.3);
                    }
                    self.last_cursor = Some(p);
                }
                false
            }
            WindowEvent::CursorLeft { .. } => {
                self.cursor = None;
                false
            }
            WindowEvent::Focused(false) => {
                self.held.clear();
                self.touched = Buttons::NONE;
                self.dragging = false;
                false
            }
            _ => false,
        }
    }

    fn pressed(&mut self, code: KeyCode) {
        if Action::FreeLook.matches(&self.bindings, code) {
            self.free_look = !self.free_look;
            if !self.free_look {
                self.dragging = false;
            }
        } else if Action::ResetCamera.matches(&self.bindings, code) {
            self.pitch = 0.0;
            self.yaw = 0.0;
        } else if Action::FlyCamera.matches(&self.bindings, code) {
            self.flying = !self.flying;
        } else if Action::Map.matches(&self.bindings, code) {
            self.map_toggle = true;
        } else if Action::RadioNext.matches(&self.bindings, code) {
            self.radio_next = true;
        } else if Action::Pause.matches(&self.bindings, code) {
            self.paused = !self.paused;
        } else if Action::RepeatPager.matches(&self.bindings, code) {
            self.hud_repeat_pager = true;
        } else if Action::ShowArea.matches(&self.bindings, code) {
            self.hud_show_area = true;
        } else if Action::RepeatBrief.matches(&self.bindings, code) {
            self.hud_repeat_brief = true;
        } else if Action::ZoomIn.matches(&self.bindings, code) {
            self.follow.zoom(0.8);
        } else if Action::ZoomOut.matches(&self.bindings, code) {
            self.follow.zoom(1.25);
        }
    }

    fn any(&self, keys: &[KeyCode]) -> bool {
        keys.iter().any(|k| self.held.contains(k))
    }

    const UP: [KeyCode; 2] = [KeyCode::ArrowUp, KeyCode::KeyW];
    const DOWN: [KeyCode; 2] = [KeyCode::ArrowDown, KeyCode::KeyS];
    const LEFT: [KeyCode; 2] = [KeyCode::ArrowLeft, KeyCode::KeyA];
    const RIGHT: [KeyCode; 2] = [KeyCode::ArrowRight, KeyCode::KeyD];
    const SHIFT: [KeyCode; 2] = [KeyCode::ShiftLeft, KeyCode::ShiftRight];

    /// The player's buttons this tick. Nothing but the debug menu's while
    /// the camera flies.
    pub fn input(&self) -> TickInput {
        if self.flying {
            return TickInput::new(self.queued);
        }
        let mut b = Buttons::NONE.with(Buttons::ALL_WEAPONS, self.any(&[KeyCode::NumpadMultiply]));
        for action in Action::SIM {
            b.set(action.layout().1, self.any(action.keys(&self.bindings)));
        }
        let b = Buttons(b.0 | self.queued.0 | self.touched.0);
        TickInput::new(b)
    }

    /// Advance the camera by `dt` seconds, following `player` (the point
    /// to centre on, map pixels, and the simulation's zoom) unless flying.
    /// `ceiling` is the highest the eye may go in normal play.
    pub fn update(&mut self, dt: f32, player: Option<(Vec3, f32)>, ceiling: Option<f32>) {
        let (zoom, ceiling) = match player {
            Some((pos, zoom)) if !self.flying => {
                self.target = pos;
                (zoom, ceiling.filter(|_| !self.free_look))
            }
            _ => {
                self.fly(dt);
                (1.0, None)
            }
        };
        self.follow
            .update(self.target, zoom, ceiling, dt, MIN_EYE_Z);
    }

    fn fly(&mut self, dt: f32) {
        let axis = |neg: [KeyCode; 2], pos: [KeyCode; 2]| {
            f32::from(u8::from(self.any(&pos))) - f32::from(u8::from(self.any(&neg)))
        };
        let x = axis(Self::LEFT, Self::RIGHT);
        let y = axis(Self::UP, Self::DOWN);
        let fast = self.any(&Self::SHIFT);
        // Pan speed follows the zoom, so the screen moves at a steady rate.
        let speed = self.follow.height * if fast { 3.0 } else { 1.0 };
        let dir = Vec2::new(x, y).normalize_or_zero();
        // Screen directions turn with the free-look heading.
        let (s, c) = self.yaw.sin_cos();
        let world = Vec2::new(dir.x * c - dir.y * s, dir.x * s + dir.y * c);
        self.target += Vec3::new(world.x, world.y, 0.0) * speed * dt;
        let max = 256.0 * PX;
        self.target.x = self.target.x.clamp(0.0, max);
        self.target.y = self.target.y.clamp(0.0, max);
    }

    pub fn camera(&self) -> Camera {
        let mut cam = self.follow.camera();
        if self.free_look || self.pitch != 0.0 || self.yaw != 0.0 {
            // Orbit: keep looking at the target from the same distance.
            let dist = cam.eye.z - self.target.z;
            cam.pitch = self.pitch;
            cam.yaw = self.yaw;
            let back = Vec2::new(self.yaw.sin(), -self.yaw.cos()) * -(dist * self.pitch.sin());
            cam.eye = Vec3::new(
                self.target.x + back.x,
                self.target.y + back.y,
                self.target.z + dist * self.pitch.cos(),
            )
            .max(Vec3::new(f32::MIN, f32::MIN, MIN_EYE_Z));
        }
        cam
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn remapped_fire_replaces_the_default_and_preserves_touch_input() {
        let mut controls = Controls::new(Vec3::ZERO);
        controls.bindings.insert(Action::Fire, KeyCode::KeyG);
        controls.held.insert(KeyCode::ControlLeft);
        assert!(!controls.input().held(Buttons::FIRE));
        controls.held.insert(KeyCode::KeyG);
        assert!(controls.input().held(Buttons::FIRE));
        controls.held.clear();
        controls.touch(Buttons::FIRE, true);
        assert!(controls.input().held(Buttons::FIRE));
    }

    #[test]
    fn map_hotkey_and_presets_work() {
        let mut controls = Controls::new(Vec3::ZERO);
        controls.pressed(KeyCode::KeyM);
        assert!(controls.take_map_toggle());
        assert!(!controls.take_map_toggle());

        // Rebind Map to N and verify M no longer triggers it.
        assign_binding(&mut controls.bindings, Action::Map, KeyCode::KeyN).unwrap();
        controls.pressed(KeyCode::KeyM);
        assert!(!controls.take_map_toggle());
        controls.pressed(KeyCode::KeyN);
        assert!(controls.take_map_toggle());

        // Presets populate valid non-conflicting bindings.
        for preset in ControlPreset::ALL {
            let b = preset.bindings();
            assert!(!Action::Forward.label_for(&b).is_empty());
        }
        assert!(assign_binding(&mut controls.bindings, Action::Fire, KeyCode::Escape).is_err());
    }

    #[test]
    fn a_menu_press_is_held_until_a_tick_has_run() {
        let mut c = Controls::new(Vec3::ZERO);
        assert!(!c.input().held(Buttons::ALL_WEAPONS));
        c.tap(Buttons::ALL_WEAPONS);
        assert!(c.tapped(Buttons::ALL_WEAPONS));
        assert!(c.input().held(Buttons::ALL_WEAPONS));
        // Flying, the keys are not the player's, but the menu's still are.
        c.flying = true;
        assert!(c.input().held(Buttons::ALL_WEAPONS));
        c.ticked();
        assert!(!c.input().held(Buttons::ALL_WEAPONS));
    }

    #[test]
    fn a_touched_button_is_held_until_the_finger_lifts() {
        let mut c = Controls::new(Vec3::ZERO);
        let up = touch_button("up").unwrap();
        let fire = touch_button("fire").unwrap();
        c.touch(up, true);
        c.touch(fire, true);
        assert!(c.input().held(Buttons::UP) && c.input().held(Buttons::FIRE));
        // Ticks do not release it, unlike a menu press.
        c.ticked();
        assert!(c.input().held(Buttons::UP));
        c.touch(up, false);
        assert!(!c.input().held(Buttons::UP) && c.input().held(Buttons::FIRE));
        assert_eq!(touch_button("jump"), Some(Buttons::HANDBRAKE));
        assert_eq!(touch_button("nope"), None);
    }
}
