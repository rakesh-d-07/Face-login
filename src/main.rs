mod apps;
mod auth;
mod camera;
mod detector;
mod enrollment;
mod liveness;
mod pin;
mod recognizer;

use std::{env, process};

fn print_help() {
    println!("RustFace v0.1 — on-demand face recognition prototype\n\nUSAGE:\n  rustface preview          Open webcam and detect faces\n  rustface enroll           Capture and save a face template\n  rustface verify-demo      Compare webcam face with saved template (NOT login)\n  rustface status           Show whether an enrollment exists\n  rustface help             Show this help\n\nThe demo verifier is not secure authentication and must not be used to unlock a computer.");
}

fn run() -> opencv::Result<()> {
    let command = env::args().nth(1).unwrap_or_else(|| "help".to_string());
    match command.as_str() {
        "preview" => camera::preview(),
        "enroll" => enrollment::enroll(),
        "verify-demo" => recognizer::verify_demo(),
        "verify-blink" => liveness::verify_blink(true).map(|_| ()),
        // Exit code: 0 = match, 1 = no match, 2 = error.
        "auth" => match liveness::verify_blink(false) {
            Ok(matched) => process::exit(if matched { 0 } else { 1 }),
            Err(error) => {
                eprintln!("RustFace error: {error}");
                process::exit(2);
            }
        },
        "run" => apps::run(env::args_os().skip(2)),
        "lock" => apps::lock(&env::args().nth(2).unwrap_or_default()),
        "unlock" => apps::unlock(&env::args().nth(2).unwrap_or_default()),
        "status" => {
            let path = enrollment::template_path();
            if path.exists() {
                println!("Enrollment found: {}", path.display());
            } else {
                println!("No face enrollment found. Run: rustface enroll");
            }
            Ok(())
        }
        "help" | "--help" | "-h" => {
            print_help();
            Ok(())
        }
        other => {
            eprintln!("Unknown command: {other}");
            print_help();
            process::exit(2);
        }
    }
}

fn main() {
    if let Err(error) = run() {
        eprintln!("RustFace error: {error}");
        process::exit(1);
    }
}
