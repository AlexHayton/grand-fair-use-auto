use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-changed=../../assets/icon/payphone-city.ico");

    if env::var("CARGO_CFG_TARGET_OS").as_deref() != Ok("windows") {
        return;
    }

    let manifest_dir = PathBuf::from(env::var("CARGO_MANIFEST_DIR").expect("CARGO_MANIFEST_DIR"));
    let ico_path = manifest_dir
        .join("..")
        .join("..")
        .join("assets")
        .join("icon")
        .join("payphone-city.ico");
    if !ico_path.exists() {
        panic!("missing Windows app icon at {}", ico_path.display());
    }

    let out_dir = PathBuf::from(env::var("OUT_DIR").expect("OUT_DIR"));
    let rc_path = out_dir.join("payphone-city.rc");
    let ico_rc_str = ico_path.to_string_lossy().replace('\\', "/");
    fs::write(&rc_path, format!("1 ICON \"{ico_rc_str}\"\n")).expect("write payphone-city.rc");

    let target_env = env::var("CARGO_CFG_TARGET_ENV").unwrap_or_default();
    if target_env == "msvc" {
        let res_path = out_dir.join("payphone-city.res");
        let rc_exe = find_msvc_rc().expect(
            "could not find Windows SDK rc.exe (install Windows SDK or add rc.exe to PATH)",
        );
        let status = Command::new(&rc_exe)
            .arg("/nologo")
            .arg("/fo")
            .arg(&res_path)
            .arg(&rc_path)
            .status()
            .unwrap_or_else(|e| panic!("failed to run {}: {e}", rc_exe.display()));
        assert!(status.success(), "rc.exe failed with {status}");
        println!(
            "cargo:rustc-link-arg-bin=payphone-city={}",
            res_path.display()
        );
    } else {
        let obj_path = out_dir.join("payphone-city.o");
        let windres = find_windres().expect(
            "could not find windres (install MinGW-w64 binutils and ensure windres is on PATH)",
        );
        let status = Command::new(&windres)
            .arg("-i")
            .arg(&rc_path)
            .arg("-o")
            .arg(&obj_path)
            .arg("-O")
            .arg("coff")
            .status()
            .unwrap_or_else(|e| panic!("failed to run {}: {e}", windres.display()));
        assert!(status.success(), "windres failed with {status}");
        println!(
            "cargo:rustc-link-arg-bin=payphone-city={}",
            obj_path.display()
        );
    }
}

fn find_windres() -> Option<PathBuf> {
    let arch = env::var("CARGO_CFG_TARGET_ARCH").unwrap_or_default();
    let prefixed = match arch.as_str() {
        "x86_64" => "x86_64-w64-mingw32-windres",
        "x86" => "i686-w64-mingw32-windres",
        "aarch64" => "aarch64-w64-mingw32-windres",
        _ => "",
    };
    for candidate in [prefixed, "windres", "llvm-windres"] {
        if !candidate.is_empty() && command_exists(candidate) {
            return Some(PathBuf::from(candidate));
        }
    }
    None
}

fn find_msvc_rc() -> Option<PathBuf> {
    if command_exists("rc.exe") {
        return Some(PathBuf::from("rc.exe"));
    }
    if command_exists("rc") {
        return Some(PathBuf::from("rc"));
    }

    let arch_dir = match env::var("CARGO_CFG_TARGET_ARCH").as_deref() {
        Ok("aarch64") => "arm64",
        Ok("x86") => "x86",
        _ => "x64",
    };

    for root in [
        r"C:\Program Files (x86)\Windows Kits\10\bin",
        r"C:\Program Files\Windows Kits\10\bin",
    ] {
        let bin_dir = Path::new(root);
        let Ok(entries) = fs::read_dir(bin_dir) else {
            continue;
        };
        let mut versions: Vec<PathBuf> = entries
            .filter_map(|e| e.ok().map(|e| e.path()))
            .filter(|p| p.is_dir())
            .collect();
        versions.sort();
        versions.reverse();
        for ver in versions {
            let candidate = ver.join(arch_dir).join("rc.exe");
            if candidate.is_file() {
                return Some(candidate);
            }
        }
    }
    None
}

fn command_exists(cmd: &str) -> bool {
    Command::new(cmd)
        .arg("--version")
        .output()
        .or_else(|_| Command::new(cmd).arg("/?").output())
        .is_ok()
}
