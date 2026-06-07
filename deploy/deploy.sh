#!/bin/bash
# DebateForge — Alibaba Cloud ECS Deployment Script
# Run this from your local machine after setting environment variables.
# Usage: bash deploy/deploy.sh

set -e

echo "========================================="
echo " DebateForge — Alibaba Cloud Deployment  "
echo "========================================="

ECS_HOST=${ECS_HOST:-"your-ecs-public-ip"}
ECS_USER=${ECS_USER:-"root"}
APP_DIR="/opt/debateforge"

# Step 1: SSH into ECS and install system dependencies
echo "[1/6] Installing system dependencies on ECS..."
ssh $ECS_USER@$ECS_HOST << 'REMOTE'
  apt-get update -qq
  apt-get install -y python3.11 python3-pip nodejs npm redis-tools nginx
  pip3 install --upgrade pip
REMOTE

# Step 2: Copy project files
echo "[2/6] Syncing project files to ECS..."
rsync -avz --exclude 'node_modules' --exclude '__pycache__' --exclude '.env' \
  . $ECS_USER@$ECS_HOST:$APP_DIR/

# Step 3: Install Python dependencies
echo "[3/6] Installing Python dependencies..."
ssh $ECS_USER@$ECS_HOST "cd $APP_DIR && pip3 install -r requirements.txt"

# Step 4: Build React frontend
echo "[4/6] Building React frontend..."
ssh $ECS_USER@$ECS_HOST << REMOTE
  cd $APP_DIR/frontend
  npm install
  npm run build
REMOTE

# Step 5: Upload frontend build to Alibaba Cloud OSS
echo "[5/6] Uploading frontend to OSS..."
ssh $ECS_USER@$ECS_HOST << REMOTE
  pip3 install oss2
  python3 $APP_DIR/deploy/upload_to_oss.py
REMOTE

# Step 6: Start the FastAPI server with systemd
echo "[6/6] Starting DebateForge service..."
ssh $ECS_USER@$ECS_HOST << REMOTE
  cat > /etc/systemd/system/debateforge.service << SERVICE
[Unit]
Description=DebateForge FastAPI Backend
After=network.target

[Service]
User=root
WorkingDirectory=$APP_DIR
EnvironmentFile=$APP_DIR/.env
ExecStart=/usr/local/bin/uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
SERVICE
  systemctl daemon-reload
  systemctl enable debateforge
  systemctl restart debateforge
REMOTE

echo ""
echo "========================================="
echo " Deployment complete!"
echo " API:      http://$ECS_HOST:8000"
echo " Docs:     http://$ECS_HOST:8000/docs"
echo " Health:   http://$ECS_HOST:8000/health/full"
echo "========================================="
