#!/usr/bin/env bash
# Start over with a brand-new pet. The old one is backed up, never deleted.
#
#   ./scripts/reset-pet.sh                  a new pet (asks first)
#   ./scripts/reset-pet.sh --list           the pets you can go back to
#   ./scripts/reset-pet.sh --restore FILE   bring back a pet from a backup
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

case "${1:-}" in
  --list)
    ls -1r "$BACKUP_DIR"/state-*.json 2>/dev/null | while read -r f; do
      printf '%s\n    %s\n' "$f" "$(describe "$f")"
    done
    exit 0 ;;

  --restore)
    file="${2:-}"
    [[ -f $file ]] || die "Which backup? See them with:  ./scripts/reset-pet.sh --list"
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
  *) die "Unknown option $1. Try: ./scripts/reset-pet.sh --list" ;;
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
note "A new pet is hatching! Give it a name:  pet name Mochi"
note "Changed your mind?  ./scripts/reset-pet.sh --list   then   --restore FILE"
