#!/usr/bin/env bash
# The shell hook: how the pet sees which commands she runs (names only).
# Read config/shell/pet-hook.bash to see exactly what it records.
source "$(dirname "$0")/lib.sh"
require_root

step "Installing the hook in /etc/pi-pet/pet-hook.bash"
install -D -m 644 "$REPO_DIR/config/shell/pet-hook.bash" /etc/pi-pet/pet-hook.bash

LINE='[ -r /etc/pi-pet/pet-hook.bash ] && . /etc/pi-pet/pet-hook.bash   # pi-pet: lets your pet see your commands'
step "Loading it in every terminal (/etc/bash.bashrc and ~/.bashrc)"
ensure_line "$LINE" /etc/bash.bashrc
ensure_line "$LINE" "$USER_HOME/.bashrc"
chown "$PET_USER": "$USER_HOME/.bashrc"
note "Open a NEW terminal (or SSH in again) for it to start listening."
