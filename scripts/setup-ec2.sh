#!/bin/bash
# ==============================================================================
# Script: setup-ec2.sh
# Purpose: Automated EC2 User Data / Setup Script for DevOps Mid Exam
# Supported OS: Amazon Linux 2023, Amazon Linux 2, Ubuntu 22.04/24.04
# ==============================================================================

set -e

echo "=== [1/5] Detecting OS and Installing Docker & Docker Compose ==="
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$ID
fi

if [ "$OS" = "amzn" ] || [ "$OS" = "centos" ] || [ "$OS" = "rhel" ]; then
    echo "Detected RedHat/Amazon Linux. Updating packages..."
    sudo dnf update -y || sudo yum update -y
    sudo dnf install -y docker git curl || sudo yum install -y docker git curl
    sudo systemctl enable docker
    sudo systemctl start docker

    # Install Docker Compose Plugin
    sudo mkdir -p /usr/local/lib/docker/cli-plugins
    sudo curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/lib/docker/cli-plugins/docker-compose
    sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
    sudo ln -sf /usr/local/lib/docker/cli-plugins/docker-compose /usr/local/bin/docker-compose || true

    # Add ec2-user to docker group
    sudo usermod -aG docker ec2-user || true
elif [ "$OS" = "ubuntu" ] || [ "$OS" = "debian" ]; then
    echo "Detected Debian/Ubuntu. Updating packages..."
    sudo apt-get update -y
    sudo apt-get install -y ca-certificates curl gnupg lsb-release git docker.io docker-compose-v2
    sudo systemctl enable docker
    sudo systemctl start docker

    # Add ubuntu user to docker group
    sudo usermod -aG docker ubuntu || true
fi

echo "=== [2/5] Verifying Docker Installation ==="
docker --version
docker compose version

echo "=== [3/5] Setting Up Project Directory & Permissions ==="
PROJECT_DIR="/opt/devops-mern-project"
sudo mkdir -p "$PROJECT_DIR"
CURRENT_USER=$(whoami)
sudo chown -R "$CURRENT_USER:$CURRENT_USER" "$PROJECT_DIR"
sudo chmod 755 "$PROJECT_DIR"

echo "Directory created at $PROJECT_DIR with 755 permissions."

echo "=== [4/5] Deploying MERN Application with Docker Compose ==="
cd "$PROJECT_DIR"

# Clone repository if not already present
if [ ! -f "docker-compose.yml" ]; then
    echo "Cloning repository from GitHub..."
    git clone https://github.com/HuzaifaSiddqui/devops-mern-project.git .
fi

# Launch containers in detached mode
sudo docker compose up -d --build

echo "=== [5/5] Checking Container Health Status ==="
sleep 10
sudo docker compose ps
curl -s http://localhost/api/health || echo "Waiting for backend initialization..."

echo "=========================================================="
echo "🎉 EC2 SETUP COMPLETED SUCCESSFULLY!"
echo "Access your application at: http://$(curl -s http://checkip.amazonaws.com || echo 'localhost')"
echo "=========================================================="

