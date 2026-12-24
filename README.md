# Python VPN & Ağ İzleme

Genel IP adresini, konumunu ve internet sağlayıcısını düzenli aralıklarla kontrol eden Python aracı.
VPN bağlantısının açılıp kapandığını IP değişikliğinden fark etmeye yarar.
VPN tüneli kurmaz ve VPN sunucusu yönetmez.

## Özellikler
- Yerel ve genel IP tespiti (ipify, yedek olarak ifconfig.me)
- IP'den ülke, şehir ve internet sağlayıcısı bilgisi (ip-api.com)
- Sonuçları CSV dosyasına kaydetme
- IP değişince isteğe bağlı Telegram bildirimi
- Ping ve hız testi

## Kurulum
```bash
git clone https://github.com/Egeogutucu26/Python-vpn.git
cd Python-vpn
pip install -r requirements.txt
```

## Kullanım
```bash
python3 main.py          # izlemeyi başlatır, Ctrl+C ile durur
python3 main.py --test   # tek seferlik ping ve hız testi
```

## Ayarlar
Ayarlar ortam değişkeninden veya `.env` dosyasından okunur. Hepsi isteğe bağlıdır.

| Değişken | Açıklama | Varsayılan |
| --- | --- | --- |
| `POLL_INTERVAL` | Kontrol aralığı (saniye) | `10` |
| `CSV_PATH` | Kayıt dosyası | `logs.csv` |
| `TELEGRAM_TOKEN` | Telegram bot anahtarı | yok |
| `TELEGRAM_CHAT_ID` | Bildirim gönderilecek sohbet | yok |

`logs.csv` IP ve konum bilgisi içerir, bu yüzden depoya eklenmez. Konum sorgusu ip-api.com'a şifresiz HTTP ile gider.
