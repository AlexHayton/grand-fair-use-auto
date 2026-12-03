//! Versioned checkpoint metadata and compressed world/HUD payload.
use crate::{game::Game, hud::HudState};
use bincode::Options as _;
use ppc_assets::{AssetSource, level::Level};
use ppc_sim::world::{Card, Doing, World};

pub const VERSION: u32 = 2;
pub(crate) const MAX_BYTES: usize = 32 << 20;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    Quick,
    Auto,
}

impl Kind {
    pub fn key(self) -> &'static str {
        match self {
            Self::Quick => "quick",
            Self::Auto => "auto",
        }
    }
    pub fn label(self) -> &'static str {
        match self {
            Self::Quick => "Quicksave",
            Self::Auto => "Mission autosave",
        }
    }
}

#[derive(Clone, Debug)]
pub struct Summary {
    pub kind: Kind,
    pub section: u32,
    pub chapter: String,
    pub job: Option<i32>,
    pub tick: u32,
    pub score: i64,
    pub saved_at: i64,
    pub version: u32,
    pub fingerprint: Vec<u8>,
    pub incompatibility: Option<&'static str>,
}
impl Summary {
    pub fn description(&self) -> String {
        let date = chrono::DateTime::from_timestamp_millis(self.saved_at)
            .map(|v| {
                v.with_timezone(&chrono::Local)
                    .format("%Y-%m-%d %H:%M")
                    .to_string()
            })
            .unwrap_or_default();
        let job = self.job.map_or(String::new(), |j| format!(" · job {j}"));
        format!("{} · {date} · {} points{job}", self.chapter, self.score)
    }
}
pub struct Checkpoint {
    pub passed: bool,
    pub meta: Summary,
    pub bytes: Vec<u8>,
}

pub fn identity(src: &dyn AssetSource, level: &Level) -> Result<Vec<u8>, String> {
    let mut hash = blake2s_simd::State::new();
    for path in [
        level.files.dataset.mission_ini(),
        &level.files.map,
        &level.style_path,
    ] {
        let data = src.read(path).map_err(|e| e.to_string())?;
        hash.update(&(data.len() as u64).to_le_bytes())
            .update(&data);
    }
    Ok(hash.finalize().as_bytes().to_vec())
}

/// Reuse the loaded chapter's digest when opening the pause menu.
pub fn check_slots(
    slots: &mut [Summary],
    src: &dyn AssetSource,
    dataset: ppc_assets::Dataset,
    active: Option<(u32, &[u8])>,
) {
    let mut cache = std::collections::BTreeMap::new();
    if let Some((section, id)) = active {
        cache.insert(section, Some(id.to_vec()));
    }
    for slot in slots {
        slot.incompatibility = if slot.version != VERSION {
            Some("Incompatible version")
        } else {
            let digest = cache.entry(slot.section).or_insert_with(|| {
                let files = ppc_assets::level::find(src, dataset, slot.section).ok()?;
                let level = Level::load(src, files).ok()?;
                identity(src, &level).ok()
            });
            (digest.as_ref() != Some(&slot.fingerprint)).then_some("Requires different game data")
        };
    }
}

pub fn unavailable(w: &World) -> Option<&'static str> {
    if w.chapter_result.is_some() {
        Some("Chapter finished")
    } else if w.game_over {
        Some("Game over")
    } else if w.health <= 0
        || w.card != Card::None
        || w.foot_arrest > 0
        || w.bust_timer > 0
        || matches!(w.doing, Doing::Drowning(_))
    {
        Some("Available after respawn")
    } else {
        None
    }
}

