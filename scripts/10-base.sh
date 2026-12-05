#!/usr/bin/env bash
# Base packages and hardware switches. Needs internet.
source "$(dirname "$0")/lib.sh"
require_root

step "Installing packages"
apt-get update
apt-get install -y \
  git curl netcat-openbsd \
  python3-venv python3-pil python3-spidev python3-gpiozero python3-lgpio \
  fonts-dejavu-core \
  mpd mpc ncmpcpp \
  htop tree

step "Turning on SPI (the display) and I2C (the PiSugar)"
raspi-config nonint do_spi 0
raspi-config nonint do_i2c 0
note "These take effect after a reboot (provision.sh tells you when)."

step "Groups: $PET_USER can use the hardware without sudo"
for g in spi i2c gpio audio; do
  getent group "$g" >/dev/null && usermod -aG "$g" "$PET_USER"
done
