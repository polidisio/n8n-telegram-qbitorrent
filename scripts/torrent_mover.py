#!/usr/bin/env python3
import os, json, re, shutil, requests, logging
from pathlib import Path
from datetime import datetime
import time

QB_URL = os.getenv("QB_URL", "http://192.168.1.49:8080")
QB_USER = os.getenv("QB_USER", "admin")
QB_PASS = os.getenv("QB_PASS", "adminPassword")
TELEGRAM_BOT = os.getenv("TELEGRAM_BOT", "")
TELEGRAM_CHAT = os.getenv("TELEGRAM_CHAT", "")
SERIES_PATH = Path(os.getenv("SERIES_PATH", "/mnt/series"))
MOVIES_PATH = Path(os.getenv("MOVIES_PATH", "/mnt/mkv"))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

def get_completed_torrents():
    try:
        url = f"{QB_URL}/api/v2/torrents/info?filter=completed"
        response = requests.get(url, auth=(QB_USER, QB_PASS), timeout=5)
        return response.json() if response.status_code == 200 else []
    except requests.RequestException as e:
        logger.warning(f"Error obtaining completed torrents: {e}")
        return []
    except (ValueError, json.JSONDecodeError) as e:
        logger.warning(f"Error parsing qBittorrent response: {e}")
        return []

def is_series(filename):
    return bool(re.search(r'[Ss]\d{1,2}[Ee]\d{1,2}', filename))

logger.info("🚀 Torrent Mover iniciado")
torrents = get_completed_torrents()
logger.info(f"📦 {len(torrents)} torrent(s) completado(s)")
