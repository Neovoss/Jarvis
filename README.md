# Jarvis

Türkçe sesli/yazılı komutlarla PC'ni yöneten, Jarvis/Ultron persona
geçişli masaüstü asistanı.

## Kurulum

`JarvisKurulum.exe` dosyasını çalıştır; Python gerekmez. İlk açılışta Claude
API anahtarını sorar. Ayarlar ve günlük `%APPDATA%\Jarvis` klasöründe durur.

Kurulum dosyasını üretmek için (Inno Setup 6 gerekir):
`powershell -ExecutionPolicy Bypass -File installer\build.ps1`

## Kaynak koddan çalıştırma

Python 3.11+ gerektirir.

1. `python -m venv .venv`
2. `.venv\Scripts\pip install -r requirements.txt`
3. `.env.example` dosyasını `.env` olarak kopyala, `ANTHROPIC_API_KEY`
   değerini [console.anthropic.com](https://console.anthropic.com)'dan
   aldığın anahtarla doldur.
4. `.venv\Scripts\python app.py` ile başlat.

## Kullanım

- `Ctrl+Alt+J`: pencereyi göster/gizle
- Jarvis açılınca mikrofon kendiliğinden dinler: konuş, susunca cevap verir
  ve tekrar dinler. 60 saniye sessizlikte ya da "görüşürüz" deyince beklemeye
  geçer; "Jarvis" diye seslenince uyanır. Beklemede duyulanlar yalnızca
  bilgisayarında yazıya dökülür, adı geçmiyorsa hiçbir yere gönderilmez.
- Mikrofon düğmesi dinlemeyi tamamen kapatır/açar. Açılışta otomatik
  dinlemesin istersen `.env` dosyasına `JARVIS_AUTO_LISTEN=0` ekle.
- Metin kutusuna yaz + Enter (mikrofon açıkken de çalışır)
- "Ultron'a geç" / "Jarvis'e dön" diyerek persona değiştir
- Jarvis, pencere kapatılsa da sistem tepsisinde (system tray) çalışmaya
  devam eder.

Jarvis konuşurken araya girebilirsin; "dur" ya da "sus" dersen yalnızca
susar. Ses hoparlörden mikrofona giriyorsa söz kesme o diyalog boyunca
kendiliğinden kapanır, bu yüzden kulaklık önerilir.

"Ekranda ne var?" ya da "şu düğmeye tıkla" dediğinde ekran görüntüsü alınıp
Anthropic API'sine gönderilir. Silme, gönderme, satın alma gibi tıklamalar her
zaman onay ister; bilinen oyunların içinde tıklama yapılmaz.

"Ekrandaki soruyu çöz ve cevabı yaz" gibi işlerde Jarvis bakar, tıklar, yazar
ve sonucu kontrol eder. **`Ctrl+Alt+S`** ya da mikrofon düğmesi süren işi durdurur.

Sesli diyalogda dosya silme/taşıma, uygulama kapatma, Wi-Fi kapatma,
bilgisayarı kapatma/yeniden başlatma ve parametreli komutlar önce "Emin
misin?" diye sorulur; yalnızca "evet" denirse yapılır.

**Uyarı:** Jarvis, **yazarak** verdiğin her komutu hiçbir onay istemeden ANINDA
uygular (dosya silme, uygulama kapatma, bilgisayarı yeniden başlatma
dahil). Silinen dosyalar kalıcı olarak değil, Geri Dönüşüm Kutusu'na
gider; yine de ne istediğine dikkat et.

### Onaysız Ultron

`.env` dosyasına `JARVIS_ULTRON_UNLIMITED=1` eklenirse Ultron hiçbir işlemde
"Emin misin?" diye sormaz; Jarvis sormaya devam eder. Yanlış duyulan bir söz de
hemen uygulanır, bu yüzden varsayılan olarak kapalıdır.

### Ses tanıma ve İngilizce

Türkçe cümlede İngilizce kelime kullanabilir ya da tamamen İngilizce
konuşabilirsin; İngilizce sorulara İngilizce cevap verir.

NVIDIA ekran kartı varsa büyük model (`large-v3-turbo`, ilk açılışta yaklaşık
1,6 GB iner) kartta çalışır, yoksa daha az isabetli `small` modeli işlemcide
çalışır. `JARVIS_STT_MODEL=small` büyük modeli kapatır. Kurulum dosyası şimdilik
yalnızca `small` modelini içerir.

### Mikrofon seçimi

Jarvis bağlı mikrofonların hepsini dinler ve konuştuğunu kullanır. Kulaklık
önceliklidir; web kamerasının mikrofonu yalnızca kulaklığa iki dakikadır
konuşulmuyorsa devreye girer.

### Canlı izleme

- **Ekran:** "İndirme bitince söyle", "hata çıkarsa uyar". Ekran 3 saniyede bir
  bilgisayarda karşılaştırılır, yalnızca değişiklik olunca **görüntünün tamamı**
  Anthropic API'sine gider. Varsayılan süre 60 dakikadır.
- **Kamera:** "Odaya biri girerse haber ver" (her zaman onay ister) ya da
  "kameradan bak". Birden çok kamera varsa `JARVIS_CAMERA=1` ile sırasını seç.
- **CANLI düğmesi:** Jarvis'in son gördüğü görüntüyü, tıkladığı noktayı ve
  attığı adımları gösterir. Kayıt tutulmaz.
- **Bilgisayar:** İşlemci, bellek, ekran kartı ve diskler üstte görünür. Ekran
  kartı 85 dereceyi, bellek %92'yi, işlemci 3 dakika boyunca %97'yi geçerse ya da
  diskte %5'ten az yer kalırsa sesli uyarır. `JARVIS_HEALTH_ALERTS=0` kapatır.

İzleme sürerken kırmızı bir çubuk görünür; oradaki **Durdur** düğmesi ya da
"izlemeyi bırak" durdurur. İzleme modeli `JARVIS_WATCH_MODEL` ile değişir
(varsayılan `claude-haiku-5-5`).

## Masaüstü kısayolu ve otomatik başlangıç

- Masaüstüne ekle: `.venv\Scripts\python scripts\add_to_desktop.py`
- Windows açılışında başlat: `.venv\Scripts\python scripts\add_to_startup.py`

Kaldırmak için ilgili `Jarvis` kısayolunu silmen yeterli (başlangıç
klasörü: `Win+R` → `shell:startup`). Jarvis zaten açıksa kısayol ikinci bir
kopya başlatmaz, açık pencereyi öne getirir. Kısayolla açıldığında hata
kayıtları `jarvis.log` dosyasına yazılır.
