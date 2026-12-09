#!/usr/bin/env bash
# Make the pet faint right now, to test the rescue puzzle without waiting a day.
#
#   ./scripts/faint-test.sh
#
# It faints after a day with no food, so this sets food to 0 and pretends it has
# been starving since 1970. The pet is backed up first: undo the whole test with
#   ./scripts/reset-pet.sh --restore <the backup it prints>
source "$(dirname "$0")/lib.sh"
require_not_root

STATE="$STATE_DIR/state.json"
[[ -f $STATE ]] || die "There's no pet yet ($STATE is missing). Start the screen first."

# An egg can't get hungry: it has to hatch first.
if python3 -c 'import json, sys; sys.exit(0 if json.load(open(sys.argv[1])).get("hatched") is False else 1)' "$STATE"; then
  die "It's still an egg, and eggs can't get hungry. Hatch it first: a command once the Pi is on Wi-Fi."
fi

# Twice in a row would back up the starving pet, not the one you want back.
if python3 -c 'import json, sys; pet = json.load(open(sys.argv[1]))
sys.exit(0 if pet.get("fainted") or pet.get("starving_since") == 1 else 1)' "$STATE"; then
  die "It's already fainted (or about to). Your backups:  $SCRIPTS/reset-pet.sh --list"
fi

read -r -p "This makes your pet faint (it's backed up first). Type FAINT to go ahead: " answer
[[ $answer == FAINT ]] || die "Nothing changed."

step "Stopping the screen"
sudo systemctl stop pet-screen          # it saves the pet as it stops; it's the only writer

mkdir -p "$BACKUP_DIR"
backup="$BACKUP_DIR/state-$(date +%F-%H%M%S)-before-faint.json"
cp "$STATE" "$backup"
note "Backed up to $backup"

step "Starving it"
python3 - "$STATE" <<'EOF'
import json, sys
path = sys.argv[1]
with open(path) as f:
    pet = json.load(f)
pet.setdefault("stats", {})["food"] = 0   # older brains have no "stats" yet: fine
pet["starving_since"] = 1        # 1 second after 1970: starving for ages
with open(path, "w") as f:
    json.dump(pet, f, indent=1)
EOF

step "Starting the screen"
sudo systemctl start pet-screen
note "Within a minute it faints and shows a hint. Then try:"
note "  ls -a ~                  the puzzle folder ~/.pet appears"
note "  pet revive nope-00       wrong code: 'Keep looking!'"
note "  pet revive <the code>    'You saved me!'"
note "Undo the test:  $SCRIPTS/reset-pet.sh --restore $backup"
