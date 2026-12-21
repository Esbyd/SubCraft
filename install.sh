#!/usr/bin/env bash
# SubCraft Template + visual panel — one-command install / safe reinstall
#   curl -fsSL https://raw.githubusercontent.com/Esbyd/SubCraft/main/install.sh | bash
set -euo pipefail

APP="${APP_DIR:-/opt/SubCraft}"
THEME="${THEME_DIR:-/etc/x-ui/sub_templates/epn}"
PORT="${PANEL_PORT:-8899}"
SVC=/etc/systemd/system/sanaei-panel.service
URL="https://github.com/Esbyd/SubCraft/archive/refs/heads/main.tar.gz"

# 1. Check dependencies
for cmd in curl tar python3; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "❌ Missing required command: $cmd"
    exit 1
  fi
done
if ! command -v systemctl >/dev/null 2>&1; then
  echo "❌ systemd (systemctl) is required for automatic service setup."
  exit 1
fi

# 2. Reuse existing token if reinstalling
if [ -n "${PANEL_TOKEN:-}" ]; then
  TOKEN="$PANEL_TOKEN"
elif [ -f "$SVC" ]; then
  TOKEN=$(grep -oP 'PANEL_TOKEN=\K.*' "$SVC" | head -n1 || true)
fi
if [ -z "${TOKEN:-}" ]; then
  TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')
fi

# 3. Download into a clean temp dir and preserve existing templates/
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
echo "==> Downloading SubCraft..."
curl -fsSL --max-time 60 "$URL" | tar xz -C "$TMP" --strip-components=1

mkdir -p "$APP" "$THEME"
if [ -d "$APP/templates" ]; then
  echo "==> Backing up existing user templates..."
  cp -a "$APP/templates" "$TMP/templates_backup"
fi

for item in panel src images presets build.py install.sh README.md; do
  if [ -e "$TMP/$item" ]; then
    rm -rf "$APP/$item"
    cp -a "$TMP/$item" "$APP/$item"
  fi
done

if [ -d "$TMP/templates_backup" ]; then
  rm -rf "$APP/templates"
  cp -a "$TMP/templates_backup" "$APP/templates"
elif [ ! -d "$APP/templates" ] && [ -d "$TMP/templates" ]; then
  cp -a "$TMP/templates" "$APP/templates"
fi

# 4. Syntax check before starting service
python3 -m py_compile "$APP/panel/panel.py"

# 5. Copy default sub.html only if THEME_DIR has none yet
if [ ! -f "$THEME/sub.html" ] && [ -f "$TMP/sub.html" ]; then
  cp "$TMP/sub.html" "$THEME/sub.html"
fi

# 6. Write systemd service
cat > "$SVC" <<UNIT
[Unit]
Description=SubCraft Subscription Template Panel
After=network.target
[Service]
Environment=APP_DIR=$APP
Environment=THEME_DIR=$THEME
Environment=PANEL_TOKEN=$TOKEN
Environment=PANEL_PORT=$PORT
ExecStart=/usr/bin/python3 $APP/panel/panel.py
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now sanaei-panel
sleep 1

IP=$(curl -fsSL --max-time 5 https://api.ipify.org 2>/dev/null || hostname -I 2>/dev/null | awk '{print $1}' || echo "YOUR_SERVER_IP")
[ -z "$IP" ] && IP="YOUR_SERVER_IP"

echo ""
echo "✅ SubCraft installed cleanly!"
echo "   Service: $(systemctl is-active sanaei-panel || echo unknown)"
echo "   3X-UI:   Settings > Subscription > Sub Theme Directory = $THEME"
echo "🎨 Panel:   http://$IP:$PORT/?token=$TOKEN"
