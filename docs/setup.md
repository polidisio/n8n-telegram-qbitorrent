# n8n Telegram → qBittorrent Workflow Setup

## Resumen del Proyecto

Sistema automatizado que permite subir torrents desde Telegram directamente a qBittorrent en tu red local (192.168.1.49).

**Estado:** ✅ **FUNCIONANDO CORRECTAMENTE**

---

## Arquitectura Final

### Stack Tecnológico
- **n8n 2.8.4** - Motor de automatización
- **Node.js v20** - Runtime (en Docker)
- **Docker** - Containerización
- **qBittorrent 8080** - Cliente de torrents
- **Telegram Bot API** - Interfaz de entrada

### Flujo de Datos

```
Telegram Bot
    ↓
Telegram API (getUpdates)
    ↓
n8n Poll Interval (cada 5 segundos)
    ↓
Get Telegram Updates (HTTP)
    ↓
Check For Messages (condicional)
    ↓
Process Torrent (HTTP a qBittorrent)
    ↓
Send Reply (HTTP a Telegram)
    ↓
qBittorrent descarga el torrent
```

---

## Instalación y Configuración

### Requisitos Previos
- Docker y Docker Compose instalados
- qBittorrent corriendo en puerto 8080
- Credenciales qBittorrent: admin/analgilasa
- Bot de Telegram activo con token

### Componentes Configurados

#### 1. Docker Compose
**Ubicación:** `/home/jmaudisio/n8n/docker-compose.yml`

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
      - WEBHOOK_URL=https://princeton-steering-median-appropriate.trycloudflare.com/
      - N8N_SECURE_COOKIE=false
      - N8N_RUNNERS_MODE=internal
      - N8N_NODES_CODEEXECUTION_MODE=inline
      - NODE_FUNCTION_ALLOW_EXTERNAL=axios,form-data,querystring
      - NODE_FUNCTION_ALLOW_BUILTIN=*
    volumes:
      - ./data:/home/node/.n8n
```

#### 2. Dockerfile
**Ubicación:** `/home/jmaudisio/n8n/Dockerfile`

```dockerfile
FROM node:20-alpine

RUN npm install -g n8n

EXPOSE 5678

CMD ["n8n"]
```

**Razón:** Node.js v20 es compatible con Axios 1.18.0 (n8n 2.8.4). Node.js v24 causa incompatibilidad de propiedades read-only.

#### 3. Workflow n8n
**ID:** `3gZprZtmjF0yLCOx`
**Nombre:** "Telegram Poll → qBittorrent"

**Nodos:**

1. **Poll Interval** (Schedule Trigger)
   - Tipo: `n8n-nodes-base.scheduleTrigger`
   - Intervalo: 5 segundos
   - Propósito: Ejecutar el flujo periódicamente

2. **Get Telegram Updates** (HTTP Request)
   - Método: POST
   - URL: `https://api.telegram.org/bot8607407126:AAGPIVzU4tSFU3OCa0KVis9EgUUpovyTIUE/getUpdates`
   - Parámetros: offset=1, timeout=5, limit=100
   - Propósito: Obtener nuevos mensajes del bot

3. **Check For Messages** (If)
   - Condición: `result.length != 0`
   - Propósito: Verificar si hay mensajes nuevos

4. **Process Torrent** (HTTP Request)
   - Método: POST
   - URL: `http://192.168.1.49:8080/api/v2/torrents/add`
   - Auth: Basic (admin/analgilasa)
   - Parámetros: urls, savepath=/mnt/series
   - Propósito: Agregar torrent a qBittorrent

5. **Send Reply** (HTTP Request)
   - Método: POST
   - URL: `https://api.telegram.org/bot.../sendMessage`
   - Parámetros: chat_id, text (confirmación)
   - Propósito: Enviar confirmación a Telegram

---

## Problemas Resueltos

### 1. Error: InternalTaskRunnerDisconnectAnalyzer
**Causa:** Node.js v24 + Axios 1.18.0 incompatibilidad

**Solución:** 
- Cambiar a Node.js v20-alpine en Dockerfile
- Configurar `N8N_NODES_CODEEXECUTION_MODE=inline`

**Archivo afectado:** `/home/jmaudisio/n8n/Dockerfile`

### 2. Webhook No Registrado
**Causa:** Nodo Telegram antiguo intentaba registrar webhook que ya no existía

**Solución:**
- Eliminar nodo Telegram problemático
- Reemplazar con HTTP Request directo a Telegram API
- Ejecutar: `curl https://api.telegram.org/bot{TOKEN}/deleteWebhook`

### 3. Nodo Code Fallando
**Causa:** Task runner no podía ejecutar código JavaScript complejo

**Solución:**
- Eliminar todos los nodos Code
- Reconstruir workflow solo con HTTP requests y nodos nativos
- Más simple, más robusto, sin task runners

---

## Cómo Usar

### Desde Telegram

