# Mission 02 · Feed it

**Goal:** five new commands for your pet, and find your way around the files.

Linux keeps everything in one big tree of folders starting at `/` (the **root**).
Your home folder is `/home/yourname`, also written `~`.

```bash
pwd                 # "print working directory": where am I?
ls                  # what's here?
ls -l               # ...with details (size, date, permissions)
ls /                # the top of the tree
cd /etc             # go there
ls
cat hostname        # show a file
cat os-release      # which Linux is this?
cd                  # back home (cd with nothing = home)
```

Then read the manual of a command (q to quit, space for the next page,
`/word` to search):

```bash
man ls
```

**Challenges**
- What's in `/home`? Why?
- Which folder has the programs you run? (Hint: `which ls`)
- Make a folder and a file: `mkdir ~/notes`, `cd ~/notes`, `touch first.txt`, `ls`.

**You learned:** the file tree, `pwd`, `ls`, `cd`, `cat`, `man`, `mkdir`, `touch`.
Check `pet tips` for what it wants next.
