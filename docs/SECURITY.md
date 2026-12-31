# Security

## Implemented

| Control | Where |
| --- | --- |
| API keys stored as salted SHA-256 hashes | `api/app/auth.py` |
| Three roles (viewer, engineer, admin) with per-route enforcement | `auth.require()` on every mutating endpoint |
| Per-key rate limiting (default 120 requests/minute) | `main.rate_limit` |
| Audit trail on writes | `db.audit`, `GET /api/audit` (admin only) |
| Upload size cap (12 MB) and content-type handling | `POST /api/documents` |
| Explicit CORS origin list | `main.py` |
| Input validation and length limits | Pydantic models |
| SQL injection resistance | Parameterised queries throughout |
| Frontend: no secrets in the bundle, key held in local storage only | `web/app/workspace/page.tsx` |

## Not implemented, and why

- **Prompt-injection defences.** No language model receives document text in this phase, so there is no prompt to inject into. This must be built before a model is added: retrieved text would need provenance labelling and instruction/data separation.
- **Encryption at rest.** The SQLite file is protected by filesystem permissions only. A hosted deployment needs disk encryption and Key Vault.
- **Transport security.** Local development runs over HTTP. Any deployment must terminate TLS.
- **Dependency scanning and SBOM.** Planned with the CI pipeline extension.
- **Multi-tenant isolation.** Single-user local design; tenancy is a phase-4 concern.

## Known limitations

- The seeded development key (`amer-dev-admin-key`) exists for first-run convenience. Change `AMER_DEMO_ADMIN_KEY` before running anywhere shared.
- The rate limiter is in-process; it resets on restart and does not coordinate across workers.
- Uploaded files are held in memory during extraction, capped at 12 MB.
- Documents are stored as extracted text, not original binaries; re-upload is required to recover a file.

## Reporting

This is a personal engineering project. If you find a problem, open an issue or email [amerkarimahmed114@gmail.com](mailto:amerkarimahmed114@gmail.com).
