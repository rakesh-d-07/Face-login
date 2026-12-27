//! Face check before a desktop app starts. Stops casual access only.

use std::{
    ffi::OsString,
    fs,
    io::Write,
    os::unix::process::CommandExt,
    path::{Path, PathBuf},
    process::Command,
};

use crate::{liveness, pin};

/// First line of every entry we create, so `unlock` only removes our own.
const MARK: &str = "# added by RustFace lock-app";
const FOLDERS: &[&str] = &[
    "/usr/share/applications",
    "/usr/local/share/applications",
    "/var/lib/snapd/desktop/applications",
    "/var/lib/flatpak/exports/share/applications",
];

fn error(message: impl Into<String>) -> opencv::Error {
    opencv::Error::new(opencv::core::StsError, message.into())
}

fn notify(message: &str) {
    // Only a hint for the user, so a missing notify-send is not an error.
    let _ = Command::new("notify-send")
        .args(["-t", "5000", "RustFace", message])
        .status();
}

/// `rustface run COMMAND...`: starts the command only after face and blink.
pub fn run(mut args: impl Iterator<Item = OsString>) -> opencv::Result<()> {
    let program = args
        .next()
        .ok_or_else(|| error("Usage: rustface run COMMAND..."))?;
    notify("Look at the camera and blink");
    // A camera error also falls back to the PIN.
    // Wayland will not let a window choose its place, so draw this one
    // through XWayland. Your setting is restored before the app starts.
    let platform = std::env::var_os("QT_QPA_PLATFORM");
    std::env::set_var("QT_QPA_PLATFORM", "xcb");
    let face_ok = matches!(liveness::verify_blink(true), Ok(true));
    match platform {
        Some(value) => std::env::set_var("QT_QPA_PLATFORM", value),
        None => std::env::remove_var("QT_QPA_PLATFORM"),
    }
    if !face_ok && !pin::ask() {
        notify("App not opened.");
        return Err(error("Not unlocked. App not opened."));
    }
    // exec only returns if the program could not be started.
    let failure = Command::new(&program).args(args).exec();
    Err(error(format!("Could not start {program:?}: {failure}")))
}

/// Path of your private copy of an app's menu entry.
fn own_entry(name: &str) -> opencv::Result<PathBuf> {
    if !name.ends_with(".desktop") || Path::new(name).file_name() != Some(name.as_ref()) {
        return Err(error("Give a file name such as firefox.desktop"));
    }
    let home = std::env::var_os("HOME").ok_or_else(|| error("HOME is not set"))?;
    Ok(PathBuf::from(home).join(".local/share/applications").join(name))
}

pub fn lock(name: &str) -> opencv::Result<()> {
    let copy = own_entry(name)?;
    let source = FOLDERS
        .iter()
        .map(|folder| Path::new(folder).join(name))
        .find(|path| path.is_file())
        .ok_or_else(|| error(format!("No app called {name} found.")))?;
    let text = fs::read_to_string(source).map_err(|e| error(e.to_string()))?;
    let program = std::env::current_exe().map_err(|e| error(e.to_string()))?;

    let mut entry = format!("{MARK}\n");
    for line in text.lines() {
        // D-Bus activation would start the app without running Exec.
        if line.starts_with("DBusActivatable=") {
            continue;
        }
        match line.strip_prefix("Exec=") {
            Some(command) => {
                entry.push_str(&format!("Exec=\"{}\" run {command}\n", program.display()))
            }
            None => {
                entry.push_str(line);
                entry.push('\n');
            }
        }
    }

    fs::create_dir_all(copy.parent().expect("entry path has a parent"))
        .map_err(|e| error(e.to_string()))?;
    // create_new: never overwrite an entry you already have.
    fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&copy)
        .and_then(|mut file| file.write_all(entry.as_bytes()))
        .map_err(|e| error(format!("Nothing changed, {}: {e}", copy.display())))?;
    println!("Locked: {name}");
    Ok(())
}

pub fn unlock(name: &str) -> opencv::Result<()> {
    let copy = own_entry(name)?;
    if !fs::read_to_string(&copy).is_ok_and(|text| text.starts_with(MARK)) {
        return Err(error("That app was not locked by RustFace."));
    }
    fs::remove_file(copy).map_err(|e| error(e.to_string()))?;
    println!("Lock removed: {name}");
    Ok(())
}
