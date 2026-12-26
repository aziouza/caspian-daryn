# Caspian Daryn certificate service: release checklist

The public education portal and the certificate service are separate. Keep the public portal up and the official verification link disabled until the certificate service is accepted. Passing synthetic CI is not production approval.

## Before selecting a server
- Institution names the service owner, approves staff roles, retention and what a public verification link may disclose, and confirms the approved Kazakhstan hosting and backup locations.
- Decide the permanent HTTPS verification origin before printing official QR codes. Confirm access to domain/DNS, an infrastructure owner, an independent assessor and recovery contacts.
- Approve the official diploma/PDF layouts and the intended certificate number format. Review language, accessibility and disclosure on a phone using synthetic records.

## Before any official record or QR
- Keep secrets outside Git; generate distinct database owner/runtime credentials and an MFA encryption key. Store recovery material separately under approved access controls.
- Install the HTTPS reverse proxy using the final domain, firewall the database and internal service, and restrict staff routes to the agreed staff network or identity layer. Verify anonymous access is limited to the intentional public verification and health surface.
- Rehearse a restore to an isolated empty database, apply migrations as the owner and verify the application's restricted login, checksums, sample lookups and revocations. Confirm scheduled encrypted backups are copied off-server and alert on failure.
- Test staff enrollment, operator/admin role separation, MFA recovery, password/session revocation, mobile QR/PDF, import rejection and audit history with sample records. Confirm exact allowed public fields. Have an independent reviewer sign off and check agreed response times on the staging host.
- Set a rollback decision point: if a check fails, keep real imports disabled and leave the public portal unchanged. Rehearse recovery of the previous stable service without exposing data.

Record the date, verifier, evidence and sign-off for every check. Institution approval, paid hosting, final-domain connection and importing actual student records are separate actions.

## Current dependency gate
Keep the dependency audit enforced. On 2026-12-22 the scanner flagged the pinned Pillow version. The [maintainer advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) lists 13.1.0 as patched; a stable package newer than the currently listed 13.0.0 was not confirmed in the package registry. Do not waive the audit. Once an official patched package is available, pin it and rerun image/PDF and dependency checks before acceptance.

## 2026-12-26 local follow-up
SQLite and UTF-8 PostgreSQL synthetic integration, bounded HTTP load, runtime privilege drift and mobile browser smoke tests passed. Keep the separate Docker Compose/backup CI gate and independent review. The latest strict dependency scan still reported one Pillow CVE (CVE-2026-137940) in 13.0.0 and no fix version in the scan result. The production gate remains blocked; do not waive it. Ensure UTF-8 database encoding and rerun migrations/restore tests before any institutional use.

## 2026-12-26 Pillow-free document pipeline
The stable registry still offered Pillow 13.0.0, so the vulnerable package **and its ReportLab dependency** were removed from runtime rather than bypassing the audit. Segno produces local QR PNG; pypdf and FontTools produce a vector PDF with embedded trusted IBM Plex fonts and encoded Unicode text. No uploaded images are parsed. Unknown glyphs or text exceeding the prototype layout fail with HTTP 422; institutional layout approval remains mandatory.
A strict runtime dependency scan reported no known vulnerabilities after replacement. Actual QR PNG and rendered PDF decoded the identical verification URL using an independent decoder. SQLite and PostgreSQL clean-environment integration tests passed. This is not a guarantee of zero vulnerability; maintain audits and independent review. See PRODUCTION-RUNBOOK.md for staging and acceptance. No external server or live records have been provisioned.
