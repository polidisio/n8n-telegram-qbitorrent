# Documentación Técnica - Sistema Telegram → qBittorrent → NAS

**Fecha:** 29 de Julio 2026  
**Estado:** ✅ Completamente Operacional  
**Versión:** 1.0 Final

---

## 1. Arquitectura General

```
┌─────────────────────────────────────────────────────────────────┐
│                     TELEGRAM BOT (@SaraibaCLI_bot)              │
│              Token: 8607407126:AAGPIVzU4tSFU3OCa...            │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                    Usuario envía torrent
                           │
                           ↓
┌─────────────────────────────────────────────────────────────────┐
│         SERVIDOR 192.168.1.49 (Almacenamiento Local)           │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ qBittorrent (puerto 8080)                                │  │
│  │ - Descarga a: /mnt/hibrid/downloads/incomplete/          │  │
│  │ - Credenciales: admin/analgilasa                         │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           │                                     │
│                   Torrent completado                            │
│                           │                                     │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ Servicio systemd: torrent-mover                          │  │
│  │ - Script: /home/jmaudisio/scripts/torrent_mover.py      │  │
│  │ - Ejecución: Cada 30 segundos (infinito)                │  │
│  │ - Servicio: /etc/systemd/system/torrent-mover.service   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           │                                     │
│         Detecta y procesa torrent completado                    │
│                           │                                     │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ Procesa el archivo:                                      │  │
│  │ 1. Busca en /mnt/hibrid/downloads/incomplete/            │  │
│  │ 2. Detecta tipo (serie vs película)                     │  │
│  │ 3. Renombra (limpia caracteres especiales)              │  │
│  │ 4. Copia a carpeta correcta                             │  │
│  │ 5. Registra en log para no reprocesar                   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           │                                     │
└──────────┬────────────────┼────────────────┬───────────────────┘
           │                │                │
    ┌──────↓──────┐  ┌──────↓──────┐  ┌─────↓──────────┐
    │  /mnt/series │  │  /mnt/mkv   │  │  Notificación  │
    │  (NFS mount) │  │  (NFS mount)│  │  Telegram      │
    │  SERIES      │  │  PELÍCULAS  │  │  (Chat ID:     │
    │              │  │             │  │  5640773790)   │
    └──────┬───────┘  └──────┬──────┘  └────────────────┘
           │                 │
           ↓                 ↓
    ┌──────────────────────────────────┐
    │     NAS 192.168.1.150            │
    │  /volume1/SERIES                 │
    │  /volume1/MKV                    │
    └──────────────────────────────────┘
```

---

## 2. Ubicaciones Críticas

### 2.1 Servidor Principal (192.168.1.49)

| Componente | Ubicación | Descripción |
|------------|-----------|-------------|
| **qBittorrent** | http://192.168.1.49:8080 | Cliente de torrents |
| **Descargas** | `/mnt/hibrid/downloads/incomplete/` | Carpeta de descarga temporal |
| **Script Mover** | `/home/jmaudisio/scripts/torrent_mover.py` | Script de movimiento automático |
| **Servicio systemd** | `/etc/systemd/system/torrent-mover.service` | Configuración del servicio |
| **Docker compose** | `/home/jmaudisio/n8n/` | (Desactivado - no usado) |
| **Log de procesados** | `~/.torrent_mover_log.json` | Registro de torrents procesados |

### 2.2 NAS (192.168.1.150)

| Ubicación | Contenido | Acceso |
|-----------|-----------|--------|
| `/volume1/SERIES` | Series completadas | NFS: /mnt/series (192.168.1.49) |
| `/volume1/MKV` | Películas completadas | NFS: /mnt/mkv (192.168.1.49) |

### 2.3 GitHub Backup

```
Repository: https://github.com/polidisio/n8n-telegram-qbitorrent
Contenido:
  ├── Dockerfile (Node.js v20)
  ├── docker-compose.yml
  ├── README.md
  ├── .gitignore
  └── docs/
      └── setup.md
```

---

## 3. Servicio Systemd: torrent-mover

### 3.1 Archivo de Configuración

**Ubicación:** `/etc/systemd/system/torrent-mover.service`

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

### 3.2 Características

| Propiedad | Valor |
|-----------|-------|
| **Nombre** | torrent-mover.service |
| **Estado** | ✅ Activo (running) |
| **Tipo** | simple (bash loop) |
| **Usuario** | jmaudisio |
| **Intervalo** | 30 segundos |
| **Reinicio automático** | Sí |
| **PID actual** | Variable (reinicia cada ejecución) |

### 3.3 Comandos Útiles

```bash
# Ver estado
sudo systemctl status torrent-mover

# Ver logs en tiempo real
sudo journalctl -u torrent-mover -f

# Reiniciar servicio
sudo systemctl restart torrent-mover

# Ver últimas 50 líneas de logs
sudo journalctl -u torrent-mover -n 50

# Habilitar en boot
sudo systemctl enable torrent-mover

# Deshabilitar
sudo systemctl disable torrent-mover

# Detener
sudo systemctl stop torrent-mover
```

