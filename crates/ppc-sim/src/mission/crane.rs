//! Dock exports, following AmiGTA1's crane_offer, cranes_tick and crane_hold.
use crate::script_world::ScriptWorld;
use serde::{Deserialize, Serialize};

/// A car on the hook. The renderer uses the style index and the mission uses the model ID.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Cargo {
    pub model_index: usize,
    pub model: u8,
    pub remap: i32,
    pub angle: i32,
    pub damage: i32,
    pub value: i16,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
enum Motion {
    Idle,
    Reach {
        serial: u64,
        origin: (i32, i32),
        missing: u8,
    },
    Carry(Cargo),
    Lower(Cargo, u8),
    Shift(Cargo),
    Return,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub(crate) struct Demand {
    pub model: i32,
    pub remap: i32,
    pub remaining: i32,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Crane {
    home: [i32; 3],
    direction: i32,
    pub angle: i32,
    offset: i32,
    motion: Motion,
    hold: Vec<u8>,
    pub(crate) demand: Option<Demand>,
    pub(crate) result: Option<bool>,
}

impl Crane {
    pub(crate) fn new(pos: [i32; 3], direction: i32, turn: i32) -> Self {
        Self {
            home: pos.map(|v| v << 15),
            direction: if direction < 0 { -1 } else { 1 },
            angle: (turn / 4) & 255,
            offset: 0,
            motion: Motion::Idle,
            hold: Vec::new(),
            demand: None,
            result: None,
        }
    }

    pub fn position(&self) -> [i32; 3] {
        let [x, y, z] = self.home;
        [x, y - self.direction * self.offset, z]
    }

    pub fn cargo(&self) -> Option<Cargo> {
        match self.motion {
            Motion::Carry(car) | Motion::Lower(car, _) | Motion::Shift(car) => Some(car),
            _ => None,
        }
    }

    pub(crate) fn active(&self) -> bool {
        self.motion != Motion::Idle
            || !self.hold.is_empty()
            || self.demand.is_some()
            || self.result.is_some()
    }

    pub(crate) fn offer(&mut self, bay: [i32; 3], w: &mut dyn ScriptWorld) -> bool {
        let Some(serial) = w.player_car() else {
            return false;
        };
        let Some(origin) = w.car_pos(serial) else {
            return false;
        };
        if (origin.0 >> 22, origin.1 >> 22) != (bay[0], bay[1]) {
            return false;
        }
        let Some(model) = w.trigger_car_model() else {
            return false;
        };
        let refusal = if matches!(model, 4 | 32) {
            Some("crane_nopolice")
        } else if w.car_length(serial).is_some_and(|length| length > 64) {
            Some("crane_long")
        } else if w.export_bombed(serial) {
            Some("crane_nobomb")
        } else if self.motion != Motion::Idle {
            Some("crane2")
        } else if self.hold.len() >= 6 {
            Some("crane1")
        } else if w.car_health(serial) <= 0 {
            Some("crane3")
        } else if w.export_mission_car(serial) {
            Some("crane4")
        } else {
            None
        };
        if let Some(key) = refusal {
            w.crane_message(key, None);
            return false;
        }
        let other = self
            .demand
            .is_some_and(|d| d.remaining > 0 && d.model >= 0 && d.model != i32::from(model));
        w.crane_message(if other { "crane5" } else { "crane0" }, None);
        self.result = None;
        self.motion = Motion::Reach {
            serial,
            origin,
            missing: 0,
        };
        true
    }

    fn move_to(&mut self, target: i32) -> bool {
        // The gantry travels one original pixel (half a simulation pixel) per DOS frame.
        const STEP: i32 = 1 << 15;
        self.offset += (target - self.offset).clamp(-STEP, STEP);
        self.offset == target
    }

    pub(crate) fn tick(&mut self, index: usize, w: &mut dyn ScriptWorld) {
        match self.motion {
            Motion::Idle => {
                if self.hold.len() == 6
                    && let Some((x, y)) = w.trigger_block()
                    && (x.abs_diff(self.home[0] >> 21) > 20 || y.abs_diff(self.home[1] >> 21) > 20)
                {
                    self.hold.clear();
                }
            }
            Motion::Reach {
                serial,
                origin,
                missing,
            } => {
                if let Some((x, y)) = w.car_pos(serial) {
                    if x.abs_diff(origin.0) <= 64 << 16 && y.abs_diff(origin.1) <= 64 << 16 {
                        self.motion = Motion::Reach {
                            serial,
                            origin,
                            missing: 0,
                        };
                        if self.move_to(64 << 16)
                            && let Some(car) = w.lift_export(serial, index)
                        {
                            self.motion = Motion::Carry(car);
                        }
                        return;
                    }
                } else if missing < 22 {
                    self.motion = Motion::Reach {
                        serial,
                        origin,
                        missing: missing + 1,
                    };
                    return;
                }
                w.crane_message("crane_screwed", None);
                self.result = Some(false);
                self.motion = Motion::Return;
            }
            Motion::Carry(car) => {
                if self.move_to(0) {
                    self.motion = Motion::Lower(car, 30)
                }
            }
            Motion::Lower(car, n) => {
                self.motion = if n <= 1 {
                    Motion::Shift(car)
                } else {
                    Motion::Lower(car, n - 1)
                }
            }
            Motion::Shift(car) => {
                if self.move_to(32 << 16) {
                    self.unload(car, w);
                    self.result = Some(true);
                    self.motion = Motion::Return;
                }
            }
            Motion::Return => {
                if self.move_to(0) {
                    self.motion = Motion::Idle;
                }
            }
        }
    }

    fn unload(&mut self, car: Cargo, w: &mut dyn ScriptWorld) {
        let copies = self
            .hold
            .iter()
            .filter(|&&model| model == car.model)
            .count() as i32;
        self.hold.push(car.model);
        let damage = car.damage.clamp(0, 100);
        if damage == 100 {
            w.crane_message("crane_wreck", None);
            return;
        }
        if copies > 0 {
            w.crane_message(
                if copies == 1 {
                    "duplicate_model"
                } else {
                    "duplicate_models"
                },
                None,
            );
        }
        let price =
            (i64::from(car.value) * 1000 * i64::from(100 - damage) / 100 / i64::from(copies + 1))
                .max(1000) as i32;
        w.pay(price);
        if let Some(demand) = &mut self.demand
            && demand.model == i32::from(car.model)
            && (demand.remap < 0 || demand.remap == car.remap)
            && demand.remaining > 0
        {
            demand.remaining -= 1;
        }
        let key = if damage == 0 {
            "crane-excellent"
        } else {
            ["cranecar0", "cranecar1", "cranecar2", "cranecar3"][(damage / 25) as usize]
        };
        w.crane_message(key, Some(price));
    }
}
