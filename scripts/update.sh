#!/usr/bin/env bash
# Update the pet to the newest version on GitHub, without losing your pet.
#
#   cd ~/pi-pet && ./scripts/update.sh
#
# Step by step (read along, it's all git and systemctl):
#   1. checks git has nothing unsaved, and that you're on main
#   2. downloads what's new from GitHub (git fetch) and shows it
#   3. moves main forward to it (git merge --ff-only)
#   4. tries the new code on pictures first, not on the real screen (pet preview)
#   5. backs up the pet's brain (state.json)
#   6. installs anything that changed outside the Python code
#   7. restarts the screen and checks it stays up
# If 4 or 7 goes wrong, it puts the old version back by itself.
#
# Your pet lives in ~/.local/state/pet, outside the code: git never touches it.
source "$(dirname "$0")/lib.sh"
require_not_root

KEEP_UPDATE_BACKUPS=10
cd "$REPO_DIR"

step "1. Is everything saved?"
if ! git diff --quiet || ! git diff --cached --quiet; then
  git status --short
  die "Git has changes that aren't committed (above). Commit them on a branch (Mission 13),
or put them aside with:  git stash   (and get them back after with:  git stash pop)"
fi
branch=$(git branch --show-current)
[[ $branch == main ]] || die "You're on the branch '$branch'. Updates go to main:  git switch main  then run this again."
note "Yes, and you're on main."

step "2. What's new on GitHub?"
git remote get-url origin >/dev/null 2>&1 || die "This copy isn't connected to GitHub yet (Mission 13, step 2):
  git remote add origin https://github.com/GTolino/learn-linux-pi-pet.git"
git fetch origin || die "Couldn't reach GitHub. Is the Pi online? Logged in?  gh auth status"
old=$(git rev-parse HEAD)
if [[ $old == "$(git rev-parse origin/main)" ]]; then
  note "Nothing: you already have the newest version."
  exit 0
fi
git merge-base --is-ancestor HEAD origin/main \
  || die "Your main has commits that aren't on GitHub. Share them in a pull request first (Mission 13)."
git log --oneline "$old..origin/main"

step "3. Updating main"
git merge --ff-only --quiet origin/main
changed=$(git diff --name-only "$old" HEAD)

put_old_version_back() {
  echo "Putting the old version back..." >&2
  git reset --hard --quiet "$old"
}

if grep -qx pyproject.toml <<<"$changed"; then
  note "The list of Python packages changed: installing them"
  sudo "$VENV/bin/pip" install --quiet -e "$REPO_DIR"
  sudo chown -R "$PET_USER": "$REPO_DIR"
fi

step "4. Trying the new code on pictures first"
tmp=$(mktemp -d)
if ! "$VENV/bin/python" -m pipet preview "$tmp" >/dev/null; then
  rm -rf "$tmp"
  put_old_version_back
  die "The new version doesn't work (the error is above). Nothing changed on your pet."
fi
rm -rf "$tmp"
note "Every screen draws fine."

step "5. Backing up the pet's brain"
backup=""
if [[ -f $STATE_DIR/state.json ]]; then
  mkdir -p "$BACKUP_DIR"
  backup="$BACKUP_DIR/state-$(date +%F-%H%M%S)-update.json"
  cp -p "$STATE_DIR/state.json" "$backup"
  note "$backup"
  # Keep only the newest few update backups (backups from reset-pet.sh are never deleted).
  ls -1r "$BACKUP_DIR"/state-*-update.json | tail -n +$((KEEP_UPDATE_BACKUPS + 1)) | xargs -r rm --
fi

step "6. Anything new outside the Python code?"
if grep -qx config/systemd/pet-screen.service <<<"$changed"; then
  sudo install -m 644 config/systemd/pet-screen.service /etc/systemd/system/
  sudo systemctl daemon-reload
  note "Installed the new screen service."
fi
if grep -qx config/shell/pet-hook.bash <<<"$changed"; then
  sudo install -D -m 644 config/shell/pet-hook.bash /etc/pi-pet/pet-hook.bash
  note "Installed the new shell hook: open a new terminal for it to work."
fi
if grep -q '^config/mpd/' <<<"$changed"; then
  note "The example MPD settings changed. Yours (~/.config/mpd/mpd.conf) were left alone."
fi
note "Done."

step "7. Restarting the screen"
sudo systemctl restart pet-screen
restarts=$(systemctl show -p NRestarts --value pet-screen)
sleep 15          # longer than RestartSec=10: a crash would have restarted it by now
if systemctl is-active --quiet pet-screen \
   && [[ $(systemctl show -p NRestarts --value pet-screen) == "$restarts" ]]; then
  note "The pet is up, with the new version: $(git log -1 --format='%h %s')"
  exit 0
fi

journalctl -u pet-screen -n 20 --no-pager >&2 || true
sudo systemctl stop pet-screen
put_old_version_back
if [[ -n $backup ]]; then
  cp -p "$backup" "$STATE_DIR/state.json"
  note "Brain restored from $backup"
fi
sudo systemctl start pet-screen
die "The new version kept crashing (its messages are above), so the old one is back.
Tell whoever made the change: open an issue on GitHub with those messages (Mission 13)."
