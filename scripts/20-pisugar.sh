#!/usr/bin/env bash
# PiSugar 2 Pro: install pisugar-server (the battery service).
source "$(dirname "$0")/lib.sh"
require_root

if ! systemctl cat pisugar-server >/dev/null 2>&1; then
  step "Installing pisugar-server (PiSugar's official battery service)"
  curl -fsSL https://cdn.pisugar.com/release/pisugar-power-manager.sh -o /tmp/pisugar-install.sh
  if ! bash /tmp/pisugar-install.sh -c release --non-interactive --model 'PiSugar 2 Pro'; then
    note "Automatic install failed, starting the interactive one: choose  PiSugar 2 Pro"
    bash /tmp/pisugar-install.sh -c release
  fi
fi

systemctl enable --now pisugar-server
sleep 2

step "Battery check"
echo "get model"   | nc -q 1 127.0.0.1 8423 || note "No answer: is the PiSugar connected?"
echo "get battery" | nc -q 1 127.0.0.1 8423 || true

# The button is pointed at `pet button` in 40-app.sh, once the `pet` command exists.
