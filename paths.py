"""Dosya yerleri: kaynak koddan çalışırken proje klasörü, kuruluyken kullanıcı klasörü."""
import os
import sys

APP_DIR = os.path.dirname(os.path.abspath(__file__))  # web, assets ve models burada
FROZEN = getattr(sys, "frozen", False)
# Kurulum klasörü güncellemede değişir; ayarlar ve günlük ondan ayrı durur.
DATA_DIR = os.path.join(os.environ.get("APPDATA", APP_DIR), "Jarvis") if FROZEN else APP_DIR
ENV_PATH = os.path.join(DATA_DIR, ".env")

os.makedirs(DATA_DIR, exist_ok=True)
