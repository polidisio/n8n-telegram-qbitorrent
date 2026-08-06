# Arquitectura del Sistema

## 📊 Diagrama General

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          TORRENT AUTOMATION SYSTEM                      │
└─────────────────────────────────────────────────────────────────────────┘

┌──────────────────┐
│   TELEGRAM BOT   │  Usuario envía enlace
│  @torrents_bot   │
└────────┬─────────┘
         │
         ▼ (API/getUpdates)
┌──────────────────────────────────────────────┐
│    telegram_qbittorrent.py (Loop 5s)         │
│  - Recibe mensajes                           │
│  - Parsea URLs                               │
│  - Autentica en qBittorrent                  │
│  - Agrega torrents                           │
└──────────────┬───────────────────────────────┘
               │
               ▼ (HTTP API port 8989)
         ┌──────────────────┐
         │  qBittorrent-nox │
         │  (Descargador)   │
         └────────┬─────────┘
                  │
      ┌───────────┴───────────┐
      │                       │
      ▼ (Monitor loop)        ▼ (Downloads)
 ┌──────────────────┐    ┌──────────────┐
 │ torrent_mover.py │    │  /mnt/       │
 │  (systemd)       │    │  incomplete/ │
 │ - Detecta        │    └──────────────┘
 │   completados    │
 │ - Clasifica      │
 │ - Copia a NAS    │
 └────────┬─────────┘
          │
          ▼
 ┌──────────────────────┐
 │        NAS           │
 │  /mnt/series/        │  📺 Series
 │  /mnt/mkv/           │  🎬 Películas
 └──────────────────────┘
```

---

## 🔄 Flujo Detallado de Mensajes

### Fase 1: Usuario Envía Torrent

```
1. Usuario abre Telegram Bot
   └─> /add https://example.com/torrent.torrent
       │
       ▼
2. Telegram API recibe mensaje
   └─> POST /getUpdates
       │
       ▼
3. telegram_qbittorrent.py detecta
   └─> Parsea URL
   └─> Valida formato
   └─> Prepara request
       │
       ▼
4. Autentica en qBittorrent
   └─> POST /api/v2/auth/login
   └─> Headers: Cookie con sesión
       │
       ▼
5. Agrega torrent
   └─> POST /api/v2/torrents/add
   └─> Parámetros: urls, savepath, category
       │
       ▼
6. qBittorrent inicia descarga
   └─> Descarga desde peers
   └─> Almacena en /mnt/incomplete/
```

### Fase 2: Monitoreo de Descargas

```
1. torrent_mover.py inicia (cada 30s)
   └─> Carga .env
   └─> Conecta a qBittorrent
       │
       ▼
2. Obtiene torrents completados
   └─> GET /api/v2/torrents/info?filter=completed
   └─> Parsea respuesta JSON
       │
       ▼
3. Para cada torrent completado
   ├─> Verifica si ya procesado
   ├─> Clasifica (serie/película)
   ├─> Determina destino (/mnt/series o /mnt/mkv)
   │
   ▼
4. Copia archivo
   └─> shutil.copy2 o shutil.copytree
   └─> Preserva permisos y metadata
       │
       ▼
5. Registra en log
   ├─> ~/.torrent_mover_log.json
   ├─> ~/.torrent_mover_logs/YYYYMMDD.log
       │
       ▼
6. Notifica por Telegram
   └─> POST /api/telegram.org/bot.../sendMessage
   └─> Mensaje: ✅ Serie/Película descargada
```

---

## 🏛️ Componentes Críticos

### 1. telegram_qbittorrent.py

**Ubicación**: `/home/jmaudisio/bin/telegram_qbittorrent.py`  
**Función**: Bridge entre Telegram y qBittorrent  
**Ejecución**: Permanente (while loop)  
**Frecuencia**: Verifica cada 5 segundos

**Responsabilidades**:
- Polling de API Telegram
- Parsing de mensajes
- Validación de URLs
- Autenticación en qBittorrent
- Manejo de sesiones
- Logging

### 2. torrent_mover.py

**Ubicación**: `/home/jmaudisio/n8n-telegram-qbitorrent/scripts/torrent_mover.py`  
**Función**: Monitor y organizador de descargas  
**Ejecución**: systemd service  
**Frecuencia**: Cada 30 segundos

**Responsabilidades**:
- Detección de torrents completados
- Clasificación (serie/película)
- Copia a destinos
- Logging de acciones
- Notificaciones Telegram

### 3. qBittorrent-nox

**Ubicación**: `/usr/bin/qbittorrent-nox`  
**Función**: Gestor de torrents  
**Puerto**: 8989  
**Usuario**: admin  
**Rutas**:
- Descargas: `/mnt/incomplete/`
- Config: `~/.config/qBittorrent/`

---

## 🔐 Flujo de Autenticación

### qBittorrent Authentication

```
1. Cliente envía credenciales
   POST /api/v2/auth/login
   └─> username=admin
   └─> password=analgilasa

2. qBittorrent valida
   └─> Compara hash de contraseña
   └─> Genera Cookie de sesión

3. Cliente recibe Cookie
   └─> Cookie: SID=xxxxx

4. Solicitudes posteriores
   POST /api/v2/torrents/add
   └─> Cookie: SID=xxxxx
   └─> (validación implícita)

5. Expiración
   └─> Después de 3600s sin actividad
   └─> Requiere re-autenticar
```

---

## 📊 Estructura de Datos

### Estado de Torrent

```json
{
  "hash": "abc123def456",
  "name": "Serie.S01E01.720p.mkv",
  "state": "uploading",
  "progress": 1.0,
  "category": "series",
  "added_on": 1691366400,
  "completion_on": 1691390400,
  "size": 1234567890
}
```

### Log de Procesamiento

```json
{
  "hash": "abc123def456",
  "name": "Serie.S01E01.720p.mkv",
  "type": "serie",
  "timestamp": "2026-08-06T21:34:01",
  "dest": "/mnt/series/Serie.S01E01.720p.mkv",
  "status": "success"
}
```

---

## ⚠️ Puntos de Fallo Críticos

| Punto | Síntoma | Causa | Solución |
|------|---------|-------|----------|
| qBittorrent timeout | "Connection refused" | Puerto incorrecto | Verificar puerto 8989 |
| Auth fallida | "no_session" | Credenciales inválidas | Actualizar .env |
| NAS no montado | "Permission denied" | NAS desconectado | Remontar NAS |
| Disk lleno | "No space left" | Insufficient storage | Liberar espacio |
| Session expirada | Falla aleatoria | Timeout de sesión | Reintentar automático |

---

## 🔄 Ciclos de Reintentos

### Reintentos Automáticos

```
Fallo en autenticación
  ↓ (espera 10s)
Reintento 1
  ↓ (espera 20s)
Reintento 2
  ↓ (espera 30s)
Reintento 3
  ↓ (espera 60s)
Fallo final → Log error
```

---

## 🚀 Performance

### Métricas Esperadas

- **Latencia Telegram→qBittorrent**: < 2 segundos
- **Detección de completado**: < 30 segundos
- **Copia a NAS**: Depende del tamaño (LAN típica: 1GB/min)
- **Uso de memoria**: ~50-100MB
- **CPU**: < 5% en reposo

---

## 📈 Escalabilidad Futura

### Para Múltiples Usuarios

1. **Base de datos**: SQLite → PostgreSQL
2. **Sesiones**: Per-usuario en lugar de global
3. **Categorías**: Por usuario en qBittorrent
4. **Notificaciones**: Sistema de colas (Redis)

---

Versión: 1.0.0 | Última actualización: Agosto 2026
