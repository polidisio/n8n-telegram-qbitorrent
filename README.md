# Telegram → qBittorrent Automation

Sistema automatizado para mover torrents completados de qBittorrent a carpetas organizadas en el NAS, con notificaciones a Telegram.

**Estado:** ✅ Operacional
**Implementación activa:** Python + systemd (`torrent-mover.service`)
**Última actualización:** 29 Julio 2026

> **Nota:** Este repositorio históricamente usó n8n. La implementación actual usa un script Python con systemd. El Docker setup de n8n está保留 pero **no está activo**.

---

## Arquitectura Actual

```
qBittorrent (192.168.1.49:8080)
    ↓ torrent completado (100%)
torrent-mover.py (systemd, cada 30s)
    ↓ detecta y mueve archivo
NAS (/mnt/series → SERIES, /mnt/mkv → PELÍCULAS)
    ↓ notificación
Telegram (@SaraibaCLI_bot)
```

---

## Componentes Activos

| Componente | Tecnología | Ubicación |
|---|---|---|
| Script automatización | Python 3 | `/home/jmaudisio/scripts/torrent_mover.py` |
| Servicio | systemd | `/etc/systemd/system/torrent-mover.service` |
| Cliente torrents | qBittorrent 5+ | Mac mini `:8080` |
| Notificaciones | Telegram Bot API | `@SaraibaCLI_bot` |
| Almacenamiento | NFS mounts | `/mnt/series`, `/mnt/mkv` |

---

## Flujo de Datos

```
1. torrent_mover.py ejecuta cada 30s (systemd loop)
2. Consulta qBittorrent: GET /api/v2/torrents/info?filter=completed
3. Para cada torrent completado:
   - Verifica si ya fue procesado (log JSON)
   - Busca archivo en /mnt/hibrid/downloads/incomplete/
   - Detecta tipo: serie (S##E##) vs película
   - Copia a destino: /mnt/series o /mnt/mkv
   - Registra en ~/.torrent_mover_log.json
   - Envía notificación a Telegram
4. Espera 30s y repite
```

---

## Instalación

### 1. Script Python

```bash
# Guardar en:
/home/jmaudisio/scripts/torrent_mover.py
```

### 2. Servicio systemd

**Archivo:** `/etc/systemd/system/torrent-mover.service`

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

```bash
# Activar servicio
sudo systemctl daemon-reload
sudo systemctl enable torrent-mover
sudo systemctl start torrent-mover

# Ver estado
sudo systemctl status torrent-mover

# Ver logs en tiempo real
sudo journalctl -u torrent-mover -f

# Reiniciar
sudo systemctl restart torrent-mover
```

---

## Configuración

### Variables en torrent_mover.py

```python
QB_URL = "http://192.168.1.49:8080"
QB_USER = "admin"
QB_PASS = "analgilasa"

SERIES_PATH = "/mnt/series"
MOVIES_PATH = "/mnt/mkv"

TELEGRAM_BOT = "8607407126:***"      # Token del bot
TELEGRAM_CHAT = "5640773790"         # Chat ID

SEARCH_PATHS = [
    "/mnt/hibrid/downloads/incomplete",
    "/downloads/incomplete",
    "/mnt/series",
    "/downloads",
]

LOG_FILE = os.path.expanduser("~/.torrent_mover_log.json")
```

### Detección de tipo

- **Serie:** contiene patrón `S##E##` (ej: `S01E05`, `s2e3`)
- **Película:** cualquier otro nombre

---

## Montajes NFS

```bash
# Series → /mnt/series
192.168.1.150:/volume1/SERIES  →  /mnt/series

# Películas → /mnt/mkv
192.168.1.150:/volume1/MKV     →  /mnt/mkv

# Verificar
df -h | grep -E "series|mkv"
```

---

## Monitoreo

```bash
# Estado del servicio
sudo systemctl status torrent-mover

# Logs
sudo journalctl -u torrent-mover -n 50

# Últimos archivos procesados
cat ~/.torrent_mover_log.json | python3 -m json.tool

# Archivos en destino
ls -lht /mnt/mkv | head -5
ls -lht /mnt/series | head -5
```

---

## Troubleshooting

| Problema | Solución |
|---|---|
| Notificaciones no llegan | Verificar Chat ID: `curl https://api.telegram.org/bot{TOKEN}/getUpdates` |
| Archivos no se mueven | Verificar permisos NFS: `ls -la /mnt/mkv /mnt/series` |
| Servicio no corre | `sudo systemctl restart torrent-mover` |
| Archivo "pegado" en log | Editar `~/.torrent_mover_log.json` y remover entrada |
| qBittorrent no responde | Verificar credenciales y que puerto 8080 está abierto |

---

## Docker n8n (Inactivo)

El directorio incluye Docker setup para n8n que **no está activo**. Loquel fue reemplazado por `torrent_mover.py` debido a problemas con Node.js 24 y el task runner de n8n.

Para desactivar n8n si alguna vez se reactivara:
```bash
cd /home/jmaudisio/n8n
docker-compose down
```
