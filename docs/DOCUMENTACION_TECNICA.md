# n8n Telegram → qBittorrent Automation — Documentación Técnica

**Fecha:** 29 Julio 2026
**Estado:** ✅ Operacional
**Repo:** `polidisio/n8n-telegram-qbitorrent` (nota: typo `qbitorrent` en nombre del repo)

---

## Arquitectura del Sistema

```
Telegram ──→ @SaraibaCLI_bot ──→ n8n (polling 5s) ──→ qBittorrent ──→ NAS
                                    ↓
                              Telegram reply ✅
```

### Componentes

| Componente | Tecnología | Ubicación |
|---|---|---|
| Motor automatización | n8n 2.8.4 | Docker (Mac mini) |
| Runtime | Node.js 20-alpine | Dentro del contenedor n8n |
| Cliente torrents | qBittorrent 5+ | Mac mini `:8080` |
| Interfaz entrada | Telegram Bot API (polling) | `@SaraibaCLI_bot` |
| Almacenamiento | NFS mounts | `/mnt/series/` |

---

## Stack Tecnológico

| Componente | Versión | Notas |
|---|---|---|
| n8n | 2.8.4 | Motor de automatización |
| Node.js | 20-alpine | Runtime en Docker |
| Docker | Latest | Containerización |
| qBittorrent | 5+ | Puerto 8080, admin/analgilasa |
| Telegram Bot API | Polling (sin webhook) | getUpdates cada 5s |

---

## Workflow n8n

**Nombre:** "Telegram Poll → qBittorrent"
**Poll interval:** 5 segundos

**Nodos del workflow:**

1. **Poll Interval** — Schedule trigger cada 5s
2. **Get Telegram Updates** — HTTP POST a Telegram API (`getUpdates`)
3. **Check For Messages** — If: `result.length != 0`
4. **Process Torrent** — HTTP POST a qBittorrent (`/api/v2/torrents/add`)
5. **Send Reply** — HTTP POST a Telegram (`sendMessage`)

> **Nota:** El workflow ID puede cambiar tras un rebuild de n8n. Verificar con: `curl 'http://localhost:5678/api/v1/workflows?active=true'` + API key de n8n.

---

## Docker Setup

### docker-compose.yml

```yaml
services:
  n8n:
    build: .
    restart: unless-stopped
    ports:
      - '5678:5678'
    environment:
      - N8N_HOST=192.168.1.49
      - N8N_PORT=5678
      - N8N_PROTOCOL=http
      - N8N_SECURE_COOKIE=false
      - N8N_RUNNERS_MODE=internal
      - N8N_NODES_CODEEXECUTION_MODE=inline
      - NODE_FUNCTION_ALLOW_EXTERNAL=axios,form-data,querystring
      - NODE_FUNCTION_ALLOW_BUILTIN=*
    volumes:
      - ./data:/home/node/.n8n
```

### Dockerfile

```dockerfile
FROM node:20-alpine
RUN npm install -g n8n
EXPOSE 5678
CMD ["n8n"]
```

**Razón de Node.js 20 (no 24):** n8n 2.8.4 usa Axios 1.18.0 que tiene incompatibilidad con las propiedades read-only de Node.js v24.

### Ubicación en Servidor

| Archivo | Ruta en Mac mini |
|---|---|
| docker-compose.yml | `/home/jmaudisio/n8n/` |
| Dockerfile | `/home/jmaudisio/n8n/` |
| Volumen datos n8n | `/home/jmaudisio/n8n/data/` |

---

## Configuración de Credenciales

### ⚠️ IMPORTANTE

**No incluir credenciales reales en el repositorio.** Guardar localmente en el servidor.

| Servicio | Parámetro | Fuente |
|---|---|---|
| Bot Telegram | Token | Configurar localmente |
| qBittorrent | admin/analgilasa | Credenciales locales |
| n8n | API key | Generado al arrancar, ver en logs |

### qBittorrent

- **Host:** `192.168.1.49:8080`
- **Usuario:** `admin`
- **Contraseña:** `analgilasa`
- **Ruta de descargas:** `/mnt/series`
- **Carpeta temporal:** `/downloads/incomplete/` (desactivar con `temp_path_enabled: false`)

---

## Problemas Resueltos

### 1. Error: InternalTaskRunnerDisconnectAnalyzer
**Causa:** Node.js v24 + Axios 1.18.0 incompatibilidad
**Solución:**
- Cambiar a `node:20-alpine` en Dockerfile
- Añadir `N8N_NODES_CODEEXECUTION_MODE=inline` en environment

### 2. Webhook Telegram error
**Causa:** Nodo Telegram antiguo intentaba registrar webhook que no existía
**Solución:** Usar polling (`getUpdates`) en lugar de webhook

### 3. Nodo Code fallando
**Causa:** Task runner no podía ejecutar código JavaScript complejo
**Solución:** Eliminar nodos Code — usar solo HTTP Request nativos de n8n

### 4. Archivos en `incomplete/` aunque torrent está al 100%
**Causa:** `temp_path_enabled: true` en qBittorrent — mueve archivo a `incomplete/` durante descarga pero no lo mueve a destino final
**Solución:** Desactivar `temp_path` para que vaya directo a `save_path`

### 5. Workflow ID cambia tras rebuild
**Causa:** La base de datos SQLite se reinicia
**Solución:** Verificar ID activo con API tras cada rebuild

---

## Comandos Útiles

```bash
# Reiniciar n8n
cd /home/jmaudisio/n8n
docker-compose restart n8n

# Ver logs n8n
docker logs n8n_n8n_1 -f

# Reconstruir (tras cambios en Dockerfile)
cd /home/jmaudisio/n8n
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Verificar health n8n
curl http://localhost:5678/health

# Ver estado qBittorrent
curl -s -b /tmp/qb_sid 'http://localhost:8080/api/v2/torrents/info?limit=5'

# Acceder a base SQLite n8n
sqlite3 /home/jmaudisio/n8n/data/database.sqlite
```

---

## Monitoreo

1. **n8n UI:** http://192.168.1.49:5678 → Workflow "Telegram Poll → qBittorrent" → pestaña Executions
2. **qBittorrent UI:** http://192.168.1.49:8080 → admin/analgilasa
3. **Telegram:** Envía un magnet al bot → respuesta en ~10s

---

## Historial de Cambios

| Fecha | Cambio |
|---|---|
| 2026-07-29 | Rebuild n8n con Node.js v20 — soluciona task runner crash |
| 2026-07-29 | Workflow重建 tras rebuild (ID puede cambiar) |
| 2026-07-29 | `temp_path_enabled: false` — descarga directo a save_path |
| 2026-07-29 | Polling en lugar de webhook Telegram |
| 2026-07-29 | Eliminación de nodos Code — solo HTTP Request nativos |

---

*Documentación generada el 29 Julio 2026. No exponer credenciales reales en el repositorio.*
