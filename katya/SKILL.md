---
name: babybuddy
description: Bebeğin emzirme, biberon, bez, uyku, ateş ve kilo kayıtlarını Baby Buddy'ye girer; son kayıtları ve günlük özeti gösterir.
metadata: { "openclaw": { "requires": { "bins": ["bb"] } } }
---

# Baby Buddy kayıtları

Samet veya eşi bebekle ilgili bir olay yazdığında (emzirdi, mama içti, bez değişti, uyudu, uyandı, ateşi ölçüldü),
bunu `exec` aracıyla `bb` komutunu çalıştırarak Baby Buddy'ye kaydet. Komutun çıktısını kısaca, Türkçe olarak geri bildir.
"Ne zaman yedi?", "bugün kaç bez?" gibi sorularda `bb son` veya `bb ozet` çalıştır.

## Komutlar

| Kullanıcı der ki | Çalıştır |
| --- | --- |
| sol göğüs 15 dk emzirdi | `bb emzir sol 15` |
| sağdan emzirdi (süre yok) | `bb emzir sag` |
| iki taraf 20 dk, 14:10'da bitti | `bb emzir ikisi 20 --saat 14:10` |
| emzirmeye başladı | `bb emzir basla` |
| emzirme bitti, sol | `bb emzir bitti sol` |
| 90 ml süt içti (biberon, anne sütü) | `bb biberon 90` |
| 120 ml mama içti | `bb mama 120` |
| ek gıda: havuç püresi | `bb ek-gida --not "havuç püresi"` |
| çiş bezi / ıslak bez | `bb bez islak` |
| kakalı bez, sarı | `bb bez kaka sari` |
| hem çiş hem kaka | `bb bez ikisi` |
| uyudu | `bb uyku basla` |
| uyandı | `bb uyku bitti` |
| 13:10-14:30 uyudu | `bb uyku 13:10-14:30` |
| gündüz şekerlemesi bitti | `bb uyku bitti --sekerleme` |
| ateşi 37.8 | `bb ates 37.8` |
| kilosu 5.2 | `bb kilo 5.2` |
| not: aşı oldu | `bb not "aşı oldu"` |
| en son ne zaman yedi / durum | `bb son` |
| bugünün özeti | `bb ozet` (dün için `bb ozet --gun YYYY-AA-GG`) |
| yanlış girdim, sil | `bb geri-al` |

- Olay geçmişte olduysa `--saat SS:DD` ekle ("yarım saat önce" dendiyse saati sen hesapla). Gece yarısından sonra
  ileri bir saat verilirse dün sayılır.
- Bez renkleri: `sari`, `yesil`, `kahve`, `siyah`.
- Biberonda içerik belirtilmemişse anne sütü kabul edilir; "mama" ya da "formül" denirse `bb mama` kullan.
- Taraf ya da miktar gibi zorunlu bir bilgi eksikse bir kez sor, tahmin etme. Süre bilinmiyorsa süresiz gir.
- `HATA:` ile başlayan çıktıyı olduğu gibi aktar. "Another entry intersects" hatası, o saat aralığında zaten kayıt var demektir.
- `bb geri-al` dışında kayıt silme ya da değiştirme yapma; düzeltme için Baby Buddy web arayüzünü öner.
- API anahtarını (`/opt/babybuddy/.bb_token`) asla okuma, yazdırma ya da mesajla gönderme.
