//! Input as the simulation sees it: the buttons held on each tick.
//!
//! The simulation never reads a keyboard. The app turns keys into a
//! [`TickInput`] per tick; a replay is the list of ticks on which the
//! input changed ([`InputLog`]). Presses such as "enter car" are held
//! buttons too; the simulation finds the edges itself.

use crate::hash::{SimHash, StateHasher};
use std::fmt::Write as _;

/// Buttons held during a tick.
#[derive(
    Debug, Clone, Copy, Default, PartialEq, Eq, Hash, serde::Serialize, serde::Deserialize,
)]
pub struct Buttons(pub u16);

impl Buttons {
    pub const NONE: Buttons = Buttons(0);
    /// Forward on foot; accelerate in a car.
    pub const UP: Buttons = Buttons(1 << 0);
    /// Back on foot; brake and reverse in a car.
    pub const DOWN: Buttons = Buttons(1 << 1);
    pub const LEFT: Buttons = Buttons(1 << 2);
    pub const RIGHT: Buttons = Buttons(1 << 3);
    /// Walk instead of run (not in the original, which only runs).
    pub const WALK: Buttons = Buttons(1 << 4);
    pub const FIRE: Buttons = Buttons(1 << 5);
    /// Get in or out of a car.
    pub const ENTER: Buttons = Buttons(1 << 6);
    /// Handbrake in a car; jump on foot.
    pub const HANDBRAKE: Buttons = Buttons(1 << 7);
    /// The original's special key (TAB): horn, siren.
    pub const SPECIAL: Buttons = Buttons(1 << 8);
    pub const WEAPON_NEXT: Buttons = Buttons(1 << 9);
    pub const WEAPON_PREV: Buttons = Buttons(1 << 10);
    /// Keypad `*`: every gun with 99 rounds. The original's key for it,
    /// which it honours only with a name-entry cheat on; ours until the
    /// cheats come (M8).
    pub const ALL_WEAPONS: Buttons = Buttons(1 << 11);

    pub fn contains(self, other: Buttons) -> bool {
        self.0 & other.0 == other.0
    }

    pub fn set(&mut self, other: Buttons, on: bool) {
        if on {
            self.0 |= other.0;
        } else {
            self.0 &= !other.0;
        }
    }

    pub fn with(mut self, other: Buttons, on: bool) -> Buttons {
        self.set(other, on);
        self
    }

    /// Buttons held now that were not held in `before`.
    pub fn pressed_since(self, before: Buttons) -> Buttons {
        Buttons(self.0 & !before.0)
    }
}

/// Modern twin-stick / mouse-aim input for one tick (`None` in Classic controls).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub struct TwinStick {
    /// World-space movement vector in `-127..=127` (`+x` east, `+y` south).
    /// `(0, 0)` stands still.
    pub move_x: i8,
    pub move_y: i8,
    /// Independent aim heading in `0..256` (`0` north, clockwise).
    /// Used on foot (right stick / mouse cursor) and for tank turret aiming.
    pub aim_angle: Option<u8>,
}

/// Everything the player does on one tick.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub struct TickInput {
    pub buttons: Buttons,
    pub twin_stick: Option<TwinStick>,
}

impl TickInput {
    pub fn new(buttons: Buttons) -> Self {
        TickInput {
            buttons,
            twin_stick: None,
        }
    }

    pub fn with_twin_stick(mut self, twin_stick: TwinStick) -> Self {
        self.twin_stick = Some(twin_stick);
        self
    }

    pub fn held(&self, b: Buttons) -> bool {
        self.buttons.contains(b)
    }
}

impl SimHash for TickInput {
    fn sim_hash(&self, h: &mut StateHasher) {
        h.bytes(&self.buttons.0.to_le_bytes());
        if let Some(ts) = self.twin_stick {
            h.u8(1);
            h.u8(ts.move_x as u8);
            h.u8(ts.move_y as u8);
            match ts.aim_angle {
                Some(a) => {
                    h.u8(1);
                    h.u8(a);
                }
                None => h.u8(0),
            }
        }
    }
}

/// A recording: the input from each tick on which it changed.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct InputLog {
    changes: Vec<(u32, TickInput)>,
}

/// The text format's first line.
const LOG_MAGIC: &str = "ppc-input 1";
const LEGACY_LOG_MAGIC: &str = "gfa-input 1";

impl InputLog {
    /// Record the input for `tick`. Ticks must not go backwards.
    pub fn record(&mut self, tick: u32, input: TickInput) {
        let current = self.changes.last().map_or(TickInput::default(), |c| c.1);
        if let Some(&(last, _)) = self.changes.last() {
            assert!(tick >= last, "input log ticks went backwards");
        }
        if input != current {
            self.changes.push((tick, input));
        }
    }

