# Caspian Daryn — self-hosted certificate service (development)

Independent FastAPI + PostgreSQL service. SQLite is available for **local synthetic tests only**. The existing GitHub Pages portal remains separate; its current verification page is intentionally disabled. The server provides its own /admin/ and /verify/ pages. The current prototype does not use Supabase.

## Local development (no VPS)
From repository root:
```sh
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-test.txt
cd backend
python -m app.manage test-admin --role admin
uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```
Open http://localhost:8000/admin/. Use invented names and events only. Set APP_ORIGIN=http://127.0.0.1:8000 if opening that precise origin instead. No preconfigured accounts or passwords. The test database is in the ignored private-data directory.

```sh
python -m unittest discover -s tests -v
```
A disposable PostgreSQL instance can be tested by setting TEST_DATABASE_URL to a *fresh empty test database*. The suite refuses a database containing staff records. CI creates a disposable PostgreSQL service.

## Features and access model
- Admin and operator accounts provisioned from private terminal; scrypt passwords, opaque hashed server-side tokens, short-lived cookies, CSRF and origin checks.
- Both roles can issue, list, import and download documents; only administrators revoke and read audit history.
- Public lookup is exact UUID only, with rate limits and no public search. Recipient names are masked by default; full disclosure requires a specific per-record choice and institutional authorization. Revocation returns status only.
- XLSX/CSV import is atomic, up to 500 rows / 5 MB. Header: number,recipient,kind,issuer,purpose,achievement,issued_on,disclose_name. Required: recipient,kind,issuer,purpose,issued_on. ISO date; kind diploma/certificate; no formulas. Leading-zero numbers must be text in Excel.
- QR PNG and vector PDF generated locally with IBM Plex fonts, without Pillow or ReportLab. Unsupported glyphs or overlong text fail closed. QR uses the final origin plus /verify/#code=UUID. This basic PDF layout is not an approved institutional template.
- No public staff APIs without authentication; no default password; no real records or secrets in GitHub.

## Before production deployment

See [PRODUCTION-RUNBOOK.md](PRODUCTION-RUNBOOK.md) for staged release, restricted reverse proxy, backup and independent acceptance steps.
1. Obtain institution approval and a Kazakhstan-located VPS and backup storage; confirm data processing and disclosure rules. Do not transfer live student records to GitHub Actions.
2. Review role permissions, retention and deletion procedures, verify mandatory TOTP MFA enrollment and recovery with the institution, external monitoring and password reset/revocation procedures. Review dependency versions and run independent security/penetration tests. This is a development baseline, not security certification.
3. Copy .env.example to .env; generate two different strong URL-safe DB passwords (owner and restricted application role) and set APP_ORIGIN to the **actual** staff/verification HTTPS origin. Never publish .env. Production refuses SQLite, non-HTTPS origin, and missing MFA encryption key. Generate the MFA Fernet key as indicated in .env.example and keep an encrypted copy separately; losing it requires staff MFA re-enrollment. Avoid changing the origin after printing QR codes.
4. From backend/: docker compose up -d --build; docker compose run --rm migrate python -m app.manage <username> --role admin. PostgreSQL is inaccessible directly from the internet; app binds host loopback. Staff account creation in production asks for a private authenticator seed and confirmation code. The migration service uses the schema owner and applies versioned grants before API startup. The API receives only the restricted app login, cannot create schema objects or modify staff accounts, and refuses to boot with broader credentials. Rehearse upgrades on a restored disposable copy of an existing volume and back up before upgrading.
5. Configure a trusted HTTPS reverse proxy on the VPS for the real origin, proxy to 127.0.0.1:8000, limit request bodies (6 MB), apply request throttling at the proxy and restrict admin routes as appropriate. Use trusted proxy header configuration to distinguish IPs; without it global rate limiting may apply to all clients. Enforce TLS and disable request body logging.
6. Configure encrypted backups in Kazakhstan and test restores; no real data until these and security acceptance are complete. Use versioned migrations before modifying a live schema. Rotate credentials and test role isolation.
7. Connect the public portal to the final verification URL only after live end-to-end verification. Do not publish backend/ to GitHub Pages. The existing Pages allowlist remains unchanged.

