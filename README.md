# Telegram → qBittorrent → NAS Automation

Automated system for downloading torrents from Telegram and organizing them on a NAS storage.

## Quick Start

### Prerequisites
- Docker & Docker Compose
- qBittorrent (port 8080)
- NAS storage (NFS)
- Telegram bot (configured locally)

### Installation

1. Clone this repository:
```bash
git clone https://github.com/polidisio/n8n-telegram-qbitorrent.git
cd n8n-telegram-qbitorrent
```

2. Start the services:
```bash
docker-compose up -d
```

3. Access qBittorrent:
```
http://192.168.1.49:8080
```

## Architecture

```
Telegram Bot
    ↓
User sends torrent/magnet link
    ↓
qBittorrent receives and downloads
    ↓
Torrent completes
    ↓
Systemd service detects completion
    ↓
Organize by type (Series/Movies)
    ↓
Copy to NAS storage
    ↓
Send confirmation to Telegram
```

## How It Works

The system runs a systemd service that:

1. Monitors qBittorrent every 30 seconds
2. Detects completed torrents
3. Categorizes content (series vs movies)
4. Copies to appropriate NAS folders
5. Sends Telegram confirmation
6. Logs processed items to prevent duplicates

## Files

- `docker-compose.yml` - Service definitions
- `Dockerfile` - qBittorrent image
- `docs/DOCUMENTACION_TECNICA.md` - Complete technical documentation
- `.gitignore` - Excludes sensitive data

## Usage

### From Telegram

1. Send a torrent file or magnet link to your bot
2. qBittorrent receives and starts downloading
3. When complete, system automatically organizes content
4. Bot confirms with ✅ message
5. Access files on NAS storage

### Management Commands

```bash
# View service status
sudo systemctl status torrent-mover

# View recent logs
sudo journalctl -u torrent-mover -f

# Restart service
sudo systemctl restart torrent-mover

# Stop all services
docker-compose down
```

## Configuration

Edit `docker-compose.yml` for your environment:
- Ports and IP addresses
- Volume mount points
- Environment variables

Store sensitive credentials in `.env` or local environment variables.

## Troubleshooting

**Service not running?**
- Check: `sudo systemctl status torrent-mover`
- Logs: `sudo journalctl -u torrent-mover -n 50`
- Restart: `sudo systemctl restart torrent-mover`

**Torrents not appearing?**
- Verify qBittorrent is accessible
- Check NAS mounts: `df -h | grep -E "series|mkv"`
- Check permissions: `ls -la /mnt/series /mnt/mkv`

**NFS not mounted?**
- Remount: `sudo mount -t nfs 192.168.1.150:/volume1/SERIES /mnt/series`
- Check fstab for persistent config

## Tech Stack

- **Python**: 3.x (automation script)
- **qBittorrent**: 5+
- **systemd**: Service orchestration
- **Docker**: Container runtime
- **NFS**: Network storage

## Security Notes

⚠️ **IMPORTANT:** Never commit:
- Credentials or API keys
- Bot tokens
- Database files
- Configuration with sensitive data

Use `.gitignore` to exclude these files. Store credentials locally or in environment variables.

## Documentation

For complete technical documentation, see `docs/DOCUMENTACION_TECNICA.md`:
- Architecture details
- Service configuration
- Network setup
- Monitoring and maintenance
- Troubleshooting guide

## License

MIT
