# Mission 13 · Teamwork on GitHub

**Goal:** put your work on GitHub, then work on the pet's code together with someone
else: remotes, push and pull, branches, pull requests, issues, reviews and comments.

**You'll need:** [Mission 12](12-git.md) (commits), [Mission 11](11-draw-a-face.md) (your face).

The pet's code has a home on GitHub:
**[github.com/GTolino/learn-linux-pi-pet](https://github.com/GTolino/learn-linux-pi-pet)**.
It's **public**: anyone can read it. To change it, you need to be invited. The person
who gave you this Pi will invite you. You'll get an email and a notification on
GitHub: click **Accept invitation**.

From then on, you both work on the pet. Every change gets read by the other person
before it goes in. That's exactly how software teams and open-source projects work,
all over the world.

## How a team works

- **`main`** is the version that works. It's what runs on your Pi.
- New work never goes straight into `main`. You do it on a **branch**: your own copy
  of the code, where you can try things without breaking anything.
- When it's ready, you open a **pull request** (a **PR**): "please pull my branch
  into `main`". The other person **reviews** it: reads it, comments, asks for changes
  or approves. Then it's **merged** into `main`.

```
main               ●───────●─────────────────●    always works
                            \               /
feature/my-face              ●─────●──────●       your branch: try things here
                              commits    pull request → review → merge
```

There are two kinds of change:
- a **feature**: something new (a face, a sound, a screen). Branch name: `feature/...`
- a **fix**: something broken that you repair. It usually starts with an **issue**
  (a bug report). Branch name: `fix/...`

## 1. Your own repository on GitHub

Your scripts from [Mission 12](12-git.md) are safe from mistakes, but not from a broken
SD card. Put a copy on GitHub. This is also how the Pi learns to log in as you, which
you need for everything after it.

**a. Let the Pi log in to GitHub (once).** GitHub doesn't accept your password
from git. Its own tool, `gh`, sets up a safe key for you:

```bash
sudo apt install gh
gh auth login
```

It asks a few questions. Pick these with the arrow keys and Enter:

| Question | Answer |
|---|---|
| What account? | **GitHub.com** |
| Preferred protocol? | **HTTPS** |
| Authenticate Git with your GitHub credentials? | **Yes** |
| How would you like to authenticate? | **Login with a web browser** |

It shows a code like `ABCD-1234`. On any computer or phone, open
[github.com/login/device](https://github.com/login/device), type the code and
allow it. (If the Pi's browser doesn't open by itself, that's fine.) Check it
worked: `gh auth status`.

**b. Make an empty repository on GitHub.** On github.com, click **+** (top right)
→ **New repository**:
- Name: `my-scripts`
- **Private** (only you can see it)
- Leave **Add a README** *unticked*. It has to be empty, because your Pi already has
  the history, and GitHub's first commit would get in the way.

Click **Create repository**. GitHub shows its address, ending in `.git`.

**c. Connect them: add a remote.**

```bash
cd ~/bin
git remote add origin https://github.com/YOURNAME/my-scripts.git
git remote -v
```

A **remote** is another copy of the repository. `origin` is the nickname everybody
uses for the main copy online. `git remote -v` lists your remotes.

**d. Push: upload your commits.**

```bash
git push -u origin main
```

`push` sends your commits to `origin`. `-u` makes git remember that your `main`
goes to `origin`'s `main`, so next time a plain `git push` is enough.

Refresh the page on GitHub: your scripts are there! Click the clock icon
(**commits**) to see your history online.

### Pull: the other direction

Change a file on GitHub's website: open it, click the pencil, change a line, then
**Commit changes**. Now GitHub has a commit your Pi doesn't. Get it:

```bash
git pull
git log --oneline     # the commit you made on the website is here now
```

`pull` downloads the new commits and updates your files.

**The habit:** `git pull` before you start, `git push` when you stop.

## 2. Use your own GitHub account on the pet (once)

Your `~/pi-pet` is already connected to GitHub, but **read-only**: it has a key that
can download new versions of the pet (`./scripts/update.sh`) and nothing else. To share
your own changes, git has to use **your** account:

1. Make a free account on [github.com](https://github.com) if you don't have one yet
   (Mission 12), and send your username to whoever gave you the Pi. They add you to
   the project (on GitHub: *Settings → Collaborators*). You get an email invitation:
   accept it.
2. Let the Pi log in as you, if you haven't already: `gh auth login` (step 1).
3. Switch your copy to your login:

```bash
cd ~/pi-pet
git remote -v
git remote set-url origin https://github.com/GTolino/learn-linux-pi-pet.git
git config --unset core.sshCommand
git fetch origin
git status
```

- `git remote -v` shows where `origin` points now: `git@github.com:...`, the read-only key.
- `git remote set-url` keeps the same project but uses the `https://` address, which goes
  through your `gh` login instead of the key.
- `core.sshCommand` is the setting that told git to use the read-only key. You don't need
  it any more. (`--unset` removes a setting.)
- `git fetch` downloads what's on GitHub **without changing your files**. (`git pull`
  is `fetch` plus "update my files".)
- `git status` should say `Your branch is up to date with 'origin/main'`. If it says
  `behind`, run `git pull` to get the newest code. (If it refuses because of files you
  changed in Missions 10 and 11: `git stash` puts your changes aside, `git pull`, then
  `git stash pop` brings them back.)

(If `git remote -v` printed nothing at all, use `git remote add origin` with the same
`https://` address instead of `set-url`, then `git branch -u origin/main main`.)

Changed files from Missions [10](10-change-the-rules.md) and
[11](11-draw-a-face.md) show up as `modified`. That's fine: you're about to share one.

## 3. A new feature: your face

Share the face you drew in Mission 11. First, a branch:

```bash
git switch -c feature/my-happy-face
git branch
```

`git switch` moves you to another branch, and `-c` creates it first. Changes you
haven't committed come with you. `git branch` lists your branches, with a `*` next
to the one you're on.

Look at what changed:

```bash
git status
git diff
```

**One pull request = one idea.** If you also changed other files (like `rules.toml`
in Mission 10), don't put them in this one. They stay changed in your folder, just
not in this commit. Share them in their own PR later, or undo them with
`git restore pipet/pet/rules.toml`.

**Check it works** before you share it:

```bash
pet preview ~/preview                  # does it look right?
python3 -m unittest tests.test_pet     # do the tests pass? (OK at the end)
```

**Commit and push:**

```bash
git add pipet/pet/faces.py
git commit -m "Give the happy face new eyes"
git push -u origin feature/my-happy-face
```

The push sends your branch to GitHub. At the end git prints a link like
`Create a pull request for 'feature/my-happy-face' on GitHub by visiting: https://...`

## 4. Open the pull request

Open that link (or go to the repo on GitHub: a yellow box says your branch has
recent pushes; click **Compare & pull request**).

- At the top: **base: `main`** ← **compare: `feature/my-happy-face`**. That reads
  "put my branch into `main`".
- **Title:** short, what it does: `New eyes for the happy face`.
- **Description:** the box already has questions in it: what, why, how you tested
  it. Answer them. Drag a picture from `~/preview` into the box to show the new face!
- **Reviewers** (on the right): pick the other person.

Click **Create pull request**. It gets a number, like **#3**.

(From the terminal, `gh pr create` asks the same questions.)

A PR has three tabs:

| Tab | Shows |
|---|---|
| **Conversation** | the description and everyone's comments, in order |
| **Commits** | the commits on the branch |
| **Files changed** | the diff: exactly what changed, red and green, like `git diff` |

## 5. Reviews and comments

Your reviewer reads it and comments. You get a notification: the bell at the top of
GitHub, and an email.

**Ways to comment:**

| Where | How | For |
|---|---|---|
| **Conversation** tab, the box at the bottom | write, then **Comment** | talking about the whole PR |
| **Files changed** tab, on one line | hover over the line, click the blue **+**, write, then **Add single comment** | a comment about that exact line |
| a **suggestion** | in a line comment, click the **±** icon ("Add a suggestion") and write the line as it should be | proposes a fix. The author clicks **Commit suggestion** to accept it |
| a **review** | in **Files changed**, comment on lines with **Start a review**, then **Review changes** (top right) | sends all your comments at once, with a verdict: **Comment**, **Approve** or **Request changes** |

Comments understand **Markdown**, a simple way to format text:

| Type | Shows as |
|---|---|
| `` `ls -l` `` | a command or code, in `code font` |
| three backticks ```` ``` ```` on a line, the text, then ```` ``` ```` again | a block of code. Perfect for error messages |
| `@username` | mentions someone: they get a notification |
| `#3` | a link to issue or PR number 3 |
| `- [ ] test it on the Pi` | a checklist with tick boxes |
| a picture dragged in | the picture |

**Good comments** are kind and exact. "The face is too wide: it covers the food bar in
the preview" helps much more than "it's broken". And asking a question is always fine:
"Why did you change this number?"

**Answering a review:**
- They asked for a change? Make it on the Pi, commit, and `git push` (just `git push`
  now). The PR updates by itself, so you never need a new one.
- Reply to each comment: "Done!", or explain why you'd rather not.
- When a comment is sorted out, click **Resolve conversation**.

From the terminal: `gh pr view --comments` reads the comments on your branch's PR,
and `gh pr comment --body "Fixed, thanks!"` adds one.

**You review too!** When the other person opens a PR, try it on your own pet:

```bash
gh pr list                           # the open PRs, with their numbers
gh pr checkout 7                     # switch to PR #7's branch
sudo systemctl restart pet-screen    # run their version
```

Then comment and approve (or ask for changes) on GitHub. Go back to the normal
version with `git switch main` and restart the screen again.

## 6. Merge and tidy up

Once the PR is approved, click **Merge pull request**, then **Confirm merge**.
Your face is in `main`! Click **Delete branch**: it's merged, so nothing is lost.

Then on the Pi:

```bash
git switch main
git pull                               # main now has your face
git branch -d feature/my-happy-face    # delete your own copy of the branch
sudo systemctl restart pet-screen
```

`-d` only deletes a branch that's been merged, so it's safe. If it refuses, check that
GitHub says **Merged** on the PR.

## 7. Fix a bug: issues

Found something broken? **Report it first**, in an **issue**: a numbered note on
GitHub that anyone on the team can comment on. Issues are also for ideas
("Wouldn't it be cool if...").

On GitHub: the **Issues** tab → **New issue** → **Bug report** (or **Idea**). The
form asks what you did, what happened, and what you expected. Paste the end of the
pet's log in a code block, it helps a lot:

```bash
journalctl -u pet-screen -n 30
```

The issue gets a number, like **#4**. (From the terminal: `gh issue create`,
`gh issue list`, `gh issue view 4`.)

Then fix it on a new branch, starting from the newest `main`:

```bash
git switch main
git pull
git switch -c fix/4-battery-percent
nano ...                                # fix it, then check it with pet preview and the tests
git commit -am "Show the battery without decimals"
git push -u origin fix/4-battery-percent
```

Open the PR as before, and write **`Fixes #4`** in the description. When the PR is
merged, GitHub closes issue #4 by itself and links the two together.

## Which code is running?

The pet runs whatever is in `~/pi-pet` right now: the branch you're on, after a
restart. `git branch` tells you which one. If the pet stops working after you switch,
`git switch main` and restart the screen. `main` always works.

**Getting the newest `main`** (after a PR is merged, yours or someone else's):

```bash
cd ~/pi-pet
./scripts/update.sh
```

It's `git pull` and a restart, done carefully: it checks nothing is unsaved, shows
what's new, tries the new code on pictures before the real screen, backs up the
pet's brain, and if the new version crashes it puts the old one back by itself.
Read the script: every step is a command from these missions.

## The team rules

1. Never commit straight to `main`. Always a branch and a pull request.
2. `git pull` before you start, `git push` when you stop.
3. One PR = one idea. Small PRs get reviewed faster.
4. Check it works (`pet preview` and the tests) before you push.
5. Never commit passwords or anything private.

## Cheat sheet

| Command | Does |
|---|---|
| `gh auth login` / `gh auth status` | log the Pi in to GitHub (once) / check it |
| `git remote -v` | where are my copies online? |
| `git push` / `git pull` | upload / download commits |
| `git switch -c feature/name` | a new branch for new work |
| `git switch main` | back to the working version |
| `git branch` | which branch am I on? |
| `git push -u origin feature/name` | send a new branch to GitHub (the first time) |
| `git fetch` | download news from GitHub without changing anything |
| `gh pr create` / `gh pr list` | open a PR / list them |
| `gh pr checkout 7` | try someone's PR on your Pi |
| `gh pr view --comments` | read the comments on your PR |
| `gh issue create` / `gh issue list` | report a bug or idea / list them |

**You learned:** GitHub, `gh`, remotes, `push`, `pull`, branches, pull requests, reviews,
comments, suggestions, Markdown, issues, merging, `Fixes #N`, working as a team.

**Go further:** Software Carpentry,
[Remotes in GitHub](https://swcarpentry.github.io/git-novice/07-github.html),
[Collaborating](https://swcarpentry.github.io/git-novice/08-collab.html) and
[Conflicts](https://swcarpentry.github.io/git-novice/09-conflict.html) (what happens when
two people change the same line). And [GitHub Skills](https://skills.github.com/): short
free courses that run inside GitHub itself.
