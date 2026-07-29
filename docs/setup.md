# Setup - Telegram → qBittorrent Automation

## Sistema Actual

**Implementación:** Python + systemd (`torrent-mover.service`)
**qBittorrent:** `192.168.1.49:8080` (admin/analgilasa)
**Script:** `/home/jmaudisio/scripts/torrent_mover.py`

---

## Instalación Rápida

### 1. Crear script

```bash
mkdir -p /home/jmaudisio/scripts
# Copiar torrent_mover.py a /home/jmaudisio/scripts/
```

### 2. Crear servicio systemd

```bash
sudo nano /etc/systemd/system/torrent-mover.service
# Pegar contenido del README
sudo systemctl daemon-reload
sudo systemctl enable torrent-mover
sudo systemctl start torrent-mover
```

### 3. Configurar credenciales

Editar las variables en `torrent_mover.py`:
```python
QB_USER = "admin"
QB_PASS = "analgilasa"
TELEGRAM_BOT = "TU_TOKEN"
TELEGRAM_CHAT = "TU_CHAT_ID"
```

### 4. Verificar

```bash
sudo systemctl status torrent-mover
# Debe mostrar: active (running)

# Ver logs
sudo journalctl -u torrent-mover -f
```

---

## Docker n8n (Inactivo)

⚠️ **El Docker setup de n8n NO está activo.** Fue reemplazado por `torrent_mover.py`.

El directorio `n8n/` contiene el setup anterior que tuvo problemas:
- Node.js 24 → crash en task runner
- Reemplazado por Python + systemd

Si se quisiera reactivar n8n en el futuro:
```bash
cd /home/jmaudisio/n8n
docker-compose up -d
# Asegurar: Node.js 20-alpine y N8N_NODES_CODEEXECUTION_MODE=inline
```

---

## Arquitectura de carpetas

```
/mnt/hibrid/downloads/incomplete/   ← descarga activa de qBittorrent
/mnt/series/                        ← películas
/mnt/mkv/                          ← películas (alternativo)
/home/jmaudisio/scripts/torrent_mover.py
~/.torrent_mover_log.json           ← log de procesados
```

---

## Detección automática

El script detecta si es serie o película buscando el patrón `S##E##` en el nombre del torrent.

- **Serie:** `The Bear S04E01.mkv` → `/mnt/series/`
- **Película:** `Scream 7 (2026).mkv` → `/mnt/mkv/`

---

## Notificaciones Telegram

El bot `@SaraibaCLI_bot` envía:
- ✅ `<nombre>` cuando termina de mover
- ❌ `<nombre> - <error>` si falla

El Chat ID debe corresponder al chat donde se recibirán las notificaciones.
