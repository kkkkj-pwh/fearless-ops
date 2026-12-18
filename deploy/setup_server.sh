#!/usr/bin/env bash
set -euo pipefail

# FearlessOps One-Click Production Setup for GCP e2-micro (1 GB RAM / Debian 13 trixie)
# Idempotent: safe to re-run for updates or recovery.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ARCHIVE_PATH="${SCRIPT_DIR}/fearlessops-release.tar.gz"
APP_DIR="/opt/fearless-ops"
DOMAIN="136-69-145-98.sslip.io"

if [[ $EUID -ne 0 ]]; then
  echo "[ERROR] Please run as root (e.g. sudo bash setup_server.sh)"
  exit 1
fi

if [[ ! -f "${ARCHIVE_PATH}" ]]; then
  echo "[ERROR] Release archive not found at ${ARCHIVE_PATH}"
  exit 1
fi

echo "==> [1/6] Ensuring 2 GB swapfile (OOM protection for 1 GB RAM e2-micro)..."
if [[ -z "$(swapon --show --noheadings)" ]]; then
  if [[ ! -f /swapfile ]]; then
    fallocate -l 2G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=2048 status=none
    chmod 600 /swapfile
    mkswap /swapfile
  fi
  swapon /swapfile
  if ! grep -q '^/swapfile ' /etc/fstab; then
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
  fi
  echo "    Swap enabled: $(swapon --show --noheadings)"
else
  echo "    Swap already active: $(swapon --show --noheadings)"
fi

echo "==> [2/6] Installing Python venv, pip, curl, and Caddy (Debian 13)..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3-venv python3-pip curl ca-certificates

if ! command -v caddy >/dev/null 2>&1; then
  if ! apt-get install -y -qq caddy; then
    apt-get install -y -qq debian-keyring debian-archive-keyring apt-transport-https gnupg
    curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
    curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | tee /etc/apt/sources.list.d/caddy-stable.list >/dev/null
    apt-get update -qq
    apt-get install -y -qq caddy
  fi
fi

echo "==> [3/6] Extracting release bundle to ${APP_DIR}..."
mkdir -p "${APP_DIR}"
rm -rf "${APP_DIR}/backend/app" "${APP_DIR}/backend/data/processed" "${APP_DIR}/frontend/dist"
tar -xzf "${ARCHIVE_PATH}" -C "${APP_DIR}"

echo "==> [4/6] Setting up Python venv & installing minimal prod dependencies..."
if [[ ! -d "${APP_DIR}/backend/.venv" ]]; then
  python3 -m venv "${APP_DIR}/backend/.venv"
fi
"${APP_DIR}/backend/.venv/bin/pip" install --no-cache-dir --upgrade pip -q
"${APP_DIR}/backend/.venv/bin/pip" install --no-cache-dir -r "${APP_DIR}/backend/requirements-prod.txt" -q

echo "==> [5/6] Configuring systemd service (single worker, Restart=always)..."
cat <<'EOF' > /etc/systemd/system/fearlessops.service
[Unit]
Description=FearlessOps FastAPI + SPA Single-Service Backend
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/fearless-ops/backend
ExecStart=/opt/fearless-ops/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
Restart=always
RestartSec=3
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable fearlessops.service
systemctl restart fearlessops.service

echo "==> [6/6] Configuring Caddy HTTPS reverse proxy for ${DOMAIN}..."
cat <<EOF > /etc/caddy/Caddyfile
${DOMAIN} {
    encode zstd gzip
    reverse_proxy 127.0.0.1:8000
}
EOF

caddy validate --config /etc/caddy/Caddyfile
systemctl enable caddy
systemctl reload caddy || systemctl restart caddy

echo "==> Verifying local backend health check..."
for i in $(seq 1 15); do
  if curl -sf http://127.0.0.1:8000/api/health; then
    echo ""
    echo "[OK] FearlessOps is live at https://${DOMAIN}"
    exit 0
  fi
  sleep 1
done

echo "[ERROR] Health check failed! Recent logs:"
journalctl -u fearlessops.service -n 30 --no-pager
exit 1
