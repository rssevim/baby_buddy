# Baby Buddy (ARM sunucu kurulumu)

[Baby Buddy](https://github.com/babybuddy/babybuddy), bebeğin uyku, beslenme, bez, ağırlık gibi kayıtlarını tutan açık kaynak bir uygulama. Türkçe dil desteği var.

Bu repo, Baby Buddy'yi Oracle ARM sunucusuna (Ubuntu 24.04, Docker) kurmak için gereken dosyaları içerir.

| Dosya | Ne işe yarar |
|---|---|
| `docker-compose.yml` | Baby Buddy konteyneri. Sadece `127.0.0.1:8000`'de çalışır, internete açık değil. Saat dilimi İstanbul. |
| `install.sh` | Kurar veya günceller. Tekrar çalıştırmak güvenlidir. |
| `backup.sh` | Günlük yedek (her gece 03:30), son 14 yedek `/opt/babybuddy/backups` içinde. |

## Kurulum (telefondan, OCI Cloud Shell ile)

1. Oracle Cloud'a gir, sağ üstteki `>_` simgesiyle Cloud Shell'i aç.
2. Şu komutu yapıştır:

```bash
ssh ubuntu@152.70.29.57 'rm -rf ~/baby_buddy && git clone -q -b claude/project-thread-js7h0t https://github.com/rssevim/baby_buddy ~/baby_buddy && sudo bash ~/baby_buddy/install.sh'
```

3. Sonunda `TAMAM: Baby Buddy çalışıyor` yazısını görmelisin.

Güncellemek için aynı komutu tekrar çalıştırman yeterli (veriler `/opt/babybuddy/config` içinde kalır).

## İlk ayarlar

- İlk giriş: kullanıcı `admin`, şifre `admin`. Hemen değiştir.
- Türkçe: sağ üst menü > **Settings** > **Language** > **Türkçe**. Dil her kullanıcı için ayrı seçilir.
- Eşin için ayrı kullanıcı aç: menü > **Users** > **Add user**.

## Telefondan erişim

Şu an uygulama sadece sunucunun içinden erişilebilir. Telefondan erişim için iki yol var (henüz kurulmadı):

- **Tailscale (önerilen):** Telefonlara Tailscale uygulaması kurulur, uygulama sadece sizin cihazlarınıza açık olur. Port açmak gerekmez.
- **Alan adı + HTTPS (Caddy):** İnternetten herkese açık bir adres olur, alan adı ve 80/443 portlarının açılması gerekir.

Hangisi seçilirse adresi `/opt/babybuddy/.env` içindeki `CSRF_TRUSTED_ORIGINS` satırına eklenir ve `install.sh` tekrar çalıştırılır.

## Yedekten geri yükleme

```bash
cd /opt/babybuddy
sudo docker compose down
sudo mkdir -p /tmp/bb_restore
sudo tar -xzf backups/babybuddy-YYYYMMDD-HHMM.tgz -C /tmp/bb_restore
sudo cp -a /tmp/bb_restore/db/. config/
sudo docker compose up -d
```

Elle yedek almak için: `sudo /opt/babybuddy/backup.sh`

## Faydalı komutlar

```bash
cd /opt/babybuddy
sudo docker compose ps          # durum
sudo docker compose logs -f     # loglar
sudo docker compose restart     # yeniden başlat
```
