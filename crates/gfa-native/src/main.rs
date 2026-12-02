//! `gfa`: Grand Fair Use Auto for desktop.
//!
//! It finds the player's game in the first place that has it:
//!
//! 1. `--data`, `GFA_DATA` or `gfa.local.toml`: a folder holding `GTADATA/`
//!    or the game's archive (`gfa_assets::datapath`);
//! 2. a `.rar` or `.zip` of the game in the program's folder (or, for an
//!    app bundle, the folder holding it);
//! 3. the archive chosen last time ([`remember`]);
//! 4. the setup screen for picking a folder or picking or dropping an archive.
//!
//! An archive is read in place, never unpacked to disk
//! (`gfa_assets::archive`).

mod remember;

use std::path::PathBuf;
use std::process::ExitCode;
use std::str::FromStr;

use clap::Parser;
use gfa_assets::datapath::program_dirs;
use gfa_assets::{DataPath, DataPathError, DataPathOrigin, Dataset};

/// Grand Fair Use Auto: the 1997 game, played from your own data.
#[derive(Parser)]
#[command(version)]
struct Args {
    /// The game: a folder containing GTADATA/, or the .rar or .zip it came
    /// in. Overrides GFA_DATA and gfa.local.toml.
    #[arg(long)]
    data: Option<PathBuf>,
    /// Which game: gta, london69, london61 or windy.
    #[arg(long, value_parser = Dataset::from_str)]
    game: Option<Dataset>,
    /// Mission script section to start in, e.g. 1, 102, 202 (London: 2, 3, 4).
    #[arg(long)]
    level: Option<u32>,
    /// Ignore HD packs and draw the original art.
    #[arg(long)]
    nohd: bool,
    /// Save the first frame as a PNG and quit (a smoke test). Never asks
    /// for the game.
    #[arg(long)]
    screenshot: Option<PathBuf>,
    /// Window size in logical pixels, e.g. 1280x800.
    #[arg(long, default_value = "1280x800", value_parser = parse_size)]
    size: (u32, u32),
}

/// `WIDTHxHEIGHT`.
fn parse_size(s: &str) -> Result<(u32, u32), String> {
    let (w, h) = s.split_once('x').ok_or("expected WIDTHxHEIGHT")?;
    let n = |v: &str| v.trim().parse::<u32>().ok().filter(|&n| n > 0);
    n(w).zip(n(h)).ok_or_else(|| format!("bad size {s}"))
}

/// An archive of the game in the program's folder.
fn beside_program() -> Option<DataPath> {
    let exe = std::env::current_exe().ok()?;
    for dir in program_dirs(&exe) {
        let (found, passed) = DataPath::find_beside(&dir);
        for e in passed {
            log::warn!("passed over: {e}");
        }
        if found.is_some() {
            return found;
        }
    }
    None
}

/// The archive chosen last time, if it is still there and still good.
fn remembered() -> Option<DataPath> {
    let (archive, file) = remember::load()?;
    DataPath::check(&archive, DataPathOrigin::Remembered(file))
        .inspect_err(|e| log::warn!("the game chosen last time cannot be used: {e}"))
        .ok()
}

fn windy_bundle() -> Option<DataPath> {
    gfa_assets::find_windy_city_dir().and_then(|dir| {
        DataPath::check(&dir, DataPathOrigin::BesideProgram)
            .inspect_err(|e| {
                log::warn!("Windy City data at {} cannot be used: {e}", dir.display());
            })
            .ok()
    })
}

fn user_saved_data(configured: Option<DataPath>) -> Option<DataPath> {
    configured.or_else(beside_program).or_else(remembered)
}

fn build_launcher_info(has_payphone_city: bool, saved: Option<&DataPath>) -> gfa_app::LauncherInfo {
    let mut info = gfa_app::LauncherInfo {
        has_payphone_city,
        ..Default::default()
    };
    if let Some(dp) = saved
        && let Ok(src) = dp.open()
    {
        let detected = gfa_assets::Datasets::detect(src.as_ref()).present;
        if !detected.is_empty() {
            let non_windy: Vec<Dataset> = detected
                .iter()
                .copied()
                .filter(|d| *d != Dataset::WindyCity)
                .collect();
            if !non_windy.is_empty() {
                info.saved_datasets = non_windy;
                info.saved_label = Some(
                    dp.root
                        .file_name()
                        .map(|s| s.to_string_lossy().into_owned())
                        .unwrap_or_else(|| dp.root.display().to_string()),
                );
            }
        }
    }
    info
}