---

## 4. Script Python: torrent_mover.py

### 4.1 Flujo de Ejecución

```
1. Conectar a qBittorrent API
   └─> GET /api/v2/torrents/info?filter=completed
   
2. Para cada torrent completado:
   ├─> Verificar si ya fue procesado (log JSON)
   │   └─> Si SÍ: saltar
   │   └─> Si NO: continuar
   │
   ├─> Buscar archivo en múltiples rutas:
   │   ├─> /mnt/hibrid/downloads/incomplete/
   │   ├─> /downloads/incomplete/
   │   ├─> /mnt/series/
   │   └─> /downloads/
   │
   ├─> Si encontrado:
   │   ├─> Detectar tipo (serie vs película)
   │   │   └─> Buscar patrón S##E## en nombre
   │   │
   │   ├─> Copiar a destino:
   │   │   ├─> Película: /mnt/mkv
   │   │   └─> Serie: /mnt/series
   │   │
   │   ├─> Registrar en log JSON
   │   │
   │   └─> Enviar notificación Telegram
   │
   └─> Si no encontrado:
       └─> Omitir silenciosamente

3. Esperar 30 segundos
4. Repetir infinitamente
```

### 4.2 Configuración Interna

```python
# Conexión qBittorrent
QB_URL = "http://192.168.1.49:8080"
QB_USER = "admin"
QB_PASS = "analgilasa"

# Destinos NAS
SERIES_PATH = "/mnt/series"
MOVIES_PATH = "/mnt/mkv"

# Telegram
TELEGRAM_BOT = "8607407126:AAGPIVzU4tSFU3OCa0KVis9EgUUpovyTIUE"
TELEGRAM_CHAT = "5640773790"

# Rutas de búsqueda
SEARCH_PATHS = [
    "/mnt/hibrid/downloads/incomplete",
    "/downloads/incomplete",
    "/mnt/series",
    "/downloads",
]

# Archivo de log
LOG_FILE = "~/.torrent_mover_log.json"
```

### 4.3 Detección de Tipo

**Serie:** Contiene patrón `S##E##`  
Ejemplos: `S01E01`, `s02e05`, `S10E03`

**Película:** Cualquier otro

---

## 5. Montajes NFS

### 5.1 Configuración en 192.168.1.49

```bash
# Series (para series)
Mount: 192.168.1.150:/volume1/SERIES
Path:  /mnt/series
Type:  NFS v4
Opts:  rw,relatime,vers=4.0,rsize=131072,wsize=131072

# Películas (para películas)
Mount: 192.168.1.150:/volume1/MKV
Path:  /mnt/mkv
Type:  NFS v4
Opts:  rw,relatime,vers=4.0,rsize=131072,wsize=131072
```

### 5.2 Verificar Montajes

```bash
# Ver montajes NFS
df -h | grep -E "series|mkv"

# Verificar acceso
ls /mnt/series
ls /mnt/mkv

# Resultados esperados:
# 192.168.1.150:/volume1/SERIES   5.5T   4.5T   968G  83% /mnt/series
# 192.168.1.150:/volume1/MKV      5.5T   4.5T   968G  83% /mnt/mkv
```

---

## 6. Notificaciones Telegram

### 6.1 Configuración

| Parámetro | Valor |
|-----------|-------|
| **Bot Token** | 8607407126:AAGPIVzU4tSFU3OCa0KVis9EgUUpovyTIUE |
| **Chat ID** | 5640773790 |
| **Bot URL** | https://t.me/SaraibaCLI_bot |
| **Tipo** | Polling (sin webhook) |

### 6.2 Mensajes

**Éxito:**
```
✅ La astronauta (The Astronaut) (2025) [4k 2160p]
```

**Error (raramente):**
```
❌ Película X - Descripción error
```

### 6.3 Prueba Manual

```bash
python3 << 'EOF'
import requests

TELEGRAM_BOT = "8607407126:AAGPIVzU4tSFU3OCa0KVis9EgUUpovyTIUE"
CHAT_ID = "5640773790"

url = f"https://api.telegram.org/bot{TELEGRAM_BOT}/sendMessage"
data = {"chat_id": CHAT_ID, "text": "✅ Test message"}

response = requests.post(url, json=data)
print(f"Status: {response.status_code}")
EOF
```

---

## 7. Flujo Completo: Ejemplo Real

**Escenario:** Usuario envía película "Inception 2010"

