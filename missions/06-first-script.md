# Mission 06 · Your first script

**Goal:** write your own program, make it runnable, run it, and teach it to decide
things.

**You'll need:** [Mission 02](02-feed-it.md) (nano), [Mission 05](05-install-programs.md)
(users and groups).

A **script** is a text file full of commands. Instead of typing them one by one,
you run the file and the computer types them for you.

```bash
mkdir -p ~/bin      # a folder for your programs (-p: no error if it's already there)
cd ~/bin
nano hello.sh       # the editor from Mission 02
```

Type this into nano:

```bash
#!/bin/bash
# My first script. Lines starting with # are comments: the computer skips them.

name=$(whoami)
echo "Hi $name! Today is $(date +%A)."
echo "The Pi has been on for: $(uptime -p)"
```

What the lines mean:

| Line | Does |
|---|---|
| `name=$(whoami)` | runs `whoami` and keeps its answer in a **variable** called `name`. `$( )` means "run this command and put its output here". No spaces around `=`! |
| `echo "Hi $name! ..."` | prints the text. `$name` is replaced by the value, and `$(date +%A)` by today's day name (`+%A` asks `date` for just the weekday) |
| `$(uptime -p)` | `uptime` says how long the Pi has been on. `-p` makes it "pretty": `up 2 hours, 5 minutes` |

Save with **Ctrl+O** then Enter, quit with **Ctrl+X**. Now run it:

```bash
./hello.sh
```

*Permission denied!* A new file isn't allowed to run until you say so. Look:

```bash
ls -l hello.sh       # -rw-r--r--
```

Those letters are **permissions**: `r` read, `w` write (change), `x` execute (run).
There are three groups of them, and `-` means "not allowed":

```
-  rw-  r--  r--
│   │    │    └── everyone else: can read
│   │    └─────── your group: can read
│   └──────────── you: can read and write, but not run
└──────────────── - means a file (d would be a folder)
```

"You" is the file's **owner**, and "your group" is its **group**: the users and groups
from Mission 05. `ls -l` shows both, right after the permissions. Look at a file that
isn't yours:

```bash
ls -l /etc/hostname     # owner root: you can read it, but not change it
```

That's why changing it needs `sudo`. On a folder, `x` means "allowed to go in" (`cd`).

`chmod` ("change mode") changes them. `+x` means "add execute":

```bash
chmod +x hello.sh
ls -l hello.sh       # -rwxr-xr-x   now it has x
./hello.sh
```

It works! Your pet earns **Ran your own script**.

`./` means "in this folder". The first line, `#!/bin/bash`, tells Linux which
program reads the file (bash, the same one you type into).

## Make it do more

Open it again (`nano hello.sh`) and add these lines at the end:

```bash
read -p "What's your favourite song? " song
echo "Nice, $song is a great choice."

for i in 1 2 3; do
  echo "Feeding the pet, spoonful $i"
  sleep 1
done
```

- `song` is a **variable**: a name for a value. `$song` gets the value back.
- `read` waits for you to type something.
- `for ... do ... done` is a **loop**: it repeats the lines inside.

## Make it decide: if

Remember exit codes ([Mission 01](01-say-hi.md))? 0 means "it worked". `if` runs a
command, looks at its exit code, and picks what to do next. Add this to the end:

```bash
if ls ~/Music/*.mp3 > /dev/null 2> /dev/null; then
  echo "You have music!"
else
  echo "No mp3 files yet. Mission 07 shows how to add some."
fi
```

- `ls ~/Music/*.mp3` works (exit code 0) only if there's at least one mp3 file.
- `> /dev/null 2> /dev/null` hides everything `ls` prints, both the list and the errors
  ([Mission 04](04-pipes.md)): you only care about the exit code here.
- `then` is what runs when it worked, `else` when it didn't, and `fi` ("if" backwards)
  ends it.

There's a command made just for asking questions in `if`: `[ ]`. `[ -e file ]` asks
"does this file exist?", `[ "$song" = "Daft Punk" ]` asks "are these the same?". The
spaces inside the brackets matter.

**Challenges**
- A script `~/bin/party.sh` that shows a `figlet` banner (Mission 05), a `fortune`, and
  the battery: `echo "get battery" | nc -q 1 127.0.0.1 8423`
- A script that counts your songs: `find ~/Music -type f | wc -l`
- Log out and in again (or SSH in again), then type just `hello.sh`, without `./`.
  It works from any folder now, because your `~/bin` folder is in your **PATH**: the
  list of folders Linux looks in for commands. See it: `echo $PATH`

- Make `hello.sh` say "Good morning" or "Good evening": `date +%H` gives the hour, and
  `[ "$(date +%H)" -lt 12 ]` asks "is it less than 12?".

**You learned:** scripts, `#!`, permissions, owners and groups, `chmod`, variables,
`read`, loops, `if`, exit codes in scripts, PATH.

**Go further:** Software Carpentry, [Loops](https://swcarpentry.github.io/shell-novice/05-loop.html)
and [Shell Scripts](https://swcarpentry.github.io/shell-novice/06-script.html). Then MIT's
Missing Semester, [Shell Tools and Scripting](https://missing.csail.mit.edu/2020/shell-tools/).
