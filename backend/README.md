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
- QR PNG and PDF generated locally with IBM Plex fonts. QR uses the final origin plus /verify/#code=UUID. This basic PDF layout is not an approved institutional template.
- No public staff APIs without authentication; no default password; no real records or secrets in GitHub.

## Before production deployment
1. Obtain institution approval and a Kazakhstan-located VPS and backup storage; confirm data processing and disclosure rules. Do not transfer live student records to GitHub Actions.
2. Review role permissions, retention and deletion procedures, implement MFA/SSO for staff, external monitoring and password reset/revocation procedures. Review dependency versions and run independent security/penetration tests. This is a development baseline, not security certification.
3. Copy .env.example to .env; generate two different strong URL-safe DB passwords (owner and restricted application role) and set APP_ORIGIN to the **actual** staff/verification HTTPS origin. Never publish .env. Production refuses SQLite and non-HTTPS origin. Avoid changing the origin after printing QR codes.
4. From backend/: docker compose up -d --build; docker compose exec api python -m app.manage <username> --role admin. PostgreSQL is inaccessible directly from the internet; app binds host loopback. The database initializes a non-superuser app role; use a fresh volume or provision the role manually if migrating an old volume. The app has table-creation rights for the MVP; separate migration and runtime roles before production.
5. Configure a trusted HTTPS reverse proxy on the VPS for the real origin, proxy to 127.0.0.1:8000, limit request bodies (6 MB), apply request throttling at the proxy and restrict admin routes as appropriate. Use trusted proxy header configuration to distinguish IPs; without it global rate limiting may apply to all clients. Enforce TLS and disable request body logging.
6. Configure encrypted backups in Kazakhstan and test restores; no real data until these and security acceptance are complete. Use versioned migrations before modifying a live schema. Rotate credentials and test role isolation.
7. Connect the public portal to the final verification URL only after live end-to-end verification. Do not publish backend/ to GitHub Pages. The existing Pages allowlist remains unchanged.
