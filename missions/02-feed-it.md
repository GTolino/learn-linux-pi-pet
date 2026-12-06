# Mission 02 · Feed it

**Goal:** five new commands for your pet, and find your way around the files.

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

## Challenges

- What's in `/home`? Why is it (nearly) empty?
- Where do the programs you run live? `which ls` tells you where the `ls` program is.
  Try `which python3` and `which pet` too.
- Make a folder and a file:
  ```bash
  mkdir ~/notes       # "make directory": a new folder called notes in your home
  cd ~/notes          # go in
  touch first.txt     # make an empty file (touch also updates the date of a file that exists)
  ls -l               # there it is, size 0
  ```
- `cd /`, then `cd home`, then `cd yourname`. Now try `cd /home/yourname` in one go.
  Relative and absolute paths take you to the same place.

**You learned:** the file tree, paths, `pwd`, `ls`, `cd`, `cat`, `man`, `which`,
`mkdir`, `touch`. Check `pet tips` for what it wants next.