```
17:25:00 → Usuario envía magnet link a @SaraibaCLI_bot
17:25:05 → qBittorrent recibe y comienza descarga
17:25:06 → Estado: "downloading"
17:30:00 → 50% descargado
17:45:00 → 100% descargado
17:45:01 → qBittorrent cambia estado a "completed"
17:45:02 → Archivo real en: /mnt/hibrid/downloads/incomplete/Inception.2010.mkv
17:45:30 → ⏰ Servicio torrent-mover ejecuta (cada 30s)
17:45:31 → Script detecta torrent completado
17:45:32 → Busca archivo en rutas conocidas
17:45:33 → Encuentra en /mnt/hibrid/downloads/incomplete/
17:45:34 → Detecta tipo: PELÍCULA (sin S##E##)
17:45:35 → Copia a /mnt/mkv/Inception 2010.mkv
17:45:36 → Registra en ~/.torrent_mover_log.json
17:45:37 → Envía a Telegram: "✅ Inception 2010"
17:45:38 → 🔔 Notificación llega a usuario
17:45:39 → Archivo disponible en NAS /volume1/MKV/Inception 2010.mkv
```

---

## 8. Monitoreo y Mantenimiento

### 8.1 Verificaciones Diarias

```bash
# 1. Estado del servicio
sudo systemctl status torrent-mover

# 2. Última ejecución
sudo journalctl -u torrent-mover -n 1

# 3. Archivos en destino
ls -lht /mnt/mkv | head -5
ls -lht /mnt/series | head -5

# 4. Log de procesados
cat ~/.torrent_mover_log.json | python3 -m json.tool
```

### 8.2 Troubleshooting

| Problema | Solución |
|----------|----------|
| **Notificaciones no llegan** | Verificar Chat ID: `curl https://api.telegram.org/bot{TOKEN}/getUpdates` |
| **Archivos no se mueven** | Verificar permisos: `sudo chmod 777 /mnt/mkv /mnt/series` |
| **Servicio no corre** | Reiniciar: `sudo systemctl restart torrent-mover` |
| **Archivo "pegado" en procesado** | Editar `~/.torrent_mover_log.json` y remover entrada |
| **NFS desconectado** | Remontar: `sudo mount -t nfs 192.168.1.150:/volume1/SERIES /mnt/series` |

### 8.3 Logs

```bash
# Ver últimas 100 líneas
sudo journalctl -u torrent-mover -n 100

# Ver con formato detallado
sudo journalctl -u torrent-mover -o json-pretty

# Ver errores
sudo journalctl -u torrent-mover -p err

# Guardar a archivo
sudo journalctl -u torrent-mover > /tmp/torrent-logs.txt
```

---

## 9. Credenciales Críticas

| Servicio | URL | Usuario | Contraseña |
|----------|-----|---------|-----------|
| **qBittorrent** | 192.168.1.49:8080 | admin | analgilasa |
| **NAS SSH** | 192.168.1.150 | admin | @Analgilasa$ |
| **Telegram Bot** | @SaraibaCLI_bot | - | 8607407126:AAGPIVzU4tSFU3OCa0KVis9EgUUpovyTIUE |

---

## 10. Tecnología Stack

| Componente | Versión | Función |
|------------|---------|---------|
| **Python** | 3.x | Script de automatización |
| **qBittorrent** | 5+ | Cliente de torrents |
| **Telegram API** | Bot API v6+ | Notificaciones |
| **NFS** | v4 | Almacenamiento en red |
| **systemd** | - | Orquestación de servicio |
| **Docker** | Latest | (Desactivado - n8n) |
| **n8n** | 2.8.4 | (Desactivado - no necesario) |

---

## 11. Modificaciones Futuras

### 11.1 Si quieres agregar...

**Cambiar intervalo (de 30s a otro):**
```bash
# Editar servicio
sudo nano /etc/systemd/system/torrent-mover.service

# Cambiar: sleep 30
# Por: sleep 60 (1 minuto) o sleep 300 (5 minutos)

# Recargar
sudo systemctl daemon-reload
sudo systemctl restart torrent-mover
```

**Cambiar destinos:**
```python
# Editar /home/jmaudisio/scripts/torrent_mover.py
SERIES_PATH = "/nueva/ruta/series"
MOVIES_PATH = "/nueva/ruta/peliculas"
```

**Nuevas rutas de búsqueda:**
```python
SEARCH_PATHS = [
    "/ruta/nueva/1",
    "/ruta/nueva/2",
    # ... añadir más
]
```

---

## 12. Resumen de Estado

```
✅ SISTEMA OPERACIONAL

Componentes activos:
  ✅ qBittorrent (192.168.1.49:8080)
  ✅ Servicio systemd torrent-mover
  ✅ Script Python (/home/jmaudisio/scripts/torrent_mover.py)
  ✅ Notificaciones Telegram
  ✅ NFS mounts (/mnt/series, /mnt/mkv)

Componentes desactivados:
  ❌ n8n (no necesario)

Último estado:
  - Servicio: RUNNING desde hace 2+ horas
  - Memoria: ~1GB
  - CPU: Mínimo (solo cuando ejecuta cada 30s)
  - Procesados: +5 torrents
  - Notificaciones: ✅ Funcionando
```

---

**Documentación v1.0**  
**Última actualización:** 29 de Julio 2026  
**Autor:** Sistema Automático  
**Estado:** ✅ Validado y operacional
