#!/usr/bin/env bash
# The pi-pet code: Python environment, display driver, `pet` command, the
# services (pet-screen, pet-hotspot), the hotspot password and the PiSugar button.
source "$(dirname "$0")/lib.sh"
require_root

step "Python environment in $VENV"
mkdir -p "$(dirname "$VENV")"
[[ -d $VENV ]] || python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/pip" install --quiet -e "$REPO_DIR"
ln -sf "$VENV/bin/pet" /usr/local/bin/pet

step "Waveshare e-ink driver (2.13\" V4)"
WS=https://raw.githubusercontent.com/waveshareteam/e-Paper/master/RaspberryPi_JetsonNano/python/lib/waveshare_epd
DRV="$REPO_DIR/pipet/ui/waveshare_epd"
mkdir -p "$DRV"
touch "$DRV/__init__.py"
for f in epdconfig.py epd2in13_V4.py; do
  [[ -f "$DRV/$f" ]] || curl -fsSL "$WS/$f" -o "$DRV/$f"
done

step "Settings file /etc/default/pi-pet"
cat > /etc/default/pi-pet <<EOF2
# pi-pet settings (see pipet/config.py). After changing: sudo systemctl restart pet-screen
PET_USER=$PET_USER
PET_ROTATE_180=${ROTATE_180:-0}
EOF2

step "Hotspot password (used when no known Wi-Fi is around)"
mkdir -p /etc/pi-pet
if [[ ! -f /etc/pi-pet/hotspot.psk ]]; then
  words=(kiwi mango pixel orbit comet tiger lemon rocket panda delta nova echo)
  printf '%s-%s-%02d\n' "${words[RANDOM % 12]}" "${words[RANDOM % 12]}" $((RANDOM % 100)) > /etc/pi-pet/hotspot.psk
  chmod 644 /etc/pi-pet/hotspot.psk
fi
note "Hotspot: pi-pet / $(cat /etc/pi-pet/hotspot.psk)"

step "The pet's home: $USER_HOME/.local/state/pet"
as_user mkdir -p "$USER_HOME/.local/state/pet"

step "Repo belongs to $PET_USER (so she can edit it and git commit)"
chown -R "$PET_USER": "$REPO_DIR"

step "Services: pet-screen (the pet) and pet-hotspot (the Wi-Fi safety net, runs at boot)"
install -m 644 "$REPO_DIR/config/systemd/pet-screen.service" \
               "$REPO_DIR/config/systemd/pet-hotspot.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable pet-screen.service pet-hotspot.service
if [[ -e /dev/spidev0.0 ]]; then
  systemctl restart pet-screen.service
else
  note "SPI isn't on yet: the screen starts after a reboot."
fi

step "PiSugar button -> pet button"
/usr/local/bin/pet pisugar-setup || note "Finish the button setup in the web UI: http://<ip>:8421 (see docs/builder-notes.md)"
