#!/usr/bin/env bash
# Katya (OpenClaw) için Baby Buddy hızlı kayıt kurulumu. Tekrar çalıştırmak güvenlidir.
#   - `bb` komutunu kurar (/usr/local/bin/bb)
#   - Baby Buddy API anahtarını oluşturur ve /opt/babybuddy/.bb_token dosyasına yazar
#   - OpenClaw'a "babybuddy" skill'ini ekler
# Kullanım: sudo bash katya.sh [openclaw_kullanicisi]
set -euo pipefail

APP_DIR=/opt/babybuddy
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOKEN_FILE="$APP_DIR/.bb_token"
[ "$(id -u)" -eq 0 ] || { echo "Lütfen sudo ile çalıştırın: sudo bash katya.sh"; exit 1; }

echo "==> 1/4 OpenClaw kullanıcısı bulunuyor"
OC_USER="${1:-}"
if [ -z "$OC_USER" ]; then
  for h in /home/* /root; do
    if [ -d "$h/.openclaw" ]; then OC_USER="$(stat -c %U "$h/.openclaw")"; break; fi
  done
fi
if [ -z "$OC_USER" ]; then
  OC_USER="${SUDO_USER:-ubuntu}"
  echo "    ~/.openclaw bulunamadı, $OC_USER kullanılacak (gerekirse: sudo bash katya.sh <kullanici>)"
fi
OC_HOME="$(getent passwd "$OC_USER" | cut -d: -f6)"
echo "    OpenClaw kullanıcısı: $OC_USER ($OC_HOME)"

echo "==> 2/4 bb komutu kuruluyor"
install -m 755 "$SRC_DIR/tools/bb.py" "$APP_DIR/bb.py"
ln -sf "$APP_DIR/bb.py" /usr/local/bin/bb

echo "==> 3/4 API anahtarı"
if [ -s "$TOKEN_FILE" ]; then
  echo "    Var olan anahtar kullanılıyor ($TOKEN_FILE)"
else
  # İlk aktif yönetici kullanıcının anahtarı (yoksa oluşturulur). BB_USER ile başka kullanıcı seçilebilir.
  KEY=$(docker exec -e BB_USER="${BB_USER:-}" babybuddy sh -c '
    cd /app/www/public
    PY=/lsiopy/bin/python3; [ -x "$PY" ] || PY=python3
    DJANGO_SETTINGS_MODULE=babybuddy.settings.base SECRET_KEY="$(cat /config/.secretkey)" \
    "$PY" manage.py shell -c "
import os
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
U = get_user_model()
name = os.environ.get(\"BB_USER\")
u = U.objects.get(username=name) if name else U.objects.filter(is_superuser=True, is_active=True).order_by(\"id\").first()
print(\"BBTOKEN=\" + Token.objects.get_or_create(user=u)[0].key + \" BBUSER=\" + u.username)
"' 2>/dev/null | grep -o 'BBTOKEN=[^ ]* BBUSER=.*' || true)
  if [ -z "$KEY" ]; then
    echo "UYARI: Anahtar otomatik alınamadı. Baby Buddy'de sağ üst menü > Ayarlar'daki API anahtarını"
    echo "       şu dosyaya tek satır olarak yaz: $TOKEN_FILE  (sonra bu scripti tekrar çalıştır)"
    exit 1
  fi
  umask 077
  printf '%s\n' "$(echo "$KEY" | sed 's/^BBTOKEN=\([^ ]*\).*/\1/')" > "$TOKEN_FILE"
  echo "    Anahtar oluşturuldu (kullanıcı: ${KEY##*BBUSER=})"
fi
chown "$OC_USER": "$TOKEN_FILE"
chmod 600 "$TOKEN_FILE"

echo "==> 4/4 OpenClaw skill'i ekleniyor"
SKILL_DIR="$OC_HOME/.openclaw/workspace/skills/babybuddy"
install -d -o "$OC_USER" -g "$(id -gn "$OC_USER")" "$SKILL_DIR"
install -m 644 -o "$OC_USER" -g "$(id -gn "$OC_USER")" "$SRC_DIR/katya/SKILL.md" "$SKILL_DIR/SKILL.md"

echo
if out=$(sudo -u "$OC_USER" -H /usr/local/bin/bb son 2>&1); then
  echo "$out"
  echo
  echo "TAMAM: Katya'ya Telegram'dan 'sol göğüs 15 dk emzirdi' gibi yazabilirsin."
  echo "Katya yeni skill'i görmezse Telegram'da /new yaz ya da: openclaw gateway restart"
else
  echo "UYARI: Deneme başarısız:"
  echo "$out"
  exit 1
fi
