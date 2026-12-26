# Caspian Daryn — staged release and operational acceptance

Status: a technical preparation package, not a deployed production service or an independent certification. No live database, domain, VPS, backup key or credentials are provisioned by this repository.

## 1. Institutional prerequisites (release blockers)
- Name the service owner and security/data-protection contact. Approve student-data fields, verification disclosures, retention, deletion, staff role policy, and incident response.
- Select an approved Kazakhstan-hosted VPS and separate approved backup storage. Obtain owner-authorized administrative access through a secure channel, never in Git or a public conversation.
- Choose the permanent HTTPS verification origin and control DNS. Printed QR codes use that origin permanently; do not generate production diplomas before it is verified.
- Approve the actual diploma layout, font coverage and number scheme; review long names and missing-glyph behavior before any official issuance. PDF layout is the existing prototype, not an approved official design.

## 2. Staging on the approved VPS
- Obtain a supported Linux image from the approved provider, install security updates, configure key-based SSH and operator access, restrict inbound firewall ports, and preserve a recovery method. Use a separately approved infrastructure owner.
- Install the supported container runtime, Compose, GPG and HTTPS reverse proxy from approved distribution sources. Review image versions/digests and runtime dependencies. Clone the accepted backend commit privately and use a dedicated deployment directory. Never expose PostgreSQL or publish backend source via Pages.
- Copy the env example locally and fill distinct strong owner/runtime credentials, final APP_ORIGIN and MFA encryption key. Keep owner-only configuration, use secret management for production, and escrow the MFA key separately. Do not paste secrets into source, issues or logs.
- Start the disposable/staging stack first with only synthetic records. Verify the database grants, service health, staff MFA and recovery, masked public QR lookup, revoke, import, search, QR PNG and PDF.
- Review ops/nginx-caspian.conf.example as an illustrative **uninstalled** template. Use an approved TLS certificate and actual domain, allowlisted staff VPN/identity gateway, trusted proxy headers and forwarding IPs; run nginx -t on the chosen host before reload. The backend port stays loopback and DB stays private. Verify public /verify/ and /api/verify, while staff paths are externally denied. Test on a phone and check TLS, HSTS, routing, no default vhost leak, rate limits, logging and error handling.
- Never assign broad forwarded-header trusts. Confirm the app sees a correct source address through the specific trusted proxy configuration; otherwise per-IP rate limits may affect all clients. Retest connection/request limits on staging.

## 3. Backup and restore
- Institution generates and safeguards the private encryption key off-server; import only its verified public key on the approved VPS. Use a restricted keyring and private backup directory outside the repository, separate from the DB volume.
- Fill ops/backup.env.example securely on the approved host; check the service identity, permissions, GPG keyring, deployment path and successful manual encrypted write. Review ops/caspian-backup.service and .timer, install only on the approved host, and enable the daily timer after the first successful drill.
- Schedule copying only encrypted backups to approved independent storage and alerts on missed/failed runs. Test failure handling and restoration from that second location. Choose and document approved retention, RPO/RTO and key recovery. Do not automate destructive pruning without explicit retention approval.
- Restore into a separate isolated database, apply migrations/grants, compare sample checks and verify revoked/valid lookups, session omission, recovery of MFA material and operator privileges. Never restore directly into the live database.

## 4. Independent security acceptance
Provide the accepted commit, architecture, dependency audit, synthetic CI evidence, reproducible load tests, and staging URL to a qualified independent assessor under an agreed written scope. Require evidence and remediation retest for:
- Network/TLS, proxy trust, exposure of services and staff route restrictions.
- Auth, password/MFA and recovery, session fixation/revocation, rate limits, CSRF, access by role and audit integrity.
- Public verification privacy, authorization of downloads, caching, security headers, data leakage and record lifecycle.
- Input/upload bounds, database grants and injection regression; PDF/QR generation, document text constraints, concurrent downloads, abuse controls and dependency/container scanning.
- Backup encryption, key custody, off-host restore, notification and recovery objectives.
- Load, failover and resource limits on the actual staging VPS using synthetic data only.

This project team's review and automated tests are not independent penetration testing. Keep the production gate closed until significant findings are remediated, the assessor and institution approve, and credentials/server/domain are confirmed.

## 5. Go-live and rollback
After institutional approval, deploy the signed-off commit, activate monitoring and backup schedule, rehearse rollback, then import approved records over a private workflow. Connect the public GitHub portal verification link to the permanent origin only after the real service is accepted. Keep the old public portal working and disable the official verification link/imports if any acceptance check fails; do not publish real records or backup keys to GitHub. 
