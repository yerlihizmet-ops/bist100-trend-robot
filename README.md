# BIST 100 Trend Robotu

GitHub Actions, hafta ici BIST seansi boyunca her 5 dakikada bir (UTC 07:00-15:00)
100 BIST hissesi icin Yahoo Finance'in 5 dakikalik mum verisini tarar. Manuel
calistirmada da tarama yapilir; piyasa seansi disinda sinyal gonderilmez.

## Sinyal kurallari

- AL: tamamlanmis son mumda EMA 9, EMA 21'i yukari keser; RSI 14 > 50; hacim,
  onceki 20 mum ortalamasinin en az 1,5 kati; kapanis onceki 20 mumun en yuksek
  seviyesini asar.
- SAT: EMA 9, EMA 21'i asagi keser; RSI 14 < 50; ayni hacim kosulu saglanir ve
  kapanis onceki 20 mumun en dusuk seviyesinin altina iner.
- Stop, AL icin sinyal mumunun dusugu; SAT icin yuksegidir. T1/T2/T3, mum
  araliginin giristen itibaren sirasiyla 1x/2x/3x uzagindadir.
- Bir hisseye ayni yonlu sinyal tekrar gonderilmez; son yon GitHub Actions
  artifact'inda saklanir. Karsi yone yeni bir sinyal gonderilirse yon durumu
  guncellenir.
- Eksik veya seans icinde 20 dakikadan eski veriden sinyal uretilmez. Veri
  kaynagi, son mum zamani ve yasi eylem loglarinda ve Telegram bildiriminde
  raporlanir. Veri sorunu olan semboller tarama raporunda listelenir ve workflow
  basarisiz olarak isaretlenir.

## Veri kaynagi ve sinirlar

Fiyat verisi Yahoo Finance `yfinance` arayuzunden gelir. Bu kaynak gercek zamanli
olmayabilir; 5 dakikalik veride gecikme ve kapsama eksikligi olabilir. Kod, piyasa
acikken 20 dakikayi asan son mumlari reddeder. GitHub Actions zamanlamasi da
gercek zamanli calisma garantisi vermez.

`bist100_tickers.json`, Borsa Istanbul'un yayinlanmis endeks bilesen
calisma-kitaplarini derleyen
[GocmenCo/bist-constituents](https://github.com/GocmenCo/bist-constituents)
arsivindeki son endeks uyelik goruntusune dayanir. Arsivdeki son yayinlanmis
uyelik tarihi **2026-07-01** olup listedeki 100 sembol dogrulanir; daha yeni
planlanan inceleme icin henuz uyelik verisi yoktur. Tarama her calismada bu
tarihi raporlar ve 90 gunden eski oldugunda uyari verir. Resmi yeni bir uyelik
listesi yayinlandiginda bu dosya guncellenmelidir.

`TELEGRAM_TOKEN` ve `TELEGRAM_CHAT_ID` yalnizca GitHub Actions Secrets'tan
okunur. Kod demo, ornek veya temsili sinyal gondermez. Teknik seviyeler
yatirim tavsiyesi degildir.

## Calistirma ve raporlama

Otomatik calisma icin depo ayarlarinda `TELEGRAM_TOKEN` ve `TELEGRAM_CHAT_ID`
Actions secrets olarak tanimli olmali. Hisse bazli veri hatalari Actions
loglarina yazilir; her calismanin `scan-report` artifact'inda eksik/veri
gecikmesi listesi bulunur. Tekrar-bildirim durumu `scan-state` artifact'inda
saklanir.

Yerel testler:

```bash
python -m unittest discover -s tests
```
