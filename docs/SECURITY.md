# Security & SSRF Protection

## SSRF Hardening (`backend/app/security/ssrf.py`)
Every user-submitted URL and every HTTP redirect hop is validated before connection:
- Only `http://` and `https://` schemes are allowed.
- Embedded credentials (`user:pass@host`) are rejected.
- Internal hostnames (`localhost`, `postgres`, `redis`, `ollama`, `browser-worker`, `metadata.google.internal`, `*.internal`, `*.local`) are blocked.
- Direct IP literals and DNS-resolved IPv4/IPv6 addresses are checked against private, loopback, link-local, multicast, reserved, unspecified, and cloud metadata (`169.254.169.254`) ranges.
- The Playwright `browser-worker` runs on an isolated Docker network (`browser_isolated`) with no access to PostgreSQL, Redis, or Ollama.

## Application Security
- Password hashing: Argon2id (`argon2-cffi`)
- Authentication: Short-lived JWT access tokens + rotated refresh tokens stored as SHA-256 hashes
- Authorization: Strict workspace membership checks on every website, audit, finding, report, and analytics endpoint; RBAC `require_admin` guard on `/api/v1/admin/*`
- AI Prompt-Injection Defense: Untrusted webpage text is sanitized before optional local Ollama inference, and outputs are strictly validated with Pydantic schemas.
- Security Headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`.
