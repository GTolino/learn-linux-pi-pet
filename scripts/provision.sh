#!/usr/bin/env bash
# Turn a fresh Raspberry Pi OS into a pi-pet.
#
#   cp provision.env.example provision.env && nano provision.env
#   sudo ./scripts/provision.sh            # everything
#   sudo ./scripts/provision.sh 30 40      # only some steps
#
# Every step is safe to run again: it checks what's already done.
source "$(dirname "$0")/lib.sh"
require_root

STEPS=("$@")
[[ ${#STEPS[@]} -gt 0 ]] || STEPS=(10 20 30 40 50)

for n in "${STEPS[@]}"; do
  script=$(ls "$REPO_DIR"/scripts/"$n"-*.sh)
  step "Running $(basename "$script")"
  bash "$script"
done

step "Done!"
note "The pet appears on the e-ink screen in a few seconds."
note "Check:  systemctl status pet-screen     and, as $PET_USER:  pet"
note "Then reboot once to be sure everything comes back by itself:  sudo reboot"
