# Mission 01 · Say hi

**Goal:** open a terminal, meet your pet, give it a name.

1. Open a terminal (Ctrl+Alt+T on the desktop, or SSH in: [02 First boot](../docs/02-first-boot.md)).
   The line ending in `$` is the **prompt**: the computer waiting for you.
   It shows `yourname@pi-pet:~ $`: who you are, which computer, which folder (`~` = your home).
2. Type `pet` and press Enter.
3. Name it: `pet name ` followed by a name. Watch the e-ink screen.
4. Try these, one at a time, and look at the screen after each:
   ```bash
   whoami
   hostname
   date
   echo hello pet
   uname -a
   ```
5. Type `pet` again. FOOD went up, and it knows some commands now: `pet learned`.

**Bonus:** type a command that doesn't exist, like `helo`. What does the pet do?
Then type `echo $?`. That number is the **exit code** of the last command:
`0` = fine, anything else = something went wrong. `127` = "command not found".

**You learned:** the prompt, running commands, exit codes.
