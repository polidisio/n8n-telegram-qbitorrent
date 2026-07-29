#!/bin/bash
echo "🚀 Setting up n8n Telegram → qBittorrent automation"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Start Docker and try again."
    exit 1
fi

# Build and start
echo "📦 Building and starting services..."
docker-compose up -d

# Wait for n8n to start
echo "⏳ Waiting for n8n to start..."
sleep 10

echo "✅ Setup complete!"
echo "📱 Access n8n at: http://192.168.1.49:5678"
