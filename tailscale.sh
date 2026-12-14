#!/usr/bin/env bash
# Baby Buddy'yi Tailscale ağına açar (port açmadan, HTTPS ile).
# Adres: https://<sunucu-adı>.<tailnet>.ts.net  (sadece Tailscale'e bağlı cihazlar görür)
# Kullanım: sudo bash tailscale.sh   (install.sh'den sonra)
set -euo pipefail
APP_DIR=/opt/babybuddy
[ "$(id -u)" -eq 0 ] || { echo "Lütfen sudo ile çalıştırın."; exit 1; }
PORT=$(grep -E '^BB_PORT=' "$APP_DIR/.env" | cut -d= -f2)

echo "==> 1/4 Tailscale kontrol ediliyor"
if ! command -v tailscale >/dev/null 2>&1; then
  curl -fsSL https://tailscale.com/install.sh | sh
fi
systemctl enable --now tailscaled

echo "==> 2/4 Tailscale hesabına bağlanılıyor"
if ! tailscale status >/dev/null 2>&1; then
  echo ">>> Aşağıda çıkan https://login.tailscale.com/... linkini telefonda aç ve"
  echo ">>> Home Assistant'ta kullandığın Tailscale hesabıyla onayla. Script onayı bekler."
  tailscale up --hostname=arm
fi

echo "==> 3/4 Baby Buddy Tailscale'de HTTPS ile yayınlanıyor"
echo ">>> Eğer bir link çıkıp HTTPS'i açmanı isterse linki aç, 'Enable' de; script devam eder."
tailscale serve --bg --https=443 "http://127.0.0.1:$PORT"

echo "==> 4/4 Adres Baby Buddy ayarına ekleniyor"
NAME=$(tailscale status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))')
URL="https://$NAME"
if ! grep -q "$URL" "$APP_DIR/.env"; then
  sed -i "s#^CSRF_TRUSTED_ORIGINS=.*#&,$URL#" "$APP_DIR/.env"
  (cd "$APP_DIR" && docker compose up -d)
fi

echo
echo "TAMAM: Telefondan Tailscale açıkken şu adrese gir: $URL"
echo "İpucu: Tarayıcıda 'Ana ekrana ekle' dersen uygulama gibi açılır."
