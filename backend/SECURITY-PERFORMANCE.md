# Security and performance pre-production review — 2026-12-21

Scope: development branch, synthetic data only; no public site scans, no paid VPS, no independent external penetration test. Review applies to the tested code and explicitly does not certify institutional or legal compliance.

## Findings and changes
| Finding | Change and verification |
|---|---|
| POST bodies could be parsed before file size validation | ASGI body gate rejects oversized declared or actually streamed bodies; checks cover JSON, chunked body and multipart. Proxy limits are still needed. |
| Login counter combined username with IP | Account scope is now global alongside IP scope; regression uses nine synthetic source IPs and expects ninth request rejected with Retry-After. Fixed windows and intentional temporary lockout risk remain. |
| Non-ASCII CSRF token could raise an exception | Byte comparison rejects malformed token with 403; regression added. |
| XLSX XML, archive, blank rows and dimensions | Bound archive expansion and members, reject DTDs and macros, cap total rows/columns, explicitly include defusedxml in requirements; adversarial fixtures verify rejection and no partial writes. |
| CPU and DB work inside async upload handler | Run sync endpoint on worker thread; close workbook. |
| Staff listing returned fields not needed by UI | Restrict projection to code, number, recipient, revoked. Regression asserts exact field set. |

Existing regression checks include unauthorized access, admin/operator permissions, same-origin/CSRF, session invalidation, duplicate numbers, MFA and OTP replay, masked public names, document revoke, QR/PDF and CSV/XLSX import.

## Measured local load (SQLite)
Actual HTTP traffic on loopback, one Uvicorn process, 500 synthetic certificate records. One run before the reduced staff-list projection and one after. Values are observations, not a guarantee; CPU/host conditions vary. PostgreSQL load is run separately by CI on a fresh disposable database.

| Scenario | Requests | Concurrent clients | p95 before (ms) | p95 after (ms) | After req/s | Outcome |
|---|---:|---:|---:|---:|---:|---|
| Authenticated list, 200 rows | 200 | 20 | 1140.26 | 718.18 | 40.88 | 200 successful |
| Public verification | 50 | 10 | 80.29 | 96.45 | 150.00 | 50 successful |
| Simultaneous same-number creation | 10 | 10 | 93.32 | 107.04 | 88.30 | exactly 1 created, 9 conflicts |

Public verification requests intentionally stay below the per-source limit. No stress, soak or distributed DDoS test was attempted. This is not a measurement of a real VPS, TLS proxy, or production latency. All 6 local test groups passed; local dependency installer was unavailable, so dependency audit and defusedxml installation are delegated to CI.

## Release blockers
- Independent specialist review and institutional security/data approval.
- Resolve any dependency scan findings; review images and pin transitive dependencies/immutable image digests for deployment.
- TLS, trusted proxy settings, rate and connection controls, firewall, monitoring/alerts, separate encrypted backup location, restore drill and key recovery policy.
- Load test the chosen VPS with synthetic data; set and validate institution-specific SLOs. Do not send stress traffic to the live public portal.
- Broader document navigation/pagination, role policy, password recovery and phishing-resistant authentication review.
- No actual student data before these acceptance checks and approved disclosure/retention policy.

References: OWASP Authentication and File Upload Cheat Sheets; openpyxl security documentation; PyPA pip-audit.

## 2026-12-26: staff search and identity consistency
- New authenticated POST search uses the existing bounded stable cursor order with number/name and status filters. Terms are not placed in URLs, wildcards are escaped, SQL parameters are bound, returned columns remain restricted, and requests are rate-limited to 60/minute per actor. Substring search may scan rows at scale: test the approved PostgreSQL host with synthetic data before production; do not claim a latency improvement.
- Reused the original Caspian Daryn logo from the portal (including the Docker build); tested mobile QR verification and staff workflow.
- Local SQLite: 8 test groups passed, including unauthorized/CSRF rejection, literal wildcard, malformed cursor, filter, bounded pagination, and search injection-string regression. Real mobile Chromium passed issue, search and reset, QR PNG, PDF, verification, revocation and logout. PostgreSQL/Compose CI and dependency audit are still required.
- PyPI index still reported Pillow 13.0.0 as the latest stable package on this date. Existing production dependency gate remains enforced; do not publish the service.

## 2026-12-26: full local database and load regression
- Public Portal quality gate reported success (PR #8).
- SQLite and fresh local PostgreSQL 18.1 (UTF-8): 8 integration test groups each passed. An initial SQL_ASCII fixture failed login; production now refuses non-UTF-8 databases. Existing Compose uses PostgreSQL 16, so its separate CI remains necessary.
- Runtime startup validates the full table grant contract, disallows elevated roles, role membership and database CREATE, and requires exact schema version. Synthetic PostgreSQL checks rejected additional staff INSERT, audit UPDATE, certificate DELETE/TRUNCATE, missing certificate SELECT, and the owner login.
- Added an index for status + stable certificate pagination. Extended bounded load test to cover authenticated search and verify its projected fields.
- Both databases processed 300 loopback HTTP requests against 500 synthetic records: 200 list, 40 search, 50 verify, and 10 duplicate issue attempts (1 success, 9 conflicts). Final observed p95 (ms), not a production SLO: SQLite list 745.10, search 140.30, verify 103.03, duplicate 97.50; PostgreSQL list 607.65, search 216.82, verify 177.98, duplicate 155.88. Browser workflow passed at 390px.
- Runtime dependency audit with pip-audit 2.10.1 resolved 25 dependencies and reported one vulnerability in Pillow 13.0.0 (CVE-2026-137940, no fix version provided by this scanner). No exemption, no deployment.
- CI now runs for staff branches and readiness PRs. Docker Compose + encrypted pg_dump/restore remain CI-only in this workspace (no Docker or pg_dump binaries). No production or real data.

## 2026-12-26 dependency removal and follow-up review
- Removed Pillow and ReportLab from runtime (no patched stable Pillow was confirmed in the registry). QR generated with Segno; PDF generated as vector using pypdf and trusted bundled IBM Plex TTF via FontTools. No image decoder in the issuance path; PDF glyphs are encoded as CIDs, not interpolated as PDF commands. Unsupported glyphs and unfit content fail closed. Test-only independent decoders validate generated PNG and rendered PDF, and extraction checks Kazakh Cyrillic. No new source or package bypass.
- Strict pip-audit against pinned runtime requirements returned no known vulnerabilities; do not interpret as proof of security or drop the gate. New tests require a clean environment with neither PIL nor ReportLab installed.
- Internal review checked access controls, MFA, cookies, CSRF, public masks, database privilege contract, import limits and backup isolation. Added per-actor download throttles (QR 60/min, PDF 30/min); test verifies the HTTP 429 path. Thresholds are initial policy choices, to be reviewed on approved staging.
- Clean environment: 11 test groups each SQLite and fresh UTF-8 PostgreSQL. PostgreSQL 500 synthetic records/300 requests: 200 list, 40 search, 50 verify, 10 duplicate issues (one success, nine conflicts). No production latency guarantee. Container/backup and final browser regression run again in CI.
- Separate Nginx, backup environment templates and staged operational runbook provide an uninstalled, fail-closed starting point. nginx is not available here for syntax/runtime testing; validate on approved staging. No independent auditor or production VPS access has been supplied. No real records, keys or backups uploaded.
