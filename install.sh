#!/usr/bin/env bash
# Sanaei Template + mini panel — one-command install
#   curl -fsSL https://raw.githubusercontent.com/Esbyd/sanaei-template/main/install.sh | bash
set -e
APP=/opt/sanaei-template
THEME=/etc/x-ui/sub_templates/epn
echo "==> downloading template..."
mkdir -p "$APP" "$THEME"
curl -fsSL https://github.com/Esbyd/sanaei-template/archive/refs/heads/main.tar.gz | tar xz -C "$APP" --strip-components=1
TOKEN=$(head -c 18 /dev/urandom | base64 | tr -d '/+=' | head -c 24)
cat > /etc/systemd/system/sanaei-panel.service <<UNIT
[Unit]
Description=Sanaei Template Panel
After=network.target
[Service]
Environment=APP_DIR=$APP
Environment=THEME_DIR=$THEME
Environment=PANEL_TOKEN=$TOKEN
Environment=PANEL_PORT=8899
ExecStart=/usr/bin/python3 $APP/panel/panel.py
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
cp "$APP/sub.html" "$THEME/sub.html"
systemctl daemon-reload && systemctl enable --now sanaei-panel
IP=$(curl -fsSL https://api.ipify.org || hostname -I | awk '{print $1}')
echo ""
echo "✅ installed. Template copied to $THEME/sub.html"
echo "   In 3X-UI: Settings > Subscription > Sub Theme Directory = $THEME"
echo "🎨 Panel: http://$IP:8899/?token=$TOKEN"
