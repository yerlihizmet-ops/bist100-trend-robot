# bist100-trend-robot
BIST 100 5 Dakikalık Trend Kırılım ve Telegram Sinyal Sistemi

GitHub Actions workflow'u her 15 dakikada bir tarama çalıştırır.

Telegram sinyallerinde stop, AL için sinyal mumunun en düşük seviyesine ve SAT
için en yüksek seviyesine ayarlanır. T1, T2 ve T3 hedefleri giriş fiyatından
sinyal mumunun boyunun sırasıyla 1, 2 ve 3 katı uzaklıktadır. Hacim filtresi,
sinyal mumunun hacmini önceki 20 mumun ortalama hacmiyle karşılaştırır
(en az 1,5 kat). Bu seviyeler gösterge amaçlıdır; yatırım tavsiyesi değildir.
