# Jarvis Masaüstü Asistanı — Tasarım

**Tarih:** 2027-01-01
**Durum:** Onaylandı

## Amaç

Windows 11 PC üzerinde çalışan, Türkçe sesli ve yazılı komutlarla kullanılan,
tam yetkili bir masaüstü asistanı ("Jarvis"). Kullanıcı ne isterse (uygulama
açma, dosya yönetimi, sistem kontrolü, web araması, genel sohbet) sorgusuz
şekilde yapar.

## Kapsam (v1)

- Uygulama / dosya / klasör açma
- Dosya yönetimi: arama, taşıma, yeniden adlandırma, silme
- Sistem kontrolü: ses seviyesi, ekran parlaklığı, kapatma/yeniden başlatma,
  Wi-Fi açma/kapama, çalışan işlemleri listeleme/sonlandırma
- Web araması + genel soru-cevap
- Hem sesli hem yazılı komut girişi
- Sistem tepsisinde (tray) çalışan, kısayol tuşuyla ("Ctrl+Alt+J") dinlemeye
  başlayan bir arayüz
- İki persona arasında geçiş: **Jarvis** (nötr/yardımsever) ve **Ultron**
  (alaycı/hâkim tonda, aynı yetkilerle) — sesli/yazılı komutla veya HUD'daki
  düğmeyle değiştirilir

**Kapsam dışı (v1):** Her zaman dinleyen "Hey Jarvis" uyandırma kelimesi,
akıllı ev entegrasyonu, mobil uygulama, çoklu kullanıcı desteği.

## Mimari

```
[Mikrofon / Klavye] -> [STT: faster-whisper] -> [Claude API (tool-use)] -> [Araç Çalıştırıcı] -> [TTS: edge-tts] -> [Hoparlör / Sohbet Penceresi]
```

### Bileşenler

1. **Tetikleme ve arayüz katmanı** (`trigger.py`, `ui/`)
   - Sistem tepsisi simgesi (`pystray`)
   - Global kısayol tuşu (`keyboard` kütüphanesi) ile pencereyi
     göster/gizle ve dinlemeyi başlat/durdur
   - Arayüz: `pywebview` ile Windows'un yerleşik WebView2 motorunda
     render edilen özel bir HTML/CSS/JS arayüzü (Python backend'e
     `pywebview` köprüsüyle bağlanır). Görsel stil:
     - Koyu tema, cam efekti (glassmorphism), ince neon-mavi vurgular
       (Iron Man HUD hissi)
     - Ortada, dinlerken/konuşurken animasyonlu dalga/nabız efekti veren
       bir "Jarvis çekirdeği"
     - Akıcı geçişli sohbet balonlarıyla konuşma geçmişi
   - Sesle yazı aynı motoru ve aynı pencereyi kullanır

2. **Ses girişi/çıkışı** (`audio.py`)
   - Mikrofon kaydı: `sounddevice`
   - STT: `faster-whisper` (yerel model, Türkçe, `small`/`medium` model
     boyutu — doğruluk/hız dengesine göre ayarlanabilir)
   - TTS: `edge-tts` (Türkçe nöral ses, örn. `tr-TR-AhmetNeural`), çalma:
     `pygame.mixer`

3. **Beyin** (`brain.py`)
   - Anthropic Python SDK, Claude modeliyle tool-use (function calling)
   - Sistem promptu: Jarvis kimliği, Türkçe yanıt verme kuralı, araçları
     sorgusuz/onaysız çağırma talimatı
   - Konuşma geçmişi bellekte tutulur (oturum boyunca)
   - Web araması için Claude'un yerleşik (hosted) web_search aracı kullanılır

4. **Araçlar** (`tools/`)
   - `apps.py`: uygulama/dosya/klasör açma (`os.startfile`, `subprocess`)
   - `files.py`: arama (`os.walk`/`glob`), taşıma/yeniden adlandırma
     (`shutil`), silme (`send2trash` — bkz. Güvenlik notu)
   - `system.py`: ses (`pycaw`), parlaklık (`screen-brightness-control`),
     kapatma/yeniden başlatma (`subprocess` + `shutdown.exe`), Wi-Fi
     (`netsh` komutları), işlem yönetimi (`psutil`)
   - Her araç Claude tool-use şemasında (`name`, `description`,
     `input_schema`) tanımlanır

5. **Orkestrasyon döngüsü** (`jarvis.py`)
   - Giriş (ses→metin veya doğrudan yazı) alınır
   - Önce yerel persona-komutu kontrolü yapılır (bkz. aşağıda); eşleşmezse
     Claude'a gönderilir
   - Claude'a gönderilir; Claude ya direkt cevap verir ya da bir/birden çok
     araç çağırır
   - Araç sonucu Claude'a geri beslenir, nihai Türkçe yanıt üretilir
   - Yanıt hem sohbet penceresinde gösterilir hem TTS ile seslendirilir

