#!/usr/bin/env bash
# Start over with a brand-new pet. The old one is backed up, never deleted.
#
#   ./scripts/reset-pet.sh                  a new pet (asks first)
#   ./scripts/reset-pet.sh --list           the pets you can go back to
#   ./scripts/reset-pet.sh --restore FILE   bring back a pet from a backup
#   ./scripts/reset-pet.sh --gift           for the gift-giver only: factory-fresh, then off
#
# Only the screen is allowed to write the pet's brain (state.json), so this
# stops the screen, swaps the brain, and starts the screen again.
source "$(dirname "$0")/lib.sh"
require_not_root

STATE="$STATE_DIR/state.json"

describe() {    # "Mochi: 120 XP, knows 14 commands"
  python3 - "$1" 2>/dev/null <<'EOF' || echo "(can't read $1)"
import json, sys
pet = json.load(open(sys.argv[1]))
print("%s: %s XP, knows %d commands" % (pet.get("name", "?"), pet.get("xp", 0), len(pet.get("known", {}))))
EOF
}

back_up() {     # move state.json into the backups, named after why
  mkdir -p "$BACKUP_DIR"
  local to
  to="$BACKUP_DIR/state-$(date +%F-%H%M%S)-$1.json"
  mv "$STATE" "$to"
  note "The old pet is safe in $to"
}

remove_rescue_puzzle() {   # only folders the pet made itself (they have the marker file)
  local dir
  for dir in "$USER_HOME/.pet" "$USER_HOME/.pet-rescue"; do
    [[ -f $dir/.pi-pet-puzzle ]] && rm -rf -- "$dir"
  done
  return 0
}

# --gift, step 2. Runs on its own (systemd-run), because forgetting the Wi-Fi drops
# an SSH connection over Wi-Fi. The screen starts after that, so the egg left on
# the e-ink in the box says "plug my cable", not your home network's address.
# It switches off as soon as the egg is drawn: an egg that stays up looks ready,
# and plugging it in or typing then would hatch it before it's even wrapped.
# $1 is state.json: the screen saves the new egg there just before drawing it.
GIFT_JOB='
sleep 3
nmcli -t -f UUID,TYPE connection show | while IFS=: read -r uuid type; do
  [[ $type == 802-11-wireless ]] && nmcli connection delete uuid "$uuid"
done
systemctl start pet-screen
for _ in $(seq 90); do [[ -f $1 ]] && break; sleep 1; done
sleep 8
systemctl poweroff
'

case "${1:-}" in
  --gift)
    cat <<EOF
Gift wrap: makes this Pi factory-fresh for its new owner, then switches it off.
  - deletes the pet, every backup and the command log (no going back)
  - deletes the shell history and every saved Wi-Fi network
  - shows the egg on the screen and powers off (the e-ink keeps the egg)
If you're connected over Wi-Fi, the connection drops: that's expected.
EOF
    if ip -4 -o addr show eth0 scope global 2>/dev/null | grep -q inet; then
      note "The Ethernet cable is plugged in: unplug it first, or the egg in the box"
      note "shows this network's address instead of 'plug my cable'."
    fi
    read -r -p "Type GIFT to go ahead: " answer
    [[ $answer == GIFT ]] || die "Nothing changed."
    step "Wiping the pet"
    sudo systemctl stop pet-screen
    rm -rf -- "$STATE_DIR"
    remove_rescue_puzzle
    rm -f -- "$USER_HOME/.bash_history"
    step "Forgetting Wi-Fi, drawing the egg, switching off (about half a minute)"
    sudo systemd-run --unit=pi-pet-gift --collect --quiet /bin/bash -c "$GIFT_JOB" gift "$STATE_DIR/state.json"
    note "Don't plug it in or type anything until it has switched itself off:"
    note "the egg is on the screen and the green light on the Pi has stopped blinking."
    exit 0 ;;

  --list)
    ls -1r "$BACKUP_DIR"/state-*.json 2>/dev/null | while read -r f; do
      printf '%s\n    %s\n' "$f" "$(describe "$f")"
    done
    exit 0 ;;

  --restore)
    file="${2:-}"
    [[ -f $file ]] || die "Which backup? See them with:  $SCRIPTS/reset-pet.sh --list"
    python3 -c 'import json, sys; json.load(open(sys.argv[1]))' "$file" 2>/dev/null \
      || die "$file isn't a pet's brain (it isn't valid JSON)."
    step "Bringing back $(describe "$file")"
    sudo systemctl stop pet-screen          # it saves the current pet as it stops
    [[ -f $STATE ]] && back_up before-restore
    remove_rescue_puzzle                    # the screen hides a new one if it's fainted
    cp "$file" "$STATE"
    sudo systemctl start pet-screen
    note "Welcome back! It catches up on the commands you typed while it was away."
    exit 0 ;;

  "") ;;
  *) die "Unknown option $1. Try: $SCRIPTS/reset-pet.sh --list" ;;
esac

if [[ -f $STATE ]]; then
  echo "This starts a brand-new pet. The current one is kept as a backup:"
  echo "    $(describe "$STATE")"
  read -r -p "Type NEW to go ahead: " answer
  [[ $answer == NEW ]] || die "Nothing changed."
fi

step "Starting over"
sudo systemctl stop pet-screen              # it saves the current pet as it stops
[[ -f $STATE ]] && back_up reset
remove_rescue_puzzle
sudo systemctl start pet-screen
note "A new egg! Type any command to hatch it, then name it:  pet name Mochi"
note "Changed your mind?  $SCRIPTS/reset-pet.sh --list   then   --restore FILE"
