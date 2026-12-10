# Mission 12 · Git

**Goal:** save versions of your work with git, so you can always go back. (Putting it
online on GitHub is [Mission 13](13-teamwork.md).)

**You'll need:** [Mission 06](06-first-script.md) (your scripts in `~/bin`).

Ever had files called `essay-final.docx`, `essay-final-2.docx`,
`essay-REALLY-final.docx`? **git** fixes that. It takes snapshots of a folder, and
it remembers every one: what changed, when, who changed it and why. You can compare
any two, go back to any of them, and share them.

| Word | Means |
|---|---|
| **repository** (repo) | a folder that git looks after, with all its history |
| **commit** | one saved snapshot, with a message saying what changed |
| **GitHub** | a website that keeps repositories online, so you can share them and work on them together |

## Before you start: a GitHub account

Make a free account on [github.com](https://github.com) (ask the person who gave
you this Pi to help). Pick a username you'll be happy to keep.

Then keep your email private: on GitHub, click your picture (top right) →
**Settings** → **Emails** and tick **Keep my email addresses private**. GitHub shows
you a private address like `12345678+yourname@users.noreply.github.com`. Copy it:
you'll use it in a moment instead of your real email.

## Tell git who you are (once)

Every commit is signed with a name and an email:

```bash
git config --global user.name "Your Name"
git config --global user.email "12345678+yourname@users.noreply.github.com"
git config --global init.defaultBranch main
```

`--global` means "for all my projects". The last line names the main line of your
history `main`. These settings are saved in a hidden file: `cat ~/.gitconfig`.

## Your first repository

Practise on your own scripts from Missions [06](06-first-script.md) and
[09](09-services.md):

```bash
cd ~/bin
ls                    # your scripts
git init              # make this folder a repository
ls -a                 # a hidden .git folder appeared
git status
```

`git init` creates the `.git` folder. That's where git keeps every snapshot.
Never edit anything inside it by hand.

`git status` is the command you'll use most. It says what's going on:

```
On branch main
No commits yet
Untracked files:
        diary.sh
        hello.sh
```

**Untracked** means git can see the files but isn't looking after them yet.

## Your first commit

Saving takes two steps. Think of a parcel:

1. **`git add`** puts files into the box (this is called **staging**). You choose exactly what goes in.
2. **`git commit`** seals the box and writes a label on it.

```bash
git add hello.sh diary.sh       # into the box. (git add . would add everything here)
git status                      # now: "Changes to be committed"
git commit -m "My first scripts"
```

`-m` is the **message**: the label. Then look at your history:

```bash
git log
```

```
commit 3f9a1c27b0e84d6f2a5c91e07d3b8f4a6c2e1d05 (HEAD -> main)
Author: Your Name <12345678+yourname@users.noreply.github.com>
Date:   Sat Dec 5 14:03:11 2026 +0000

    My first scripts
```

The long number is the commit's **hash**: its unique ID. The first 7 characters are
enough to name it (`3f9a1c2`). `HEAD` means "the commit you're on now". Press **q**
if the log fills the screen.

**Good messages** say what changed, short and clear: `Add a party script`,
`Fix the typo in the greeting`. Future you will be reading them!

## Change, compare, save again

Open `hello.sh` in nano and change a line, or add one. Then:

```bash
git status            # "modified: hello.sh"
git diff              # exactly what changed
```

`git diff` shows the lines you removed with a `-` (in red) and the lines you added
with a `+` (in green). Happy with it? Commit it:

```bash
git add hello.sh
git commit -m "Ask for a favourite song"
git log --oneline     # one line per commit: now there are two
```

Shortcut: `git commit -am "message"` adds **and** commits every file git already
knows that changed. (It doesn't add new files: those still need `git add`.)

## Time travel

```bash
git restore hello.sh            # throw away changes you haven't committed yet
git show 3f9a1c2                # what did that commit change? (use a hash from your log)
git log -p hello.sh             # every change ever made to this file
git restore --source=3f9a1c2 hello.sh   # bring back the file as it was in that commit
```

After bringing an old version back, it shows as changed in `git status`: commit it to
keep it. Nothing is ever lost: the newer commits are still there in `git log`.

## Files git should never keep

A file called `.gitignore` lists names git should ignore: passwords, huge files,
things programs create by themselves. The pet has one: `cat ~/pi-pet/.gitignore`.
Never commit passwords or anything private.

## Cheat sheet

| Command | Does |
|---|---|
| `git status` | what's going on? |
| `git diff` | what exactly changed? |
| `git add FILE` | put a file in the box |
| `git commit -m "..."` | save a snapshot |
| `git log --oneline` | the history |
| `git restore FILE` | throw away changes since the last commit |
| `git show HASH` | what one commit changed |

Your history is safe from mistakes now, but not from a broken SD card. Next: put a copy
on GitHub, and work on the pet's code **together** with someone else, in
[Mission 13](13-teamwork.md).

**You learned:** repositories, commits, staging, `status`, `diff`, `log`, `show`,
`restore`, time travel, good commit messages, `.gitignore`.

**Go further:** Software Carpentry,
[Version Control with Git](https://swcarpentry.github.io/git-novice/), episodes 1 to 6
(from "Automated Version Control" to "Ignoring Things"). And MIT's Missing Semester,
[Version Control (Git)](https://missing.csail.mit.edu/2020/version-control/), which shows
how git works inside.
