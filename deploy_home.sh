#!/bin/bash
#
# Deploy YouTube Automation Agent to Home Machine
#

set -e

echo "=================================================="
echo "YouTube Automation Agent - Home Deployment"
echo "=================================================="

# Configuration
HOME_HOST="${HOME_HOST:-192.168.0.95}"
HOME_USER="${HOME_USER:-mikee}"
DEPLOY_DIR="/home/${HOME_USER}/youtube_agent"
SERVICE_NAME="youtube-agent"

# SSH options
SSH_OPTS="-o StrictHostKeyChecking=accept-new -o ConnectTimeout=10"
[ -n "$SSH_KEY" ] && SSH_OPTS="$SSH_OPTS -i $SSH_KEY"

# SSH helper: key-based auth first, password fallback
run_ssh() {
    if ssh -o BatchMode=yes $SSH_OPTS "${HOME_USER}@${HOME_HOST}" "true" 2>/dev/null; then
        ssh $SSH_OPTS "${HOME_USER}@${HOME_HOST}" "$1"
    elif [ -n "$SSH_PASSWORD" ]; then
        SSHPASS="$SSH_PASSWORD" sshpass -e ssh $SSH_OPTS "${HOME_USER}@${HOME_HOST}" "$1"
    else
        echo "ERROR: SSH key auth failed and no SSH_PASSWORD set."
        echo "Set up key auth: ssh-copy-id ${HOME_USER}@${HOME_HOST}"
        echo "Or set: export SSH_PASSWORD='your-password'"
        exit 1
    fi
}

run_scp() {
    if ssh -o BatchMode=yes $SSH_OPTS "${HOME_USER}@${HOME_HOST}" "true" 2>/dev/null; then
        scp $SSH_OPTS "$@"
    elif [ -n "$SSH_PASSWORD" ]; then
        SSHPASS="$SSH_PASSWORD" sshpass -e scp $SSH_OPTS "$@"
    else
        echo "ERROR: SSH key auth failed and no SSH_PASSWORD set."
        exit 1
    fi
}

echo ""
echo "Deploying to: ${HOME_USER}@${HOME_HOST}:${DEPLOY_DIR}"
echo ""

# Step 1: Create deployment directory
echo "1. Creating deployment directory..."
run_ssh "mkdir -p ${DEPLOY_DIR}"

# Step 2: Upload agent files
echo "2. Uploading agent files..."
run_scp youtube_automation_agent.py youtube_agent_requirements.txt "${HOME_USER}@${HOME_HOST}:${DEPLOY_DIR}/"

# Step 3: Create virtualenv and install dependencies
echo "3. Installing Python dependencies in virtualenv..."
run_ssh "cd ${DEPLOY_DIR} && python3 -m venv venv && ./venv/bin/pip install --upgrade pip && ./venv/bin/pip install -r youtube_agent_requirements.txt"

# Step 4: Create systemd service
echo "4. Creating systemd service..."
run_ssh "sudo tee /etc/systemd/system/${SERVICE_NAME}.service > /dev/null << 'SERVICE'
[Unit]
Description=YouTube Channel Automation Agent
After=network.target

[Service]
Type=simple
User=${HOME_USER}
Group=${HOME_USER}
WorkingDirectory=${DEPLOY_DIR}
ExecStart=${DEPLOY_DIR}/venv/bin/python3 ${DEPLOY_DIR}/youtube_automation_agent.py
Restart=on-failure
RestartSec=10
StandardOutput=append:${DEPLOY_DIR}/youtube_agent.log
StandardError=append:${DEPLOY_DIR}/youtube_agent_error.log

[Install]
WantedBy=multi-user.target
SERVICE
sudo systemctl daemon-reload
sudo systemctl enable ${SERVICE_NAME}.service"

echo ""
echo "Deployment complete!"
echo ""
echo "Next steps:"
echo ""
echo "1. Upload client_secrets.json:"
echo "   ./manage_home.sh upload-creds /path/to/client_secrets.json"
echo ""
echo "2. SSH in for initial authentication:"
echo "   ./manage_home.sh ssh"
echo "   cd ${DEPLOY_DIR}"
echo "   ./venv/bin/python3 youtube_automation_agent.py"
echo ""
echo "3. Start the service:"
echo "   ./manage_home.sh start"
echo ""
echo "4. View logs:"
echo "   ./manage_home.sh logs"
echo ""
echo "=================================================="