## MFA and account recovery
- Production requires time-based one-time passwords with 6 digits and 30-second periods (RFC 6238); the last accepted time step is recorded atomically to prevent reuse. Seeds are encrypted using the separate Fernet key. TOTP is not phishing-resistant; consider SSO/passkeys before institutional production.
- In a private terminal, create staff with `docker compose run --rm migrate python -m app.manage USER --role admin`. Manually add the seed shown once to the authenticator app, confirm the code and wait for the next code before signing in. Do not screenshot, record, share or log the enrollment terminal.
- For identity-verified recovery, `docker compose run --rm migrate python -m app.manage USER --reset-mfa` replaces the seed and revokes existing sessions. `--disable` disables a staff account and revokes sessions. Only trusted VPS administrators may run these commands. Document approval and recovery operations in the institution's audit process.
- In local mode the key is optional to support synthetic tests. If configured, newly created staff must enroll. Existing local staff without MFA must not be reused for production.

## Encrypted backups and restore drill
Provision a dedicated GPG encryption key off the VPS; retain its private key and the MFA encryption key securely and separately from the VPS, with institutional recovery controls. Import only the approved public key onto the backup host. Verify its full 40-character fingerprint out of band. The backup command streams a PostgreSQL custom archive into GPG without a plaintext dump file; session and transient rate-limit data are intentionally omitted. Keep the output directory outside the repository with owner-only mode 700.

From backend/, with a trusted host administrator:
```sh
export BACKUP_DIR=/var/lib/caspian-backups
export BACKUP_RECIPIENT=APPROVED_40_HEX_FINGERPRINT
bash ops/backup.sh
```
The systemd service and timer in ops/ are templates, not installed services. After verifying deployment directory, service identity, GPG public-key home and environment, install and enable them on the approved VPS. Monitor every run, copy encrypted backups to approved separate Kazakhstan storage, and implement institutional retention. Never upload real backups to GitHub or CI. No automatic pruning is enabled.

Restore rehearsal: on a separate isolated, empty database instance, decrypt using the approved private key and feed the archive into `pg_restore --exit-on-error`; ensure intended ownership and access grants are restored, verify counts, certificate lookups, revocations and MFA configuration, and never restore into the live database without an approved disaster-recovery procedure. After an actual restore, revoke sessions and review MFA seed/step state and credential changes since the backup. The CI script uses exclusively synthetic rows and a temporary GPG key, and restores to a separate disposable database; never run it against production. A daily backup template is not a substitute for monitoring and offsite restore drills.

## Pre-production security and performance regression
See SECURITY-PERFORMANCE.md for scope, measured local load results and outstanding risks. CI runs security regression tests on SQLite and fresh PostgreSQL, local HTTP load on both databases, Chromium, Docker backup/restore, and a separate pip-audit dependency check. A failing or unavailable dependency audit is not a security pass.
- Request bodies are capped before JSON/multipart parsing (16 KiB JSON, 5 MiB plus 64 KiB multipart overhead). XLSX archives are limited to 200 members and 30 MiB expanded, XML DTDs are rejected, and imports are scoped to 500 data rows / 8 columns. Formatted sheets expanding beyond these dimensions must be cleaned first. Production dependencies include defusedxml.
- Login limits count both source IP and normalized account across IPs (fixed 15-minute window; may temporarily block legitimate users, so document an institutional recovery process). Keep proxy IP configuration and request/connection limits in the production acceptance checklist.
- Staff list returns only the four columns used by the panel; the UI uses bounded pages with stable ordering, including when many records share the same creation time. Staff can search certificate number or recipient and filter active/revoked documents. Search uses authenticated, CSRF-protected POST JSON (no names in URL), literal parameterized LIKE filters, max 160 characters, max 100 rows per page, and a per-actor rate limit. Unicode case matching depends on database collation; exact Kazakh text works in local SQLite. The original public-site logo is reused in the staff and verification headers.
- Run the bounded, loopback-only load smoke test with `python -m tests.load_flow` from backend/. For PostgreSQL set LOAD_DATABASE_URL only to a fresh disposable database. No production load testing is authorized by this script.