fn setup(action: gfa_app::SetupAction) -> Result<Option<gfa_app::SetupSelection>, String> {
    use gfa_app::{SetupAction, SetupSelection};
    let path = match action {
        SetupAction::PlayPayphoneCity => {
            let data = windy_bundle().ok_or_else(|| {
                "Payphone City data is not packed yet. Run `cargo run -p gfa-tool -- pack campaigns/windy_city`.".to_string()
            })?;
            return Ok(Some(SetupSelection {
                data,
                game: Some(Dataset::WindyCity),
            }));
        }
        SetupAction::PlaySaved(ds) => {
            let configured = DataPath::resolve(None).ok();
            let data = user_saved_data(configured).ok_or_else(|| {
                "Could not find the saved game folder or archive anymore.".to_string()
            })?;
            return Ok(Some(SetupSelection {
                data,
                game: Some(ds),
            }));
        }
        SetupAction::Dropped(path) => Some(path),
        SetupAction::ChooseArchive => rfd::FileDialog::new()
            .add_filter("Game archive", &["rar", "zip", "RAR", "ZIP"])
            .pick_file(),
        SetupAction::ChooseFolder => rfd::FileDialog::new()
            .set_title("Choose the folder containing GTADATA")
            .pick_folder(),
        SetupAction::Search => {
            let url = "https://www.google.com/search?q=GTA+1+Directors+Cut";
            #[cfg(target_os = "macos")]
            let mut cmd = std::process::Command::new("open");
            #[cfg(windows)]
            let mut cmd = {
                let mut c = std::process::Command::new("rundll32.exe");
                c.arg("url.dll,FileProtocolHandler");
                c
            };
            #[cfg(not(any(target_os = "macos", windows)))]
            let mut cmd = std::process::Command::new("xdg-open");
            let result = cmd.arg(url).status().map_err(|e| e.to_string())?;
            if !result.success() {
                return Err("Could not open Google in your browser".into());
            }
            return Ok(None);
        }
        SetupAction::Quit => return Ok(None),
    };
    let Some(path) = path else { return Ok(None) };
    let data = DataPath::check(&path, DataPathOrigin::Chosen).map_err(|e| e.to_string())?;
    if gfa_assets::Datasets::detect(data.open().map_err(|e| e.to_string())?.as_ref())
        .present
        .is_empty()
    {
        return Err(
            "No game mission file found. Choose the game archive or its installed folder.".into(),
        );
    }
    if let Err(e) = remember::save(&data.root) {
        log::warn!("Could not remember game data: {e}");
    }
    Ok(Some(SetupSelection { data, game: None }))
}

fn main() -> ExitCode {
    env_logger::Builder::from_env(
        env_logger::Env::default().default_filter_or("info,wgpu_core=warn,wgpu_hal=warn,naga=warn"),
    )
    .init();
    let args = Args::parse();

    // Before any dialog: on macOS the event loop must own the application.
    let event_loop = match gfa_app::NativeLoop::new() {
        Ok(l) => l,
        Err(e) => {
            log::error!("{e}");
            return ExitCode::FAILURE;
        }
    };

    let configured = match DataPath::resolve(args.data.as_deref()) {
        Ok(d) => Some(d),
        // An explicit --data that is wrong is a hard error.
        Err(e) if args.data.is_some() => {
            log::error!("{e}");
            return ExitCode::FAILURE;
        }
        Err(DataPathError::NotConfigured) => None,
        Err(e) => {
            log::warn!("{e}");
            None
        }
    };
    let unattended = args.screenshot.is_some();
    let explicit_launch =
        args.data.is_some() || args.game.is_some() || args.level.is_some() || unattended;
    let saved = user_saved_data(configured);
    let launcher = build_launcher_info(windy_bundle().is_some(), saved.as_ref());
    let mut default_game = Dataset::Gta;
    let data = if !explicit_launch {
        None
    } else if args.game == Some(Dataset::WindyCity) && args.data.is_none() {
        windy_bundle()
    } else {
        saved.or_else(|| {
            if args.game.is_none()
                && let Some(d) = windy_bundle()
            {
                default_game = Dataset::WindyCity;
                Some(d)
            } else {
                None
            }
        })
    };
    if data.is_none() && unattended {
        log::error!(
            "no game chosen: select the game's .rar or .zip, put it beside the program, \
             or pass --data"
        );
        return ExitCode::FAILURE;
    }

    let config = gfa_app::AppConfig {
        data,
        setup: Some(setup),
        show_menu: args.game.is_none() && args.level.is_none() && !unattended,
        launcher,
        game: args.game.unwrap_or(default_game),
        level: args.level.unwrap_or(1),
        no_hd: args.nohd,
        screenshot: args.screenshot,
        size: args.size,
    };
    match event_loop.run(config) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            log::error!("{e}");
            ExitCode::FAILURE
        }
    }
}
