# Mission 08 · Change the rules

**Goal:** edit a config file and change how your pet behaves.

All the game numbers live in one file:

```bash
cd ~/pi-pet
nano pipet/pet/rules.toml
```

In **nano**: move with the arrow keys, type to edit, **Ctrl+O** then Enter to save,
**Ctrl+X** to quit. The bottom two lines show the shortcuts (`^` means Ctrl).

The file is **TOML**: `[sections]` and `name = value` lines. `#` starts a comment.
Try:

- `decay_per_hour` in `[food]`: how fast it gets hungry
- `bored_after_music_minutes`: how much music it puts up with
- `night_start` / `night_end`: its bedtime

Then restart the screen so it reads the new rules:

```bash
sudo systemctl restart pet-screen
journalctl -u pet-screen -n 10       # if it doesn't start, you probably made a typo
```

**Add your own commands** to what it craves: `nano pipet/pet/curriculum.toml`,
copy a line in a `[[tier]]` and change it.

**Undo everything:** `git checkout pipet/pet/rules.toml` (more in [Mission 10](10-git.md)).

**You learned:** nano, config files, TOML, restarting a service after a change.
