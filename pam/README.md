# PAM integration — not implemented

There is intentionally no PAM module in this prototype. Do not add a PAM rule
that treats the demo pixel-comparison result as successful authentication.
A production implementation needs a reviewed PAM module, a trusted local
broker, anti-spoofing/liveness checks, replay protection, secure template
handling, rate limiting, and a tested password fallback/recovery path.

Your existing PAM, SDDM and KDE configuration must remain unchanged.
