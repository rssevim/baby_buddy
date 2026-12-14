# Home Assistant'tan tek dokunuşla kayıt

Home Assistant'taki bir "Bebek" kartından emzirme, biberon, bez ve uyku kaydı girilir. Kart ayrıca son beslenme,
son bez ve açık uyku sayacını gösterir. Kayıtlar Katya'dan (`bb` komutu) girilenlerle aynı yere gider.

## 1. Home Assistant Baby Buddy'ye ulaşabiliyor mu?

Baby Buddy yalnızca Tailscale üzerinden açık. HA'daki Tailscale eklentisi varsayılan ayarla (userspace networking)
HA'nın kendisinin başka Tailscale cihazlarına gitmesine izin vermeyebilir. Önce dene:

HA > Ayarlar > Eklentiler > **Terminal & SSH** > Aç, sonra:

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://arm.<tailnet>.ts.net/login/
```

- `200` çıktıysa 2. adıma geç.
- Hata verirse: Tailscale eklentisinin **Yapılandırma** sekmesinde `userspace_networking` seçeneğini kapat, eklentiyi
  yeniden başlat, Terminal'de `ha dns options --servers dns://100.100.100.100 && ha dns restart` çalıştır ve
  `curl` komutunu tekrar dene. (Kaynak: eklentinin belgeleri, "userspace_networking" bölümü.)

## 2. Baby Buddy API anahtarı

Baby Buddy web arayüzünde sağ üst menü > **Ayarlar** (kullanıcı ayarları). Sayfadaki **API anahtarı**nı kopyala.
Bu anahtar sadece HA'nın entegrasyon formuna yapıştırılır; sohbete ya da repoya yazma.

## 3. Entegrasyonu kur (HACS)

1. HACS > sağ üstte ara: **Baby Buddy** > İndir. Sonra HA'yı yeniden başlat.
2. Ayarlar > Cihazlar ve Hizmetler > **Entegrasyon ekle** > Baby Buddy:
   - Adres: `https://arm.<tailnet>.ts.net`
   - Port: `443`
   - Yol: boş
   - API anahtarı: 2. adımdaki anahtar
3. Entegrasyon bebek için şu varlıkları oluşturur (ad "Ada Sevim" ise `ada_sevim`):
   - `sensor.ada_sevim_baby`, `switch.ada_sevim_timer`
   - `sensor.ada_sevim_last_feeding`, `sensor.ada_sevim_last_change`, `sensor.ada_sevim_last_sleep` ...

   Gerçek adları Ayarlar > Varlıklar'da "baby buddy" diye arayarak doğrula.

## 4. Script'ler ve kart

1. [`scripts.yaml`](scripts.yaml) içindeki `bebek_adi` geçen her yeri 3. adımdaki adla değiştir (ör. `ada_sevim`).
2. İçeriği HA'daki `/config/scripts.yaml` dosyasının sonuna ekle (File editor ya da Terminal), sonra
   Geliştirici Araçları > YAML > **Script'ler**i yeniden yükle.
3. [`dashboard-card.yaml`](dashboard-card.yaml) içinde de `bebek_adi`'yi değiştir. Dashboard > Düzenle > Kart ekle >
   **Manuel**, içeriği yapıştır.

Butonlar:

| Buton | Dokununca | Basılı tutunca |
| --- | --- | --- |
| Sol / Sağ / İki taraf | Şimdi biten 15 (iki taraf: 20) dk emzirme | Süreyi ve tarafı seçerek kaydet |
| Biberon 90 ml / Mama 120 ml | Biberon kaydı | Miktar seç |
| Islak bez / Kakalı bez | Bez kaydı | — |
| Uyudu / Uyandı | "uyku" sayacını başlatır / uyku kaydına çevirir | — |

Notlar:

- "Uyudu" ile başlayan sayaç Katya'daki `bb uyku bitti` ile de kapatılabilir, tersi de geçerli.
- Hatalı kayıt Baby Buddy web arayüzünden ya da Katya'ya "yanlış girdim, sil" diyerek (`bb geri-al`, yalnızca Katya'nın
  girdiği son kaydı siler) düzeltilir.
- Entegrasyon hatalarını sessizce loglar; bir butona basınca kayıt görünmezse Ayarlar > Sistem > Günlükler'de
  `babybuddy` ara.
