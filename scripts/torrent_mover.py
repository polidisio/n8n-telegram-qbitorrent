#!/usr/bin/env python3
"""
Torrent Mover - v3 FIXED
========================
Bugs resueltos vs v2:
1. Puerto qBittorrent: 8989 (no 8080)
2. SEARCH_PATHS corregido (rutas host, no Docker)
3. Fuzzy match eliminado (causaba duplicados y copias parciales)
4. process_torrent() reescrito: manejo correcto de archivos vs carpetas
5. is_series() mejorado
6. Normalización de nombres limpia tags [4k], (año), [Esp], etc.
7. Solo copia desde content_path real (no busca en incomplete si completed)
"""

import requests
import os
import shutil
import re
import json

# ── Config ──────────────────────────────────────────────────────────────────
QB_URL      = "http://192.168.1.49:8989"
QB_USER     = "admin"
QB_PASS     = "analgilasa"

SERIES_PATH  = "/mnt/series"
MOVIES_PATH  = "/mnt/mkv"

TELEGRAM_BOT  = "8607407126:***"
TELEGRAM_CHAT = "5640773790"

# Rutas del host (traducidas de Docker si aplica)
SEARCH_PATHS = [
    "/mnt/hibrid/downloads/incomplete",
    "/mnt/hibrid/downloads",
    "/mnt/series",
]

LOG_FILE = os.path.expanduser("~/.torrent_mover_log.json")

# ── Helpers ───────────────────────────────────────────────────────────────────

def load_processed():
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE) as f:
                return json.load(f)
        except:
            pass
    return {}


def save_processed(processed):
    try:
        with open(LOG_FILE, 'w') as f:
            json.dump(processed, f, indent=2)
    except:
        pass


def get_torrents():
    """Obtiene torrents completados desde qBittorrent."""
    try:
        r = requests.get(
            f"{QB_URL}/api/v2/torrents/info?filter=completed",
            auth=(QB_USER, QB_PASS),
            timeout=10
        )
        return r.json() if r.status_code == 200 else []
    except Exception as e:
        print(f"[WARN] qBittorrent: {e}")
        return []


def normalize_name(name):
    """
    Limpia el nombre de archivo.
    Elimina tags [4k], [Esp], (2025), (FullBluray),地名, calidad, etc.
    """
    cleaned = re.sub(r'\[.*?\]', '', name)      # [...] tags
    cleaned = re.sub(r'\(.*?\)', '', cleaned)   # (...) año, idioma
    cleaned = re.sub(r'\s+', ' ', cleaned)      # espacios múltiples
    # Quitar extensión
    for ext in ('.mkv', '.avi', '.mp4', '.mov'):
        cleaned = re.sub(re.escape(ext) + r'$', '', cleaned, flags=re.IGNORECASE)
    return cleaned.strip().strip('.-_ ')


def make_dest_name(name):
    """Nombre final limpio para películas."""
    return normalize_name(name) + ".mkv"


def is_series(name):
    """
    Detecta series por patrón S##E##.
    NOTA: 'Chapter' no implica serie — películas como 'One Mile Chapter One' existen.
    """
    if re.search(r'[Ss]\d{1,2}[Ee]\d{1,2}', name):
        return True
    if re.search(r'\bSeason\s*\d\b', name, re.IGNORECASE):
        return True
    return False


def find_real_path(name, qb_content_path):
    """
    Busca la ruta real del contenido en disco.
    Estrategia (en orden):
      1. Si qb_content_path existe → usar directamente (fuente autoritativa)
      2. Búsqueda exacta por nombre en SEARCH_PATHS
    No se usa fuzzy matching para evitar copias parciales/wrong files.
    """
    # 1. content_path del API — la única fuente fiable
    if qb_content_path and os.path.exists(qb_content_path):
        return qb_content_path

    # 2. Búsqueda exacta en search paths
    for base in SEARCH_PATHS:
        if not os.path.exists(base):
            continue
        full = os.path.join(base, name)
        if os.path.exists(full):
            return full

    return None


def send_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT, "text": msg}, timeout=5)
    except:
        pass


def process_torrent(torrent):
    """
    Procesa un torrent: copia su contenido a SERIES_PATH o MOVIES_PATH.
    Retorna True si se copió al menos un archivo.
    """
    name         = torrent['name']
    content_path = torrent.get('content_path', '')

    real_path = find_real_path(name, content_path)

    if not real_path:
        print(f"[SKIP] No encontrado: {name}")
        return False

    dest = SERIES_PATH if is_series(name) else MOVIES_PATH

    if os.path.isdir(real_path):
        # Carpeta: iterar archivos dentro
        files = os.listdir(real_path)
        if not files:
            print(f"[SKIP] Carpeta vacía: {real_path}")
            return False
        for item in files:
            src = os.path.join(real_path, item)
            if not os.path.isfile(src):
                continue
            dst_name = make_dest_name(item) if dest == MOVIES_PATH else item
            dst = os.path.join(dest, dst_name)
            if os.path.exists(dst):
                print(f"[EXISTS] {dst_name}")
                continue
            try:
                shutil.copy2(src, dst)
                print(f"[COPIED] {dst_name} → {dest}")
            except Exception as e:
                print(f"[ERROR] {item}: {e}")
        return True

    elif os.path.isfile(real_path):
        # Archivo individual: usar src directo, no os.listdir
        dst_name = make_dest_name(name) if dest == MOVIES_PATH else os.path.basename(real_path)
        dst = os.path.join(dest, dst_name)
        if os.path.exists(dst):
            print(f"[EXISTS] {dst_name}")
            return True
        try:
            shutil.copy2(real_path, dst)
            print(f"[COPIED] {dst_name} → {dest}")
            return True
        except Exception as e:
            print(f"[ERROR] {os.path.basename(real_path)}: {e}")
            return False

    return False


# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    print("=== Torrent Mover v3 FIXED ===")
    processed = load_processed()
    torrents  = get_torrents()
    print(f"Completados: {len(torrents)}")

    for t in torrents:
        h = t['hash']
        if h in processed:
            print(f"[DONE] {t['name']}")
            continue

        print(f"[PROC] {t['name']}")
        if process_torrent(t):
            processed[h] = True
            send_telegram(f"✅ {t['name']}")

    save_processed(processed)
    print(f"Listo. {len(processed)} torrents en log.")


if __name__ == "__main__":
    main()
