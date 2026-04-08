#!/bin/bash
#
# Manage YouTube Automation Agent on Home Machine
#

set -e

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

# Interactive SSH (needs -t for PTY)
run_ssh_interactive() {
    if ssh -o BatchMode=yes $SSH_OPTS "${HOME_USER}@${HOME_HOST}" "true" 2>/dev/null; then
        ssh -t $SSH_OPTS "${HOME_USER}@${HOME_HOST}" "$@"
    elif [ -n "$SSH_PASSWORD" ]; then
        SSHPASS="$SSH_PASSWORD" sshpass -e ssh -t $SSH_OPTS "${HOME_USER}@${HOME_HOST}" "$@"
    else
        echo "ERROR: SSH key auth failed and no SSH_PASSWORD set."
        echo "Set up key auth: ssh-copy-id ${HOME_USER}@${HOME_HOST}"
        exit 1
    fi
}

CMD="${1:-help}"

case "$CMD" in
    ssh)
        exec ssh $SSH_OPTS "${HOME_USER}@${HOME_HOST}"
        ;;

    start)
        run_ssh_interactive "sudo systemctl start ${SERVICE_NAME}"
        echo "Service started. Checking status..."
        run_ssh "sudo systemctl status ${SERVICE_NAME} --no-pager -l" || true
        ;;

    stop)
        run_ssh_interactive "sudo systemctl stop ${SERVICE_NAME}"
        echo "Service stopped."
        ;;

    restart)
        run_ssh_interactive "sudo systemctl restart ${SERVICE_NAME}"
        echo "Service restarted. Checking status..."
        run_ssh "sudo systemctl status ${SERVICE_NAME} --no-pager -l" || true
        ;;

    status)
        run_ssh "sudo systemctl status ${SERVICE_NAME} --no-pager -l" || true
        echo ""
        echo "--- Recent logs ---"
        run_ssh "tail -5 ${DEPLOY_DIR}/youtube_agent.log 2>/dev/null" || echo "(no logs yet)"
        ;;

    logs)
        run_ssh_interactive "tail -f ${DEPLOY_DIR}/youtube_agent.log"
        ;;

    errors)
        run_ssh_interactive "tail -f ${DEPLOY_DIR}/youtube_agent_error.log"
        ;;

    upload-creds)
        CREDS_FILE="${2:-client_secrets.json}"
        if [ ! -f "$CREDS_FILE" ]; then
            echo "ERROR: File not found: $CREDS_FILE"
            echo "Usage: ./manage_home.sh upload-creds [path/to/client_secrets.json]"
            exit 1
        fi
        run_scp "$CREDS_FILE" "${HOME_USER}@${HOME_HOST}:${DEPLOY_DIR}/client_secrets.json"
        echo "Credentials uploaded to ${DEPLOY_DIR}/client_secrets.json"
        ;;

    deploy)
        echo "Re-uploading agent files..."
        run_scp youtube_automation_agent.py youtube_agent_requirements.txt "${HOME_USER}@${HOME_HOST}:${DEPLOY_DIR}/"
        echo "Installing dependencies..."
        run_ssh "cd ${DEPLOY_DIR} && ./venv/bin/pip install -r youtube_agent_requirements.txt"
        echo "Done. Run './manage_home.sh restart' to apply changes."
        ;;

    help|*)
        echo "Usage: ./manage_home.sh <command>"
        echo ""
        echo "Commands:"
        echo "  ssh              Open SSH session to home machine"
        echo "  start            Start the YouTube agent service"
        echo "  stop             Stop the YouTube agent service"
        echo "  restart          Restart the YouTube agent service"
        echo "  status           Show service status and recent logs"
        echo "  logs             Tail agent logs (live)"
        echo "  errors           Tail error logs (live)"
        echo "  upload-creds     Upload client_secrets.json [optional: path]"
        echo "  deploy           Re-upload agent files and install deps"
        echo "  help             Show this help message"
        echo ""
        echo "Configuration (environment variables):"
        echo "  HOME_HOST        Target IP (default: 192.168.0.95)"
        echo "  HOME_USER        SSH user (default: mikee)"
        echo "  SSH_KEY          Path to SSH private key (optional)"
        echo "  SSH_PASSWORD     Fallback password for sshpass (optional)"
        ;;
esac
