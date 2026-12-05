# Mission 12 · Git

**Goal:** save your changes with git, so you can always go back.

**git** remembers every version of a project. This whole project is a git
**repository** (repo), in `~/pi-pet`.

```bash
cd ~/pi-pet
git status              # what changed since the last save?
git diff                # exactly which lines
git log --oneline       # the history
```

Tell git who you are (once):

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Save a version (a **commit**):

```bash
git add pipet/pet/faces.py
git commit -m "My own happy face"
git log --oneline
```

Broke something? Go back to the last commit for one file:

```bash
git checkout pipet/pet/rules.toml
```

**GitHub**: make a free account on github.com and create an empty repository
called `pi-pet`. This copy already remembers where it was downloaded from (a
**remote** called `origin`: see it with `git remote -v`). Rename that one first, so
the name is free for yours:

```bash
git remote rename origin upstream
```

Then follow GitHub's instructions for "push an existing repository".
You'll need a key: `ssh-keygen`, then add `~/.ssh/id_ed25519.pub` in
GitHub → Settings → SSH keys. Now your work is safe even if the SD card isn't.

**You learned:** git status, diff, add, commit, log, checkout, GitHub.
