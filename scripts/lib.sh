# Shared helpers for the provisioning scripts. Not run directly: `source`d by them.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ -f "$REPO_DIR/provision.env" ]]; then
  # shellcheck disable=SC1091
  source "$REPO_DIR/provision.env"
fi

# Whose pet is it? provision.env, or else whoever ran `sudo`.
PET_USER="${PET_USER:-${SUDO_USER:-}}"
if [[ -z $PET_USER || $PET_USER == root ]] || ! id "$PET_USER" >/dev/null 2>&1; then
  echo "Who is the pet for? Set PET_USER in provision.env (cp provision.env.example provision.env)." >&2
  exit 1
fi
PET_UID="$(id -u "$PET_USER")"
USER_HOME="$(getent passwd "$PET_USER" | cut -d: -f6)"
VENV=/opt/pi-pet/venv

step() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
note() { printf '    %s\n' "$*"; }

require_root() {
  [[ $EUID -eq 0 ]] || { echo "Run with sudo." >&2; exit 1; }
}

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
