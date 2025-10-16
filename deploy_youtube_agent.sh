#!/bin/bash
#
# Deploy YouTube Automation Agent to Hostinger VPS
#

set -e

echo "=================================================="
echo "YouTube Automation Agent - Deployment Script"
echo "=================================================="

# Configuration
VPS_HOST="${VPS_HOST:-31.97.145.136}"
VPS_USER="${VPS_USER:-root}"
VPS_PASSWORD="${VPS_PASSWORD:-Kidessa231.@#}"
DEPLOY_DIR="/root/youtube_agent"

echo ""
echo "📦 Deploying to: $VPS_USER@$VPS_HOST:$DEPLOY_DIR"
echo ""

# Create deployment directory on VPS
echo "1️⃣  Creating deployment directory..."
sshpass -p "$VPS_PASSWORD" ssh -o StrictHostKeyChecking=no $VPS_USER@$VPS_HOST "mkdir -p $DEPLOY_DIR"

# Upload agent files
echo "2️⃣  Uploading agent files..."
sshpass -p "$VPS_PASSWORD" scp -o StrictHostKeyChecking=no \
    youtube_automation_agent.py \
    youtube_agent_requirements.txt \
    $VPS_USER@$VPS_HOST:$DEPLOY_DIR/

# Install dependencies
echo "3️⃣  Installing Python dependencies..."
sshpass -p "$VPS_PASSWORD" ssh -o StrictHostKeyChecking=no $VPS_USER@$VPS_HOST << 'EOF'
cd /root/youtube_agent
python3 -m pip install --upgrade pip
python3 -m pip install -r youtube_agent_requirements.txt
EOF

# Create systemd service
echo "4️⃣  Creating systemd service..."
sshpass -p "$VPS_PASSWORD" ssh -o StrictHostKeyChecking=no $VPS_USER@$VPS_HOST << 'EOF'
cat > /etc/systemd/system/youtube-agent.service << 'SERVICE'
[Unit]
Description=YouTube Channel Automation Agent
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/youtube_agent
ExecStart=/usr/bin/python3 /root/youtube_agent/youtube_automation_agent.py
Restart=on-failure
RestartSec=10
StandardOutput=append:/root/youtube_agent/youtube_agent.log
StandardError=append:/root/youtube_agent/youtube_agent_error.log

[Install]
WantedBy=multi-user.target
SERVICE

systemctl daemon-reload
systemctl enable youtube-agent.service
EOF

echo ""
echo "✅ Deployment complete!"
echo ""
echo "📝 Next steps:"
echo ""
echo "1. Set up Google Cloud Project:"
echo "   • Go to: https://console.cloud.google.com/"
echo "   • Create a new project"
echo "   • Enable YouTube Data API v3"
echo "   • Create OAuth 2.0 credentials (Desktop app)"
echo "   • Download client_secrets.json"
echo ""
echo "2. Upload client_secrets.json to VPS:"
echo "   sshpass -p '$VPS_PASSWORD' scp client_secrets.json $VPS_USER@$VPS_HOST:$DEPLOY_DIR/"
echo ""
echo "3. Run initial authentication:"
echo "   ssh $VPS_USER@$VPS_HOST"
echo "   cd $DEPLOY_DIR"
echo "   python3 youtube_automation_agent.py"
echo ""
echo "4. Start the service:"
echo "   systemctl start youtube-agent"
echo "   systemctl status youtube-agent"
echo ""
echo "5. View logs:"
echo "   tail -f $DEPLOY_DIR/youtube_agent.log"
echo ""
echo "=================================================="