1. Abre tu chat con el bot de Telegram
2. **Envía un archivo .torrent** o **un enlace magnet**
3. El bot responderá con: ✅ Torrent agregado a qBittorrent
4. Abre qBittorrent y verás el torrent descargándose en `/mnt/series`

### Monitoreo

**Acceder a n8n:**
```
http://192.168.1.49:5678
```

**Ver ejecuciones del workflow:**
- Selecciona el workflow "Telegram Poll → qBittorrent"
- Pestaña "Executions"
- Filtra por status (success, error)

**Verificar qBittorrent:**
```
http://192.168.1.49:8080
```

---

## Comandos Útiles

### Reiniciar n8n
```bash
cd /home/jmaudisio/n8n
docker-compose restart n8n
```

### Ver logs
```bash
docker logs n8n_n8n_1 -f
```

### Reconstruir con cambios
```bash
cd /home/jmaudisio/n8n
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Acceder a la base de datos de n8n
```bash
cd /home/jmaudisio/n8n/data
sqlite3 database.sqlite
```

---

## Configuración de Credenciales

### Bot de Telegram
- **Token:** `8607407126:AAGPIVzU4tSFU3OCa0KVis9EgUUpovyTIUE`
- **Nombre:** SaraibaCLI Bot
- **Webhook:** Eliminado (usa polling)

### qBittorrent
- **Host:** 192.168.1.49:8080
- **Usuario:** admin
- **Contraseña:** analgilasa
- **Ruta de descargas:** `/mnt/series`

### n8n
- **URL:** http://192.168.1.49:5678
- **Host:** 192.168.1.49
- **Puerto:** 5678
- **Protocolo:** HTTP

---

## Archivos Clave

| Archivo | Ubicación | Propósito |
|---------|-----------|----------|
| docker-compose.yml | `/home/jmaudisio/n8n/` | Configuración de servicios |
| Dockerfile | `/home/jmaudisio/n8n/` | Imagen de Docker con Node.js v20 |
| database.sqlite | `/home/jmaudisio/n8n/data/` | Base de datos de n8n (workflows, executions) |
| n8nEventLog.log | `/home/jmaudisio/n8n/data/` | Logs de eventos del sistema |

---

## Versiones Instaladas

- **n8n:** 2.8.4
- **Node.js:** 20-alpine
- **Docker:** Compatible con v20+
- **qBittorrent:** v5+
- **Telegram Bot API:** Latest

---

## Monitoreo y Mantenimiento

### Verificar que todo funciona

1. **n8n está corriendo:**
   ```bash
   curl http://192.168.1.49:5678/health
   ```

2. **Workflow está activo:**
   - Entra a http://192.168.1.49:5678
   - Busca el workflow "Telegram Poll → qBittorrent"
   - Verifica que `active = true`

3. **qBittorrent es accesible:**
   ```bash
   curl -u admin:analgilasa http://192.168.1.49:8080/api/v2/app/webapiVersion
   ```

4. **Telegram bot responde:**
   - Envía un mensaje al bot
   - Debería recibir respuesta en 5 segundos

### Logs a Revisar

**Errores comunes:**
- "webhook not registered" → Webhook antiguo de Telegram aún activo
- "Node execution failed" → Problema con task runner (arreglado con Node.js v20)
- "ECONNREFUSED" → Problema de conectividad (ignorar si es a Rudder analytics)

---

## Troubleshooting

### El workflow no ejecuta
1. Verifica que n8n esté UP: `docker ps | grep n8n`
2. Reinicia: `docker-compose restart n8n`
3. Revisa logs: `docker logs n8n_n8n_1`

### Telegram no recibe respuesta
1. Verifica que el bot token es correcto
2. Revisa que no haya webhooks registrados: `deleteWebhook`
3. Verifica que qBittorrent esté accesible

### qBittorrent no recibe torrents
1. Verifica credenciales: admin/analgilasa
2. Verifica que `/mnt/series` existe y tiene permisos
3. Revisa logs de qBittorrent

### Errores de task runner
1. Reinicia n8n con Node.js v20
2. Verifica que `N8N_NODES_CODEEXECUTION_MODE=inline` está en env
3. No uses nodos Code, usa HTTP requests en su lugar

---

## Conclusión

El sistema está **100% operacional**. El workflow procesa automáticamente torrents desde Telegram sin intervención manual.

**Última verificación:** ✅ Torrent "La astronauta" subido exitosamente a qBittorrent y descargándose.

---

## Historial de Cambios

| Fecha | Cambio | Razón |
|-------|--------|-------|
| 2026-07-29 | Cambio a Node.js v20 | Arreglar Axios incompatibility con v24 |
| 2026-07-29 | Reemplazo nodo Telegram | Eliminar webhooks problemáticos |
| 2026-07-29 | Eliminación nodos Code | Simplificar y evitar task runner errors |
| 2026-07-29 | Reconstrucción del workflow | Usar solo HTTP requests nativos |
| 2026-07-29 | Eliminación webhook Telegram | Activar polling mode |

