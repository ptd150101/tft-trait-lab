#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use serde::Deserialize;
use serde_json::Value;
use std::{path::PathBuf, process::Command};
use tauri::Manager;

fn default_jazz_mode() -> String { "prefer".into() }

#[derive(Deserialize)]
struct Request {
    level: u8, slots: u8, carry: String, tank: String,
    emblems: Vec<String>, unlocked: Vec<String>, ban: Vec<String>, require: Vec<String>,
    items: Vec<String>, stars: Vec<String>, default_stars: u8, min_tanks: u8,
    min_traits: u8, top: u8, seconds: u8, require_core_traits: bool,
    #[serde(default = "default_jazz_mode")]
    jazz_mode: String,
}
fn root(app: &tauri::AppHandle) -> Result<PathBuf, String> {
    let mut candidates = Vec::new();
    if let Some(v) = std::env::var_os("TFT_MILP_HOME") { candidates.push(PathBuf::from(v)); }
    candidates.push(PathBuf::from(env!("CARGO_MANIFEST_DIR")).join(".."));
    if let Ok(p) = app.path().resource_dir() { candidates.push(p); }
    candidates.into_iter().find(|p| p.join("solver.py").is_file() && p.join("data/champions.tsv").is_file()).and_then(|p| p.canonicalize().ok()).ok_or("Không tìm thấy solver.py và data. Đặt TFT_MILP_HOME trỏ tới thư mục project.".into())
}
fn run(root: PathBuf, r: Request) -> Result<Value, String> {
    let venv = root.join(if cfg!(windows) { ".venv/Scripts/python.exe" } else { ".venv/bin/python" });
    let mut cmd = if let Some(p) = std::env::var_os("TFT_PYTHON") { Command::new(p) } else if venv.exists() { Command::new(venv) } else if cfg!(windows) { let mut c = Command::new("py"); c.arg("-3"); c } else { Command::new("python3") };
    #[cfg(windows)] { use std::os::windows::process::CommandExt; cmd.creation_flags(0x08000000); }
    cmd.current_dir(&root).env("PYTHONIOENCODING","utf-8").arg(root.join("solver.py")).arg("--json");
    for (k,v) in [("level",r.level.to_string()),("slots",r.slots.to_string()),("carry",r.carry),("tank",r.tank),("emblems",r.emblems.join(",")),("unlocked",r.unlocked.join(",")),("ban",r.ban.join(",")),("require",r.require.join(",")),("items",r.items.join(",")),("stars",r.stars.join(",")),("default-stars",r.default_stars.to_string()),("min-tanks",r.min_tanks.to_string()),("min-traits",r.min_traits.to_string()),("top",r.top.to_string()),("seconds",r.seconds.to_string())] { cmd.arg(format!("--{k}")).arg(v); }
    cmd.arg("--jazz-mode").arg(r.jazz_mode);
    if r.require_core_traits { cmd.arg("--require-core-traits"); }
    let out = cmd.output().map_err(|e| format!("Không chạy được Python: {e}. Chạy setup.ps1 trước."))?;
    if !out.status.success() { return Err(String::from_utf8_lossy(&out.stderr).trim().to_string()); }
    serde_json::from_slice(&out.stdout).map_err(|e| format!("Solver trả dữ liệu lỗi: {e}"))
}
#[tauri::command]
async fn solve(app: tauri::AppHandle, request: Request) -> Result<Value, String> {
    let path = root(&app)?;
    tauri::async_runtime::spawn_blocking(move || run(path, request)).await.map_err(|e| e.to_string())?
}
fn main() { tauri::Builder::default().invoke_handler(tauri::generate_handler![solve]).run(tauri::generate_context!()).expect("TFT Trait Lab failed"); }
