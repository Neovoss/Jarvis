# Jarvis

Türkçe sesli/yazılı komutlarla PC'ni yöneten, Jarvis/Ultron persona
geçişli masaüstü asistanı.

Python 3.11+ gerektirir.

## Kurulum

1. `python -m venv .venv`
2. `.venv\Scripts\pip install -r requirements.txt`
3. `.env.example` dosyasını `.env` olarak kopyala, `ANTHROPIC_API_KEY`
   değerini [console.anthropic.com](https://console.anthropic.com)'dan
   aldığın anahtarla doldur.
4. `.venv\Scripts\python app.py` ile başlat.

## Kullanım

- `Ctrl+Alt+J`: pencereyi göster/gizle
- Metin kutusuna yaz + Enter, ya da mikrofon düğmesine bas/tekrar bas
  (push-to-talk)
- "Ultron'a geç" / "Jarvis'e dön" diyerek persona değiştir
- Jarvis, pencere kapatılsa da sistem tepsisinde (system tray) çalışmaya
  devam eder.

**Uyarı:** Jarvis, verdiğin her komutu hiçbir onay istemeden ANINDA
uygular (dosya silme, uygulama kapatma, bilgisayarı yeniden başlatma
dahil). Silinen dosyalar kalıcı olarak değil, Geri Dönüşüm Kutusu'na
gider; yine de ne istediğine dikkat et.

## Windows başlangıcına ekleme (opsiyonel)

`python scripts\add_to_startup.py`
