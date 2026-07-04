#!/bin/bash
# Bootstrap Ubuntu VM for Kis-Kis backend.
set -euo pipefail

echo "==> Installing Docker..."
if ! command -v docker &>/dev/null; then
  sudo apt-get update -y
  sudo apt-get install -y ca-certificates curl git
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER" || true
fi

echo "==> Docker version:"
docker --version
docker compose version

echo "==> Bootstrap complete."
echo "Next: deploy files to ~/kis-kis-backend and run docker compose."
