#![allow(dead_code)]
#![allow(dead_code)]
//! Authentication integration is intentionally disabled in this prototype.
//! Do not wire demo face similarity into PAM or a desktop login greeter.

#[derive(Debug)]
pub enum AuthError {
    NotImplemented,
}

/// Always refuses authentication until a separately audited authentication
/// design with liveness detection, replay protection and PAM integration exists.
#[allow(dead_code)]
pub fn authenticate() -> Result<(), AuthError> {
    Err(AuthError::NotImplemented)
}
