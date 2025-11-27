#!/bin/bash

# Deploy pre-built Docker image to EC2
# Usage: ./deploy-image.sh <ec2-ip-address> [num-instances]
# Example: ./deploy-image.sh 13.49.46.247 3

set -e

# Load configuration from .env file if it exists
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
if [ -f "$PROJECT_DIR/.env" ]; then
    source "$PROJECT_DIR/.env"
fi

# Configuration
SSH_KEY="${SSH_KEY:-~/.ssh/ctf-key.pem}"
SSH_USER="${SSH_USER:-ec2-user}"
APP_NAME="${APP_NAME:-ctf}"
IMAGE_NAME="${APP_NAME}-ctf-api"
IMAGE_FILE="${IMAGE_NAME}.tar"
BASE_PORT="${BASE_PORT:-8000}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

if [ -z "$1" ]; then
    echo -e "${RED}Error: EC2 IP address required${NC}"
    echo "Usage: $0 <ec2-ip-address> [num-instances]"
    exit 1
fi

EC2_IP="$1"
NUM_INSTANCES="${2:-1}"
SSH_HOST="${SSH_USER}@${EC2_IP}"

cd "$PROJECT_DIR"

echo -e "${GREEN}=====================================${NC}"
echo -e "${GREEN}Building and deploying image to EC2${NC}"
echo -e "${GREEN}=====================================${NC}"

# Build image locally
echo -e "\n${YELLOW}Building Docker image locally...${NC}"
docker build -t "$IMAGE_NAME" .
echo -e "${GREEN}✓ Image built${NC}"

# Save image to tar file
echo -e "\n${YELLOW}Saving image to tar file...${NC}"
docker save "$IMAGE_NAME" -o "$IMAGE_FILE"
echo -e "${GREEN}✓ Image saved ($(du -h "$IMAGE_FILE" | cut -f1))${NC}"

# Copy image to EC2
echo -e "\n${YELLOW}Copying image to EC2...${NC}"
scp -i "$SSH_KEY" "$IMAGE_FILE" "${SSH_HOST}:~/"
echo -e "${GREEN}✓ Image copied${NC}"

# Clean up local tar file
rm "$IMAGE_FILE"

# Load image and start containers on EC2
echo -e "\n${YELLOW}Loading image and starting containers...${NC}"
ssh -i "$SSH_KEY" "$SSH_HOST" << ENDSSH
set -e

# Load the image
echo "Loading Docker image..."
sudo docker load -i ~/${IMAGE_FILE}
rm ~/${IMAGE_FILE}

# Stop existing containers
for container in \$(sudo docker ps -a --format '{{.Names}}' | grep '^ctf-api' || true); do
    echo "Stopping \$container..."
    sudo docker stop "\$container" 2>/dev/null || true
    sudo docker rm "\$container" 2>/dev/null || true
done

# Start containers
echo "Starting ${NUM_INSTANCES} container(s)..."
for i in \$(seq 0 $((NUM_INSTANCES - 1))); do
    PORT=\$((${BASE_PORT} + i))
    CONTAINER_NAME="ctf-api-\${PORT}"
    
    echo "Starting \${CONTAINER_NAME} on port \${PORT}..."
    sudo docker run -d \\
        --name "\${CONTAINER_NAME}" \\
        -p "\${PORT}:8000" \\
        --restart unless-stopped \\
        ${IMAGE_NAME}
done

sleep 2

# Verify containers
for i in \$(seq 0 $((NUM_INSTANCES - 1))); do
    PORT=\$((${BASE_PORT} + i))
    if curl -s http://localhost:\${PORT}/ > /dev/null; then
        echo "✓ Port \${PORT} responding"
    else
        echo "✗ Port \${PORT} not responding"
    fi
done
ENDSSH

echo -e "\n${GREEN}=====================================${NC}"
echo -e "${GREEN}Deployment complete!${NC}"
echo -e "${GREEN}=====================================${NC}"
for i in $(seq 0 $((NUM_INSTANCES - 1))); do
    PORT=$((BASE_PORT + i))
    echo -e "  ${GREEN}http://${EC2_IP}:${PORT}${NC}"
done
