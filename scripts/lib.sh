# Shared helpers for the provisioning scripts. Not run directly: `source`d by them.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ -f "$REPO_DIR/provision.env" ]]; then
  # shellcheck disable=SC1091
  source "$REPO_DIR/provision.env"
fi

# Whose pet is it? provision.env, or else whoever ran `sudo`, or else you.
PET_USER="${PET_USER:-${SUDO_USER:-${USER:-}}}"
if [[ -z $PET_USER || $PET_USER == root ]] || ! id "$PET_USER" >/dev/null 2>&1; then
  echo "Who is the pet for? Set PET_USER in provision.env (cp provision.env.example provision.env)." >&2
  exit 1
fi
PET_UID="$(id -u "$PET_USER")"
USER_HOME="$(getent passwd "$PET_USER" | cut -d: -f6)"
VENV="${PET_VENV:-/opt/pi-pet/venv}"     # PET_VENV: only for testing the scripts

step() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
note() { printf '    %s\n' "$*"; }

require_root() {
  [[ $EUID -eq 0 ]] || { echo "Run with sudo." >&2; exit 1; }
}

# For scripts that change her files (git, the pet's brain): those must stay hers.
require_not_root() {
  [[ $EUID -ne 0 ]] || { echo "Run it as yourself, without sudo: it asks for your password when it needs it." >&2; exit 1; }
}

die() { echo "$*" >&2; exit 1; }

# For hints that print a command: the full path works from any folder.
SCRIPTS="$REPO_DIR/scripts"

# The pet's brain and its backups.
STATE_DIR="$USER_HOME/.local/state/pet"
BACKUP_DIR="$STATE_DIR/backups"

# Make sure a line exists in a file (add it if missing). Safe to run twice.
ensure_line() {
  local line="$1" file="$2"
  touch "$file"
  grep -qxF -- "$line" "$file" || echo "$line" >> "$file"
}

# Run something as her, e.g. `as_user mkdir -p ~/Music`.
as_user() {
  sudo -u "$PET_USER" -H -- "$@"
}

# `systemctl --user ...` for her account, even from a root script.
user_systemctl() {
  sudo -u "$PET_USER" XDG_RUNTIME_DIR="/run/user/$PET_UID" systemctl --user "$@"
}
