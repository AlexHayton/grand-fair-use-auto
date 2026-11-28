//! The fixed simulation tick (`140/3 Hz` ≈ `46.667 Hz`) and the DOS game-frame
//! beat (`70/3 Hz` ≈ `23.333 Hz`, exact half-rate).
//!
//! The original `GTA8.EXE` runs at `23.333 Hz` (`3` frames of a `70.081 Hz`
//! VGA refresh = `42.857 ms`/frame). Running our base simulation at exact `2×`
//! that rate (`140/3 Hz`, `21.429 ms`/tick) keeps on-foot movement and input
//! latency snappy while putting every `23.333 Hz` subsystem on an exact,
//! jitter-free every-other-tick beat:
//!
//! | Subsystem                               | Rate      | Clock                         |
//! |-----------------------------------------|-----------|-------------------------------|
//! | vehicle physics, mission script, shops  | 23.333 Hz | [`is_dos_frame`] (every 2nd)  |
//! | weapons (cooldowns, shots, splats)      | 23.333 Hz | [`is_dos_frame`] (every 2nd)  |
//! | DOS camera, score streak                | 23.333 Hz | [`is_dos_frame`] (every 2nd)  |
//! | traffic lights                          | 23.333 Hz | [`dos_frames`] (`ticks / 2`)  |
//! | trains, marks (blood, smoke)            | 23.333 Hz | [`Half`] / every 2nd tick     |
//! | player walk, traffic, peds, fires       | 46.667 Hz | every tick                    |
//!
//! How many ticks to run per rendered frame is decided outside the
//! simulation, by the app's pacer: wall-clock time never reaches here.

/// Exact rational simulation frequency: `SIM_HZ_NUM / SIM_HZ_DEN` (`140/3 Hz` ≈ `46.667 Hz`).
pub const SIM_HZ_NUM: u32 = 140;
pub const SIM_HZ_DEN: u32 = 3;
/// Simulation ticks per second as `f32` (`46.6667 Hz`).
pub const SIM_HZ_F32: f32 = SIM_HZ_NUM as f32 / SIM_HZ_DEN as f32;
/// Simulation ticks per second as `f64` (`46.6667 Hz`).
pub const SIM_HZ_F64: f64 = SIM_HZ_NUM as f64 / SIM_HZ_DEN as f64;

/// Exact rational tick period: `TICK_NUM_US / TICK_DEN` microseconds (`3_000_000 / 140` µs).
pub const TICK_NUM_US: u64 = 1_000_000 * SIM_HZ_DEN as u64;
pub const TICK_DEN: u64 = SIM_HZ_NUM as u64;

/// DOS game frames (`23.333 Hz`) elapsed after `ticks` simulation ticks (`46.667 Hz`).
pub const fn dos_frames(ticks: u64) -> u64 {
    ticks / 2
}

/// True on the ticks that step the `23.333 Hz` DOS game-frame subsystems
/// (ticks 2, 4, 6, … — exact uniform `42.857 ms` spacing).
pub const fn is_dos_frame(tick: u32) -> bool {
    tick > 0 && (tick & 1) == 0
}

/// A subsystem that runs every other tick (`23.333 Hz`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, serde::Serialize, serde::Deserialize)]
pub struct Half {
    flag: bool,
    runs_when_set: bool,
}

impl Half {
    /// `runs_first`: whether the very first tick runs.
    pub const fn new(runs_first: bool) -> Self {
        Half {
            flag: false,
            runs_when_set: runs_first,
        }
    }

    /// Advance one tick; true if the subsystem runs on it.
    pub fn step(&mut self) -> bool {
        self.flag = !self.flag;
        self.flag == self.runs_when_set
    }

    /// Where in its two-tick cycle it is, for state hashes.
    pub fn phase(&self) -> bool {
        self.flag
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn halves() {
        let mut script = Half::new(false);
        let mut marks = Half::new(true);
        let s: Vec<bool> = (0..4).map(|_| script.step()).collect();
        let m: Vec<bool> = (0..4).map(|_| marks.step()).collect();
        assert_eq!(s, [false, true, false, true]);
        assert_eq!(m, [true, false, true, false]);
    }

    #[test]
    fn dos_frame_is_exact_half_rate() {
        assert!(!is_dos_frame(0));
        let steps: Vec<bool> = (1..=6).map(is_dos_frame).collect();
        assert_eq!(steps, [false, true, false, true, false, true]);
        assert_eq!((1..=140).filter(|&t| is_dos_frame(t)).count(), 70);
        assert_eq!(dos_frames(140), 70);
    }
}
