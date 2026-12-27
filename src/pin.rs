//! Backup PIN for locked apps. Uses the same pin.json as the website lock.

use std::{
    fs,
    path::PathBuf,
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

const MAX_WRONG: u64 = 5;
const WAIT_SECONDS: u64 = 60;

fn folder() -> Option<PathBuf> {
    std::env::var_os("HOME").map(|home| PathBuf::from(home).join(".local/share/rustface"))
}

fn dialog(args: &[&str]) -> Option<String> {
    let output = Command::new("kdialog")
        .args(["--title", "RustFace"])
        .args(args)
        .output()
        .ok()?;
    output
        .status
        .success()
        .then(|| String::from_utf8_lossy(&output.stdout).trim_end().to_string())
}

fn unhex(text: &str) -> Option<Vec<u8>> {
    if !text.is_ascii() || text.len() % 2 != 0 {
        return None;
    }
    (0..text.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&text[i..i + 2], 16).ok())
        .collect()
}

/// Reads one value from {"salt": "..", "hash": ".."}.
fn field(json: &str, name: &str) -> Option<Vec<u8>> {
    let mut parts = json.split('"');
    parts.find(|part| *part == name)?;
    unhex(parts.nth(1)?)
}

fn matches(pin: &str, salt: &[u8], expected: &[u8]) -> bool {
    // Same settings as set-pin.py: n = 2^14, r = 8, p = 1, 64 bytes.
    let Ok(params) = scrypt::Params::new(14, 8, 1, 32) else {
        return false;
    };
    let mut digest = [0u8; 64];
    if expected.len() != digest.len()
        || scrypt::scrypt(pin.as_bytes(), salt, &params, &mut digest).is_err()
    {
        return false;
    }
    // Compare every byte, so timing does not reveal how close a guess was.
    digest.iter().zip(expected).fold(0u8, |d, (a, b)| d | (a ^ b)) == 0
}

/// Shows the PIN box. True only for the correct PIN.
pub fn ask() -> bool {
    let Some(folder) = folder() else { return false };
    let Ok(json) = fs::read_to_string(folder.join("pin.json")) else {
        dialog(&["--sorry", "Face not recognised, and no PIN is set."]);
        return false;
    };
    let (Some(salt), Some(expected)) = (field(&json, "salt"), field(&json, "hash")) else {
        dialog(&["--sorry", "The PIN file is damaged. Run set-pin.py again."]);
        return false;
    };

    // Wrong tries are saved, so reopening the app does not reset the count.
    let tries_file = folder.join("app-pin-tries");
    let saved = fs::read_to_string(&tries_file).unwrap_or_default();
    let mut numbers = saved.split_whitespace().map(|n| n.parse().unwrap_or(0));
    let mut wrong: u64 = numbers.next().unwrap_or(0);
    let blocked_until: u64 = numbers.next().unwrap_or(0);
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_or(0, |d| d.as_secs());
    if now < blocked_until {
        let message = format!("Too many tries. Wait {} seconds.", blocked_until - now);
        dialog(&["--sorry", &message]);
        return false;
    }

    let Some(pin) = dialog(&["--password", "Face not recognised. Enter your RustFace PIN:"]) else {
        return false;
    };
    // Count the try before checking it; if it cannot be saved, refuse.
    wrong += 1;
    let until = if wrong >= MAX_WRONG { now + WAIT_SECONDS } else { 0 };
    let record = format!("{} {until}", if until > 0 { 0 } else { wrong });
    if fs::write(&tries_file, record).is_err() {
        return false;
    }
    if !matches(&pin, &salt, &expected) {
        dialog(&["--sorry", "Wrong PIN."]);
        return false;
    }
    fs::write(&tries_file, "0 0").is_ok()
}
