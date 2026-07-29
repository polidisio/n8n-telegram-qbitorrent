# Documentación Técnica - Sistema Telegram → qBittorrent → NAS

**Fecha:** 29 Julio 2026
**Estado:** ✅ Operacional
**Versión:** 2.0 (reemplaza n8n por Python + systemd)

---

## Arquitectura Actual

```
Telegram ──→ @SaraibaCLI_bot ──→ torrent_mover.py (systemd) ──→ NAS
                                     ↓
                              qBittorrent :8080
                                     ↓
                               notificaciones ✅
```

**Implementación real:**
- Script: `/home/jmaudisio/scripts/torrent_mover.py`
- Servicio: `torrent-mover.service` (systemd)
- Intervalo: cada 30 segundos

> ⚠️ **Nota importante:** Este repositorio se llamaba `n8n-telegram-qbitorrent` por su historia. La implementación actual **no usa n8n** — fue reemplazada por un script Python debido a problemas con Node.js 24 y el task runner de n8n.

---

## Componentes Activos

| Componente | Ubicación | Estado |
|---|---|---|
| Script Python | `/home/jmaudisio/scripts/torrent_mover.py` | ✅ |
| Servicio systemd | `/etc/systemd/system/torrent-mover.service` | ✅ |
| qBittorrent | `192.168.1.49:8080` | ✅ |
| Bot Telegram | `@SaraibaCLI_bot` | ✅ |
| n8n (Docker) | `/home/jmaudisio/n8n/` | ❌ Inactivo |

---

## Servicio Systemd: torrent-mover

```ini
[Unit]
Description=Torrent Mover Service
After=network.target

[Service]
Type=simple
User=jmaudisio
ExecStart=/usr/bin/bash -c 'while true; do python3 /home/jmaudisio/scripts/torrent_mover.py 2>/dev/null; sleep 30; done'
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Estado actual:**
- Loaded: enabled
- Active: active (running)
- Memoria: ~906MB
- Intervalo: 30 segundos

---

## Script Python: torrent_mover.py

### Flujo de ejecución

```
1. Consulta qBittorrent: GET /api/v2/torrents/info?filter=completed
2. Para cada torrent completado:
   - Verificar si ya fue procesado (log JSON)
   - Buscar archivo en SEARCH_PATHS
   - Detectar tipo: serie (S##E##) vs película
   - Copiar a destino: /mnt/series o /mnt/mkv
   - Registrar en ~/.torrent_mover_log.json
   - Enviar notificación Telegram
3. Esperar 30 segundos y repetir
```

### Configuración

```python
QB_URL = "http://192.168.1.49:8080"
QB_USER = "admin"
QB_PASS = "analgilasa"

SERIES_PATH = "/mnt/series"
MOVIES_PATH = "/mnt/mkv"

TELEGRAM_BOT = "8607407126:***"
TELEGRAM_CHAT = "5640773790"

SEARCH_PATHS = [
    "/mnt/hibrid/downloads/incomplete",
    "/downloads/incomplete",
    "/mnt/series",
    "/downloads",
]
```

### Detección de tipo

- **Serie:** contiene patrón `S##E##` → `/mnt/series/`
- **Película:** cualquier otro → `/mnt/mkv/`

---

## Montajes NFS

| mount | Origen | Destino |
|---|---|---|
| Series | `192.168.1.150:/volume1/SERIES` | `/mnt/series` |
| Películas | `192.168.1.150:/volume1/MKV` | `/mnt/mkv` |

---

## Problemas Resueltos

### 1. qBittorrent: archivos en `incomplete/` al 100%
**Causa:** `temp_path_enabled: true` — descarga a `incomplete/` pero no mueve a destino
**Solución:** `temp_path_enabled: false` (configurado en qBittorrent)

### 2. n8n task runner crash
**Causa:** Node.js v24 + Axios 1.18.0 incompatibilidad
**Solución:** Reemplazado por `torrent_mover.py` + systemd

---

## Monitoreo

```bash
# Estado del servicio
sudo systemctl status torrent-mover

# Logs en tiempo real
sudo journalctl -u torrent-mover -f

# Últimas 50 líneas
sudo journalctl -u torrent-mover -n 50

# Log de procesados
cat ~/.torrent_mover_log.json | python3 -m json.tool
```

---

## Historial de Cambios

| Fecha | Cambio |
|---|---|
| 2026-07-29 | Reemplazo n8n por torrent_mover.py + systemd |
| 2026-07-29 | `temp_path_enabled: false` en qBittorrent |
| 2026-07-29 | Desactivación container n8n |
