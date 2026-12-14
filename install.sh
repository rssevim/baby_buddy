#!/usr/bin/env bash
# Baby Buddy kurulum/güncelleme scripti. Tekrar tekrar çalıştırmak güvenlidir.
# Kullanım: sudo bash install.sh
set -euo pipefail

APP_DIR=/opt/babybuddy
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_USER="${SUDO_USER:-ubuntu}"

[ "$(id -u)" -eq 0 ] || { echo "Lütfen sudo ile çalıştırın: sudo bash install.sh"; exit 1; }

echo "==> 1/5 Docker kontrol ediliyor"
if ! command -v docker >/dev/null 2>&1; then
  apt-get update -qq
  apt-get install -y -qq docker.io docker-compose-v2
  systemctl enable --now docker
fi
docker compose version >/dev/null 2>&1 || apt-get install -y -qq docker-compose-v2

echo "==> 2/5 Dosyalar $APP_DIR klasörüne kopyalanıyor"
mkdir -p "$APP_DIR/config" "$APP_DIR/backups"
install -m 644 "$SRC_DIR/docker-compose.yml" "$APP_DIR/docker-compose.yml"
install -m 755 "$SRC_DIR/backup.sh" "$APP_DIR/backup.sh"
if [ ! -f "$APP_DIR/.env" ]; then
  cat > "$APP_DIR/.env" <<ENV
PUID=$(id -u "$RUN_USER")
PGID=$(id -g "$RUN_USER")
BB_PORT=8000
# Telefondan erişim adresi eklenince buraya virgülle (boşluksuz) eklenir:
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
ENV
fi
chown -R "$(id -u "$RUN_USER"):$(id -g "$RUN_USER")" "$APP_DIR/config"

echo "==> 3/5 Baby Buddy başlatılıyor (ilk seferde imaj indirmesi birkaç dakika sürebilir)"
cd "$APP_DIR"
docker compose pull -q
docker compose up -d

echo "==> 4/5 Açılması bekleniyor"
ok=0
for i in $(seq 1 60); do
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$(grep -E '^BB_PORT=' .env | cut -d= -f2)/login/" || true)
  if [ "$code" = "200" ]; then ok=1; break; fi
  sleep 5
done

echo "==> 5/5 Günlük yedek (03:30) ayarlanıyor"
cat > /etc/cron.d/babybuddy-backup <<CRON
# Baby Buddy günlük yedek
30 3 * * * root $APP_DIR/backup.sh >> $APP_DIR/backups/backup.log 2>&1
CRON
chmod 644 /etc/cron.d/babybuddy-backup

echo
if [ "$ok" = 1 ]; then
  echo "TAMAM: Baby Buddy çalışıyor -> http://127.0.0.1:8000 (sadece sunucunun içinden)"
  echo "İlk giriş: admin / admin  -> hemen şifreyi değiştirin."
  echo "Türkçe için: sağ üst menü > Ayarlar (Settings) > Dil: Türkçe"
else
  echo "UYARI: Baby Buddy 5 dakikada açılmadı. Son loglar:"
  docker compose logs --tail 40
  exit 1
fi
