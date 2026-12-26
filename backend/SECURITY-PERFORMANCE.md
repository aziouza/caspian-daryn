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
