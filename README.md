# Jarvis

Türkçe sesli/yazılı komutlarla PC'ni yöneten, Jarvis/Ultron persona
geçişli masaüstü asistanı.

## Kurulum

1. `python -m venv .venv`
2. `.venv\Scripts\pip install -r requirements.txt`
3. `.env.example` dosyasını `.env` olarak kopyala, `ANTHROPIC_API_KEY`
   değerini [console.anthropic.com](https://console.anthropic.com)'dan
   aldığın anahtarla doldur.
4. `python app.py` ile başlat.

## Kullanım

- `Ctrl+Alt+J`: pencereyi göster/gizle
- Metin kutusuna yaz + Enter, ya da mikrofon düğmesine bas/tekrar bas
  (push-to-talk)
- "Ultron'a geç" / "Jarvis'e dön" diyerek persona değiştir

## Windows başlangıcına ekleme (opsiyonel)

`python scripts\add_to_startup.py`
