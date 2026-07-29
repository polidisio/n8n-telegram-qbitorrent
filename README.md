# n8n Telegram → qBittorrent Automation

A complete Docker setup for automating torrent uploads from Telegram to qBittorrent using n8n.

## Quick Start

### Prerequisites
- Docker & Docker Compose
- qBittorrent running on port 8080 (credentials: admin/analgilasa)
- Telegram bot token

### Installation

1. Clone this repository:
```bash
git clone https://github.com/YOUR-USERNAME/n8n-telegram-qbittorrent.git
cd n8n-telegram-qbittorrent
```

2. Start the services:
```bash
docker-compose up -d
```

3. Access n8n:
```
http://192.168.1.49:5678
```

## Architecture

```
Telegram Bot
    ↓
Poll Telegram Updates (every 5 seconds)
    ↓
Check for new messages
    ↓
Add to qBittorrent
    ↓
Send confirmation to Telegram
    ↓
Download starts in qBittorrent
```

## Configuration

Edit `docker-compose.yml` to customize:
- `N8N_HOST`: Your server IP (default: 192.168.1.49)
- `N8N_PORT`: n8n port (default: 5678)
- Environment variables for qBittorrent credentials

## Workflow Details

The n8n workflow consists of:

1. **Poll Interval** - Schedule trigger (5 second intervals)
2. **Get Telegram Updates** - HTTP request to Telegram API
3. **Check For Messages** - Conditional check for new messages
4. **Process Torrent** - Add torrent to qBittorrent
5. **Send Reply** - Confirmation message to Telegram

## Files

- `docker-compose.yml` - Service definitions
- `Dockerfile` - n8n image with Node.js v20
- `docs/setup.md` - Detailed setup documentation
- `docs/troubleshooting.md` - Common issues and fixes

## Usage

### From Telegram

1. Send a torrent file or magnet link to your bot
2. Bot confirms: ✅ Torrent added
3. Check qBittorrent - download starts in `/mnt/series`

### Management Commands

```bash
# View logs
docker logs n8n_n8n_1 -f

# Restart n8n
docker-compose restart n8n

# Stop all services
docker-compose down

# Rebuild (for code changes)
docker-compose build --no-cache
```

## Troubleshooting

**Webhook errors in logs?**
```bash
curl https://api.telegram.org/bot{TOKEN}/deleteWebhook
```

**n8n won't start?**
- Check: `docker ps`
- Restart: `docker-compose restart n8n`
- Logs: `docker logs n8n_n8n_1`

**Torrents not appearing?**
- Verify qBittorrent is accessible
- Check `/mnt/series` exists and has proper permissions
- Verify credentials: admin/analgilasa

## Tech Stack

- **n8n**: 2.8.4
- **Node.js**: 20-alpine
- **Docker**: Latest
- **qBittorrent**: 5+

## Security Notes

⚠️ **IMPORTANT:** Never commit:
- `data/database.sqlite` (contains workflow data)
- Bot tokens or API keys
- Database files
- Environment-specific credentials

Use `.gitignore` to exclude these files.

## Support

For issues or questions, check the troubleshooting section in `docs/setup.md`.

## License

MIT