impl Checkpoint {
    pub fn capture(
        world: &World,
        hud: &HudState,
        level: &Level,
        fingerprint: &[u8],
        job: Option<i32>,
    ) -> Result<Self, String> {
        let state = world.checkpoint().map_err(|e| e.to_string())?;
        let bytes = bincode::options()
            .with_limit(MAX_BYTES as u64)
            .serialize(&(state, hud))
            .map_err(|e| e.to_string())?;
        let bytes = miniz_oxide::deflate::compress_to_vec_zlib(&bytes, 1);
        if bytes.len() > MAX_BYTES {
            return Err("Checkpoint exceeds the supported size".into());
        }
        Ok(Self {
            passed: world.chapter_result == Some(1),
            meta: Summary {
                kind: if job.is_some() {
                    Kind::Auto
                } else {
                    Kind::Quick
                },
                section: level.files.section,
                chapter: level.files.name.clone(),
                job,
                tick: world.tick,
                score: world.score.score,
                saved_at: chrono::Utc::now().timestamp_millis(),
                version: VERSION,
                fingerprint: fingerprint.to_vec(),
                incompatibility: None,
            },
            bytes,
        })
    }

    pub fn restore(&self, level: &Level, identity: &[u8]) -> Result<(Game, HudState), String> {
        if self.meta.version != VERSION {
            return Err("Incompatible checkpoint version".into());
        }
        if self.meta.fingerprint != identity {
            return Err("Checkpoint requires different game data".into());
        }
        let bytes = miniz_oxide::inflate::decompress_to_vec_zlib_with_limit(&self.bytes, MAX_BYTES)
            .map_err(|_| "Damaged checkpoint")?;
        let (state, hud): (Vec<u8>, HudState) = bincode::options()
            .with_limit(MAX_BYTES as u64)
            .deserialize(&bytes)
            .map_err(|e| e.to_string())?;
        let mut world = Game::new(level).world;
        world
            .restore_checkpoint(&state)
            .map_err(|e| e.to_string())?;
        if self.meta.tick != world.tick || self.meta.score != world.score.score {
            return Err("Checkpoint metadata mismatch".into());
        }
        Ok((Game::of(world), hud))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::save::{CareerSave, SaveStore};
    use ppc_assets::{Dataset, level};
    use ppc_sim::input::{Buttons, TickInput};

    #[test]
    #[ignore = "requires the original game data"]
    fn career_restores_each_checkpoint_and_keeps_current_options() {
        let src = crate::DataPath::resolve(None).unwrap().open().unwrap();
        let dataset = Dataset::Gta;
        let level =
            Level::load(src.as_ref(), level::find(src.as_ref(), dataset, 1).unwrap()).unwrap();
        let mut save = CareerSave::open(src.as_ref(), SaveStore::memory());
        let fingerprint = identity(src.as_ref(), &level).unwrap();
        let mut world = Game::new(&level).world;
        let hud = HudState::new(None, 2);
        let input = TickInput::new(Buttons::UP);
        for job in [None, Some(87)] {
            for _ in 0..41 {
                world.step(input);
            }
            let cp = Checkpoint::capture(&world, &hud, &level, &fingerprint, job).unwrap();
            save.write_checkpoint(dataset, &cp).unwrap();
        }
        save.career.options.text_speed = 3;
        save.commit();
        let slot = save.career.current_slot;
        assert!(
            save.checkpoints((slot + 1) % 8, dataset)
                .unwrap()
                .is_empty()
        );
        assert!(
            save.checkpoints(slot, Dataset::London69)
                .unwrap()
                .is_empty()
        );
        let quick = save.read_checkpoint(dataset, Kind::Quick).unwrap();
        assert_eq!(quick.meta.tick, 41);
        let auto = save.read_checkpoint(dataset, Kind::Auto).unwrap();
        assert_eq!(auto.meta.job, Some(87));
        assert!(auto.restore(&level, &[]).is_err());
        let (mut restored, _) = auto.restore(&level, &fingerprint).unwrap();
        let (mut earlier, _) = quick.restore(&level, &fingerprint).unwrap();
        for _ in 0..41 {
            earlier.world.step(input);
        }
        for _ in 0..60 {
            assert_eq!(world.hash(), restored.world.hash());
            assert_eq!(world.hash(), earlier.world.hash());
            world.step(input);
            restored.world.step(input);
            earlier.world.step(input);
        }
        assert_eq!(save.career.options.text_speed, 3);
        save.reset_player(slot).unwrap();
        assert!(save.checkpoints(slot, dataset).unwrap().is_empty());
    }
}
