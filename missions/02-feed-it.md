# Mission 02 · Feed it

**Goal:** find your way around the files, then make, edit, copy, move and delete your
own. Lots of new commands for your pet.

**You'll need:** [Mission 01](01-say-hi.md).

## The file tree

On Windows there's `C:`, `D:`, and so on. Linux has just **one big tree** of folders.
It starts at `/`, called the **root** (the base of the tree). Everything hangs from it:

```
/                    the root: the top of everything
├── home/            everyone's home folders
│   └── yourname/    yours! also written ~
│       ├── Music/
│       └── pi-pet/  the pet's code
├── etc/             settings for the whole system
├── usr/bin/         most of the programs you run
└── tmp/             temporary files, emptied at every reboot
```

The way to a file is its **path**, with `/` between the folders:
`/home/yourname/Music`. A path that starts with `/` is **absolute** (it starts from the
root). One that doesn't, like `Music`, is **relative**: it starts from the folder you're in now.

## Walk around

Type these one at a time. The text after `#` is a **comment**, an explanation for you:
the terminal ignores everything after `#`, so you can type it or leave it out.

```bash
pwd                 # "print working directory": which folder am I in?
ls                  # "list": what's in this folder?
ls -l               # the "long" list, with details
ls /                # what's at the top of the tree? (ls can look at other folders)
cd /etc             # "change directory": go into /etc
pwd                 # see? you moved
ls                  # lots of files: these are the settings of the whole Pi
cat hostname        # show what's inside a file ("concatenate", see below)
cat os-release      # which Linux is this?
cd ..               # go up one folder (.. means "the folder above")
pwd
cd                  # cd with nothing after it = go back home
```

What you just saw:

- **`ls -l`** shows one file per line:
  ```
  drwxr-xr-x 2 yourname yourname 4096 Dec  5 14:03 Music
  -rw-r--r-- 1 yourname yourname  220 Dec  5 13:50 notes.txt
  ```
  The first letter is `d` for a folder ("directory") and `-` for a file. Then come the
  **permissions** (who can read and change it: [Mission 06](06-first-script.md)), the owner,
  the size in bytes, when it last changed, and the name.
- **`cat`** prints a whole file. The name comes from "concatenate" (join together): give it
  two files and it prints both, one after the other.
- **`/etc/hostname`** is the file the Pi reads at startup to know its own name.
  **`/etc/os-release`** says which Linux this is. Raspberry Pi OS is built on another
  Linux called **Debian**: look for `VERSION_CODENAME`.

## Read the manual

Every command comes with a manual page. Open the one for `ls`:

```bash
man ls
```

Inside the manual:

| Key | Does |
|---|---|
| **Space** / **b** | next page / back a page |
| **↑** **↓** | one line at a time |
| `/word` then Enter | search for *word*. **n** jumps to the next match |
| **q** | quit |

Search for `-a` and find out what it does. Then try `ls --help`: the short version,
printed straight into the terminal.

## Make your own files

Your home folder is yours: nothing you do in it can break the Pi. Make a folder for
notes, and go in:

```bash
mkdir ~/notes       # "make directory": a new folder called notes in your home
cd ~/notes          # go in
touch first.txt     # make an empty file (touch also updates the date of a file that exists)
ls -l               # there it is, size 0
```

### Write in it: nano

**nano** is a text editor that runs inside the terminal. You'll use it a lot: for
notes, scripts, and the pet's settings.

```bash
nano first.txt
```

Type a few lines: commands you liked so far, for example. The bottom two lines are
nano's menu. `^` means **Ctrl**, so `^O` is Ctrl+O:

| Keys | Does |
|---|---|
| **Ctrl+O**, then Enter | save ("write **O**ut") |
| **Ctrl+X** | exit (it asks to save if you haven't) |
| **Ctrl+K** / **Ctrl+U** | cut a line / paste it |
| **Ctrl+W** | search |

Save, exit, and check: `cat first.txt`.

### Copy, move, rename, delete

```bash
cp first.txt copy.txt        # "copy": now there are two
ls
mv copy.txt second.txt       # "move": here it just renames the file
mkdir old
mv second.txt old/           # moves it into the folder old
ls old
cp first.txt old/backup.txt  # copy into a folder, with a new name
rm old/second.txt            # "remove": delete a file
ls old
```

**Careful:** `rm` has **no recycle bin**. A deleted file is gone for good. That's why
it's worth looking with `ls` before you `rm`. To delete a folder and everything in it:
`rm -r old`. Read that twice before pressing Enter, every time.

### Wildcards: many files at once

`*` means "anything". The shell swaps it for every name that matches, *before* the
command runs:

```bash
touch a.txt b.txt c.txt notes.md
ls *.txt            # only the names ending in .txt
echo *.txt          # see? echo just gets the list of names
rm a.txt b.txt c.txt
```

`?` means "exactly one character": `ls ?.txt`. Wildcards work with every command:
`cp *.txt old/` copies all of them at once. That's also why `rm *` is dangerous: it's
"delete everything here".

## Challenges

- What's in `/home`? Why is it (nearly) empty?
- Where do the programs you run live? `which ls` tells you where the `ls` program is.
  Try `which python3` and `which pet` too.
- `cd /`, then `cd home`, then `cd` + your username (`whoami` tells you). Now try
  `cd /home/yourname` in one go, with your username. Relative and absolute paths take
  you to the same place.
- Make `~/notes/ideas.txt` with nano, copy it to `~/notes/ideas-backup.txt`, then rename
  the backup to `ideas-old.txt`. Check with `ls ~/notes`.
- What does `cp -i` do? (`man cp`, then search `/-i`.) Why is it a good idea before
  copying over a file that already exists?

**You learned:** the file tree, paths, `pwd`, `ls`, `cd`, `cat`, `man`, `which`,
`mkdir`, `touch`, `nano`, `cp`, `mv`, `rm`, wildcards `*` and `?`. Check `pet mission`
to see where you are.

**Go further:** Software Carpentry,
[Navigating Files and Directories](https://swcarpentry.github.io/shell-novice/02-filedir.html)
and [Working With Files and Directories](https://swcarpentry.github.io/shell-novice/03-create.html).
