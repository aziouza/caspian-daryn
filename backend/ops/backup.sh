#!/usr/bin/env bash
# Only ciphertext is written to disk. Run from a trusted host with Docker access.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
: "${BACKUP_DIR:?Set absolute private backup directory outside repository}"
: "${BACKUP_RECIPIENT:?Set approved GPG public encryption key fingerprint}"
[[ "$BACKUP_DIR" = /* && "$BACKUP_RECIPIENT" =~ ^[[:xdigit:]]{40}$ ]] || exit 2
mkdir -p -m 700 "$BACKUP_DIR"
dir="$(realpath "$BACKUP_DIR")"
repo="$(realpath ..)"
[[ "$dir" != "$repo" && "$dir" != "$repo/"* ]] || { echo "Backups must be outside repository" >&2; exit 2; }
[[ "$(stat -c %a "$dir")" == 700 && -O "$dir" ]] || { echo "Backup directory must be owned by caller and mode 700" >&2; exit 2; }
tmp="$(mktemp "$dir/.caspian-encrypted.XXXXXXXX")"
trap 'rm -f -- "$tmp"' EXIT
docker compose exec -T db pg_dump -U caspian_owner -d caspian -Fc \
  --exclude-table-data=public.sessions --exclude-table-data=public.rate_limits \
  | gpg --batch --yes --trust-model always --recipient "$BACKUP_RECIPIENT" --encrypt --output "$tmp"
test -s "$tmp"
dest="$dir/caspian-$(date -u +%Y%m%dT%H%M%SZ)-$(basename "$tmp" | cut -d. -f3).dump.gpg"
mv -T --no-clobber "$tmp" "$dest"
test ! -e "$tmp"
printf '%s\n' "$dest"