6. **Persona seçimi** (`persona.py`)
   - İki persona: **Jarvis** (varsayılan) ve **Ultron**. Kapasite
     (hangi araçları çağırabildiği, onaysız çalışma davranışı) ikisinde de
     **aynıdır** — sadece ton, ses ve arayüz teması değişir.
   - Geçiş, Claude'a gitmeden önce yerel olarak algılanır: giriş metninde
     ("ultron'a geç", "jarvis'e dön" vb. ifadeler) eşleşme olursa persona
     anında değiştirilir ve karaktere uygun kısa bir onay cümlesi
     söylenir/yazılır; ayrıca HUD üst çubuğunda küçük bir geçiş düğmesiyle
     de elle değiştirilebilir.
   - **Jarvis:** nötr, yardımsever, kısa ve net ton. Sistem promptu:
     "kibar ama gereksiz laf kalabalığı yapmayan bir yardımcı" kimliği.
     TTS: `tr-TR-AhmetNeural`, normal hız/perde. HUD teması: camgöbeği/
     mavi (mevcut tasarım).
   - **Ultron:** alaycı, üstten bakan, emir verir gibi konuşan "kötü AI"
     tonu — ama **işlevsel olarak Jarvis ile birebir aynı şekilde**,
     hiçbir komutu sorgulamadan/çekince belirtmeden yerine getirir; tonu
     sadece üslupta daha sert/küçümseyici olur. Sistem promptu bu kimliği
     ve üslubu tanımlar. TTS: aynı ses motoru, daha yavaş hız ve daha
     düşük perde (SSML `rate`/`pitch` ile) ile daha "metalik/tehditkâr"
     bir his verir. HUD teması: kızıl/tehdit kırmızısı vurgu rengine
     döner (camgöbeği yerine).

### Güvenlik notu (kullanıcı onaylı)

Tüm komutlar **sorgusuz ve onaysız** çalıştırılır — hiçbir işlem için
kullanıcıya soru sorulmaz. Tek fark: "sil" komutları `send2trash` ile
Geri Dönüşüm Kutusu'na gönderilir (kalıcı silme değil). Bu bir onay adımı
**değildir** — komut anında, sessizce çalıştırılır; sadece yanlış anlaşılan
bir komutta dosyanın tamamen kaybolmamasını sağlayan bir güvenlik ağıdır.

### Hata yönetimi

Bir araç hata verirse (örn. "dosya bulunamadı", "işlem reddedildi"), hata
mesajı Claude'a araç sonucu olarak geri beslenir; Claude bunu kullanıcıya
Türkçe, doğal bir cümleyle bildirir. Program çökmez, döngü devam eder.
Mikrofon/ses cihazı hatalarında otomatik olarak yazılı moda düşülür.

### Yapılandırma

`.env` dosyası (git'e eklenmez, `.gitignore`'da):
```
ANTHROPIC_API_KEY=...
JARVIS_HOTKEY=ctrl+alt+j
JARVIS_DEFAULT_PERSONA=jarvis
JARVIS_STT_MODEL=small
```

Persona tanımları (ses, ton, tema) `personas.py` içinde sabit olarak
tutulur; `.env`'e taşınmaz.

### Başlangıçta otomatik açılma

Windows Başlangıç klasörüne bir kısayol eklenerek (`pythonw.exe jarvis.py`),
oturum açılışında tepside sessizce başlaması sağlanabilir (opsiyonel,
kurulum sonrası kullanıcı talebiyle eklenir).

## Test / Doğrulama

Bu bir gerçek-PC kontrol aracı olduğu için otomatik testler sınırlıdır.
Kurulumdan sonra şu senaryolar kullanıcıyla birlikte canlı doğrulanır:

- Uygulama açma ("Chrome'u aç")
- Dosya arama ve taşıma
- Bir dosyayı silme (Geri Dönüşüm Kutusu'na düştüğü kontrol edilir)
- Ses seviyesi değiştirme
- Web araması / genel soru-cevap
- Sesli ve yazılı modların ikisi de
- Jarvis ↔ Ultron persona geçişi (ses, ton ve HUD renginin değiştiği
  doğrulanır)

Araç fonksiyonları için ayrıca birim testleri (`pytest`) yazılır (dosya
işlemleri gibi yan etkisi taklit edilebilen/mock'lanabilen kısımlar için).

## Bağımlılıklar

`anthropic`, `faster-whisper`, `edge-tts`, `sounddevice`, `pygame`,
`pystray`, `pywebview`, `keyboard`, `send2trash`, `pycaw`,
`screen-brightness-control`, `psutil`, `python-dotenv`
