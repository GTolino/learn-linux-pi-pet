#!/usr/bin/env bash
# Connect this Pi's copy of the code (~/pi-pet) to GitHub, read-only, with nobody's
# account: a "deploy key", an SSH key that belongs to the repository. With it the
# Pi can download new versions (scripts/update.sh), but it can't upload anything.
#
#   ./scripts/link-github.sh      run it, add the key it prints on GitHub, run it again
#
# Once you have your own GitHub account, switch to it: Mission 13, step 2.
source "$(dirname "$0")/lib.sh"
require_not_root

REPO="${GITHUB_REPO:-GTolino/learn-linux-pi-pet}"
KEY="$USER_HOME/.ssh/pi-pet-deploy"
# GitHub's server, as published on docs.github.com ("GitHub's SSH key fingerprints").
GITHUB_ED25519="SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU"

cd "$REPO_DIR"

step "1. A key for this Pi"
mkdir -p "$USER_HOME/.ssh" && chmod 700 "$USER_HOME/.ssh"
if [[ ! -f $KEY ]]; then
  ssh-keygen -q -t ed25519 -N "" -C "pi-pet on $(hostname), read-only" -f "$KEY"
  note "Made $KEY"
else
  note "Already there: $KEY"
fi

step "2. Is it really GitHub? (checking its fingerprint)"
if ! ssh-keygen -F github.com -f "$USER_HOME/.ssh/known_hosts" >/dev/null 2>&1; then
  scanned=$(ssh-keyscan -t ed25519 github.com 2>/dev/null) || die "Can't reach github.com. Is the Pi online?"
  [[ $(ssh-keygen -lf - <<<"$scanned" | awk '{print $2}') == "$GITHUB_ED25519" ]] \
    || die "github.com's fingerprint doesn't match GitHub's published one. Don't continue: ask for help."
  echo "$scanned" >> "$USER_HOME/.ssh/known_hosts"
  note "Yes: fingerprint $GITHUB_ED25519"
else
  note "Already trusted"
fi

step "3. Point this copy at GitHub, with that key"
url="git@github.com:$REPO.git"
if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "$url"
else
  git remote add origin "$url"
fi
git config core.sshCommand "ssh -i $KEY -o IdentitiesOnly=yes"
git config core.ignorecase false            # left over from a copy made on a Mac
git config --unset core.precomposeunicode 2>/dev/null || true
note "origin = $url"

step "4. Can it download?"
if ! git ls-remote --quiet origin HEAD >/dev/null 2>&1; then
  cat <<EOF

    Not yet: GitHub doesn't know this key. Add it (once), by whoever owns the repo:
      github.com/$REPO → Settings → Deploy keys → Add deploy key
        Title: pi-pet on $(hostname)
        Key:   the line below
        Allow write access: leave it OFF
    or, on a computer where gh is logged in as the owner:
      gh repo deploy-key add pi-pet-deploy.pub --repo $REPO --title "pi-pet on $(hostname)"

$(cat "$KEY.pub")

    Then run this script again.
EOF
  exit 1
fi
git fetch --quiet --prune origin
note "Yes"

step "5. main follows GitHub's main"
git branch -u origin/main main >/dev/null
branch=$(git branch --show-current)
if [[ $branch == main ]]; then
  git merge --ff-only --quiet origin/main 2>/dev/null \
    || note "main has changes GitHub doesn't: leaving it as it is (git status)"
fi
for old in $(git branch --format='%(refname:short)' --merged origin/main); do
  [[ $old == main || $old == "$branch" ]] || { git branch -d --quiet "$old" && note "Removed old branch $old (already in main)"; }
done
git status -sb | head -1
note "Done. Updates from now on:  $SCRIPTS/update.sh"
