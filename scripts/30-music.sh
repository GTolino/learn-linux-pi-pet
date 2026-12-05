#!/usr/bin/env bash
# Music: MPD runs as her user, sending sound through the desktop's PipeWire.
#
# Why not the system-wide MPD that Debian sets up? On the desktop, the sound
# card belongs to the logged-in user's PipeWire. A root/system MPD fights it.
source "$(dirname "$0")/lib.sh"
require_root

step "Switching off the system-wide MPD"
systemctl disable --now mpd.service mpd.socket 2>/dev/null || true

step "Letting $PET_USER's services run even when nobody is logged in"
loginctl enable-linger "$PET_USER"
for _ in $(seq 20); do
  [[ -S /run/user/$PET_UID/bus ]] && break
  sleep 0.5
done

step "MPD settings in ~/.config/mpd/mpd.conf"
plugins=$(mpd --version 2>&1 || true)
if grep -qw pipewire <<<"$plugins"; then output=pipewire
elif grep -qw pulse <<<"$plugins"; then output=pulse
else output=alsa
fi
note "Sound output: $output"
as_user mkdir -p "$USER_HOME/Music" "$USER_HOME/.config/mpd" \
                 "$USER_HOME/.local/share/mpd/playlists" "$USER_HOME/.local/state/mpd"
conf="$USER_HOME/.config/mpd/mpd.conf"
if [[ -f $conf ]]; then
  note "Already there, leaving it alone."
else
  sed "s/@OUTPUT@/$output/" "$REPO_DIR/config/mpd/mpd.conf" > "$conf"
  chown "$PET_USER": "$conf"
fi

step "Starting MPD as $PET_USER"
user_systemctl daemon-reload
user_systemctl enable --now mpd.service
sleep 1
mpc status >/dev/null 2>&1 && note "MPD answers on port 6600." \
  || note "MPD isn't answering yet: systemctl --user status mpd  (as $PET_USER)"
