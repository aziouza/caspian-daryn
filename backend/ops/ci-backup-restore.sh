#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"
chmod 700 "$tmp"
trap 'rm -rf -- "$tmp"' EXIT
export GNUPGHOME="$tmp/gpg"
mkdir -m 700 "$GNUPGHOME"
export BACKUP_DIR="$tmp/backup"
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Synthetic Backup <ci@example.invalid>' rsa2048 encr 1d
export BACKUP_RECIPIENT="$(gpg --batch --with-colons --list-keys | awk -F: '$1=="fpr"{print $10;exit}')"
# Seed a known synthetic row; never run this CI script against production.
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U caspian_owner -d caspian <<'SQL'
INSERT INTO staff(id,username,password_hash,role) VALUES ('ci-backup-staff','ci-backup-user','synthetic-not-login-capable','operator');
INSERT INTO certificates(code,number,recipient,kind,issuer,purpose,achievement,issued_on,created_by,created_at)
VALUES ('ci-backup-code','CI-BACKUP-1','Synthetic Person','certificate','CI','CI','','2026-12-21','ci-backup-staff',1);
INSERT INTO sessions VALUES ('ci-backup-token','ci-backup-staff','ci-backup-csrf',9999999999);
SQL
archive="$(bash ops/backup.sh)"
test -s "$archive"
docker compose exec -T db createdb -U caspian_owner ci_restore
gpg --batch --decrypt "$archive" | docker compose exec -T db pg_restore -U caspian_owner --exit-on-error --no-owner --no-privileges -d ci_restore
test "$(docker compose exec -T db psql -U caspian_owner -d ci_restore -Atc "SELECT recipient FROM certificates WHERE number='CI-BACKUP-1'")" = 'Synthetic Person'
test "$(docker compose exec -T db psql -U caspian_owner -d ci_restore -Atc 'SELECT count(*) FROM sessions')" = '0'
echo 'PASS: encrypted backup, successful restore into separate database, no restored sessions'