    /// The input in force on `tick`.
    pub fn at(&self, tick: u32) -> TickInput {
        let i = self.changes.partition_point(|c| c.0 <= tick);
        if i == 0 {
            TickInput::default()
        } else {
            self.changes[i - 1].1
        }
    }

    pub fn changes(&self) -> &[(u32, TickInput)] {
        &self.changes
    }

    /// `ppc-input 1`, then one `tick buttons-in-hex [mx my aim|-]` line per change.
    pub fn to_text(&self) -> String {
        let mut s = String::from(LOG_MAGIC);
        s.push('\n');
        for (tick, input) in &self.changes {
            match input.twin_stick {
                None => {
                    let _ = writeln!(s, "{tick} {:04x}", input.buttons.0);
                }
                Some(ts) => match ts.aim_angle {
                    Some(a) => {
                        let _ = writeln!(
                            s,
                            "{tick} {:04x} {} {} {a}",
                            input.buttons.0, ts.move_x, ts.move_y
                        );
                    }
                    None => {
                        let _ = writeln!(
                            s,
                            "{tick} {:04x} {} {} -",
                            input.buttons.0, ts.move_x, ts.move_y
                        );
                    }
                },
            }
        }
        s
    }

    pub fn from_text(text: &str) -> Result<Self, String> {
        let mut lines = text.lines();
        let magic = lines.next().map(str::trim);
        if magic != Some(LOG_MAGIC) && magic != Some(LEGACY_LOG_MAGIC) {
            return Err(format!(
                "not an input log (first line must be `{LOG_MAGIC}`)"
            ));
        }
        let mut log = InputLog::default();
        for (n, line) in lines.enumerate() {
            let line = line.trim();
            if line.is_empty() {
                continue;
            }
            let bad = || format!("input log line {}: `{line}`", n + 2);
            let mut parts = line.split_whitespace();
            let tick: u32 = parts.next().ok_or_else(bad)?.parse().map_err(|_| bad())?;
            let bits = u16::from_str_radix(parts.next().ok_or_else(bad)?, 16).map_err(|_| bad())?;
            let twin_stick = match parts.next() {
                None => None,
                Some(mx_s) => {
                    let move_x: i8 = mx_s.parse().map_err(|_| bad())?;
                    let move_y: i8 = parts.next().ok_or_else(bad)?.parse().map_err(|_| bad())?;
                    let aim_s = parts.next().ok_or_else(bad)?;
                    let aim_angle = if aim_s == "-" {
                        None
                    } else {
                        Some(aim_s.parse::<u8>().map_err(|_| bad())?)
                    };
                    if parts.next().is_some() {
                        return Err(bad());
                    }
                    Some(TwinStick {
                        move_x,
                        move_y,
                        aim_angle,
                    })
                }
            };
            if log.changes.last().is_some_and(|c| c.0 >= tick) {
                return Err(bad());
            }
            let input = match twin_stick {
                Some(ts) => TickInput::new(Buttons(bits)).with_twin_stick(ts),
                None => TickInput::new(Buttons(bits)),
            };
            log.changes.push((tick, input));
        }
        Ok(log)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn log_round_trip() {
        let mut log = InputLog::default();
        let up = TickInput::new(Buttons::UP);
        log.record(0, TickInput::default());
        log.record(3, up);
        log.record(4, up);
        log.record(9, TickInput::new(Buttons::UP.with(Buttons::LEFT, true)));
        log.record(12, TickInput::default());
        assert_eq!(log.changes().len(), 3);
        assert_eq!(log.at(2), TickInput::default());
        assert_eq!(log.at(3), up);
        assert_eq!(log.at(11).buttons, Buttons(5));
        assert_eq!(log.at(500), TickInput::default());
        let text = log.to_text();
        assert_eq!(InputLog::from_text(&text).unwrap(), log);
        assert_eq!(
            InputLog::from_text("gfa-input 1\n3 0001\n")
                .unwrap()
                .to_text()
                .lines()
                .next(),
            Some(LOG_MAGIC)
        );
        assert!(InputLog::from_text("nope").is_err());
    }

    #[test]
    fn edges() {
        let now = Buttons::UP.with(Buttons::ENTER, true);
        assert_eq!(now.pressed_since(Buttons::UP), Buttons::ENTER);
    }

    #[test]
    fn twin_stick_log_round_trip() {
        let mut log = InputLog::default();
        let move_only = TickInput::new(Buttons::NONE).with_twin_stick(TwinStick {
            move_x: 100,
            move_y: -50,
            aim_angle: None,
        });
        let move_and_aim = TickInput::new(Buttons::FIRE).with_twin_stick(TwinStick {
            move_x: -127,
            move_y: 64,
            aim_angle: Some(192),
        });
        log.record(1, move_only);
        log.record(5, move_and_aim);
        log.record(9, TickInput::new(Buttons::UP));
        let text = log.to_text();
        assert_eq!(InputLog::from_text(&text).unwrap(), log);
    }
}
