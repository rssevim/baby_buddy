# Baby Buddy (ARM sunucu kurulumu)

[Baby Buddy](https://github.com/babybuddy/babybuddy), bebeğin uyku, beslenme, bez, ağırlık gibi kayıtlarını tutan açık kaynak bir uygulama. Türkçe dil desteği var.

Bu repo, Baby Buddy'yi Oracle ARM sunucusuna (Ubuntu 24.04, Docker) kurmak için gereken dosyaları içerir.

| Dosya | Ne işe yarar |
|---|---|
| `docker-compose.yml` | Baby Buddy konteyneri. Sadece `127.0.0.1:8000`'de çalışır, internete açık değil. Saat dilimi İstanbul. |
| `install.sh` | Kurar veya günceller. Tekrar çalıştırmak güvenlidir. |
| `backup.sh` | Günlük yedek (her gece 03:30), son 14 yedek `/opt/babybuddy/backups` içinde. |
| `katya.sh` | Katya (OpenClaw) için `bb` komutunu, API anahtarını ve `babybuddy` skill'ini kurar. |
| `tools/bb.py` | `bb` komutu: Telegram'dan/terminalden hızlı kayıt (emzirme, biberon, bez, uyku, özet). |
| `katya/SKILL.md` | Katya'ya `bb` komutunu ne zaman ve nasıl kullanacağını anlatan skill. |
| `homeassistant/` | Home Assistant'ta tek dokunuşla kayıt kartı ve script'leri ([kurulum](homeassistant/README.md)). |

## Kurulum (telefondan, OCI Cloud Shell ile)

1. Oracle Cloud'a gir, sağ üstteki `>_` simgesiyle Cloud Shell'i aç.
2. Şu komutu yapıştır:

```bash
ssh ubuntu@152.70.29.57 'rm -rf ~/baby_buddy && git clone -q -b claude/project-thread-js7h0t https://github.com/rssevim/baby_buddy ~/baby_buddy && sudo bash ~/baby_buddy/install.sh && sudo bash ~/baby_buddy/tailscale.sh'
```

3. Tailscale giriş linki çıkarsa telefonda açıp Home Assistant'ta kullandığın Tailscale hesabıyla onayla. HTTPS'i açmanı isteyen bir link çıkarsa onu da aç ve onayla.
4. Sonunda `TAMAM: Telefondan ... şu adrese gir: https://arm.xxxx.ts.net` yazısını görmelisin.

Güncellemek için aynı komutu tekrar çalıştırman yeterli (veriler `/opt/babybuddy/config` içinde kalır).

## İlk ayarlar

- İlk giriş: kullanıcı `admin`, şifre `admin`. Hemen değiştir.
- Türkçe: sağ üst menü > **Settings** > **Language** > **Türkçe**. Dil her kullanıcı için ayrı seçilir.
- Eşin için ayrı kullanıcı aç: menü > **Users** > **Add user**.

## Telefondan erişim (Tailscale)

`tailscale.sh`, sunucuyu Tailscale ağına ekler ve Baby Buddy'yi `https://arm.<tailnet>.ts.net` adresinde yayınlar. İnternete port açılmaz, adresi sadece Tailscale'e bağlı cihazlar görür.

- Telefonda Tailscale uygulaması açık olsun, adresi tarayıcıda aç.
- Tarayıcıda "Ana ekrana ekle" dersen uygulama gibi açılır.
- Eşinin telefonu da aynı Tailscale ağında olmalı (Tailscale yönetim panelinden davet edilebilir).

## Katya'dan kayıt (Telegram)

Sunucuda bir kez çalıştır (Katya'ya da çalıştırtabilirsin):

```bash
cd ~/baby_buddy && git pull -q && sudo bash katya.sh
```

Script OpenClaw kullanıcısını `~/.openclaw` klasöründen bulur (bulamazsa `sudo bash katya.sh <kullanici>`),
Baby Buddy'deki ilk yönetici kullanıcı için bir API anahtarı oluşturup `/opt/babybuddy/.bb_token` dosyasına
(sadece o kullanıcı okuyabilir) yazar ve skill'i `~/.openclaw/workspace/skills/babybuddy/` altına koyar.
Katya skill'i hemen görmezse Telegram'da `/new` yaz.

Sonra Katya'ya düz Türkçe yazman yeterli: "sol 15 dk emzirdi", "90 ml mama içti", "kakalı bez", "uyudu",
"uyandı", "en son ne zaman yedi?", "bugünün özeti", "yanlış girdim sil". Komutların tam listesi:
[`katya/SKILL.md`](katya/SKILL.md) ya da sunucuda `bb --help`.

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
