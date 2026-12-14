#!/usr/bin/env bash
# Baby Buddy yedeği: veritabanının tutarlı kopyası + config klasörü. Son 14 yedek tutulur.
set -euo pipefail
APP_DIR=/opt/babybuddy
DEST="$APP_DIR/backups"
KEEP=14
STAMP=$(date +%Y%m%d-%H%M)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$DEST" "$TMP/db"
# SQLite veritabanını çalışırken güvenli şekilde kopyala
find "$APP_DIR/config" -name '*.sqlite3' -print0 | while IFS= read -r -d '' db; do
  rel="${db#$APP_DIR/config/}"
  mkdir -p "$TMP/db/$(dirname "$rel")"
  python3 -c 'import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()' "$db" "$TMP/db/$rel"
done
tar -czf "$DEST/babybuddy-$STAMP.tgz" \
  --exclude='config/*.sqlite3*' \
  -C "$APP_DIR" config -C "$TMP" db
chmod 600 "$DEST/babybuddy-$STAMP.tgz"
ls -1t "$DEST"/babybuddy-*.tgz | tail -n +$((KEEP+1)) | xargs -r rm -f
echo "$(date '+%F %T') yedek alındı: babybuddy-$STAMP.tgz"
