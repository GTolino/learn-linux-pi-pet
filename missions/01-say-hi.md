# Mission 01 · Say hi

**Goal:** open a terminal, meet your pet, give it a name.

**You'll need:** [hatch day](../docs/hatch-day.md) done.

A **terminal** is a window where you talk to the computer by typing instead of
clicking. You type a **command**, press **Enter**, and the computer answers with
text. It sounds old-fashioned, but it's the fastest way to do almost anything
on Linux, and it works the same over the network (SSH) as sitting in front of it.

## Open a terminal

On the desktop press **Ctrl+Alt+T**, or click the black screen icon at the top.
From a laptop, use SSH, like on [hatch day](../docs/hatch-day.md) (step 7).

You'll see something like this:

```
yourname@pi-pet:~ $
```

That's the **prompt**: the computer waiting for you. It tells you three things:

| Part | Means |
|---|---|
| `yourname` | who you are logged in as (your **user**) |
| `pi-pet` | which computer you're on (its **hostname**; yours may have another name) |
| `~` | which folder you're in. `~` is short for your **home folder** |

The `$` at the end means "your turn". You type after it.

## Meet your pet

1. Type `pet` and press Enter. It prints how your pet is doing: food, fun, level.
2. Give it a name: `pet name` followed by a name, like `pet name Mochi`.
   Watch the e-ink screen: it says hello. (Named it on hatch day already? Skip this,
   or give it a new name.)
3. Now try these, **one at a time**. Press Enter after each one, read what it
   prints, and look at the screen:

   | Command | What it does | What you'll see |
   |---|---|---|
   | `whoami` | "who am I?" | your username |
   | `hostname` | the computer's name on the network | `pi-pet` (or whatever your Pi is called) |
   | `date` | the date and time | something like `Sat  5 Dec 14:03:11 GMT 2026` |
   | `echo hello pet` | **echo** prints back whatever you write after it | `hello pet` |
   | `uname -a` | information about the system | `Linux`, the computer's name, the version of the **kernel** (the heart of Linux), and `aarch64`, the type of processor (a 64-bit ARM chip, like in phones) |

   The `-a` in `uname -a` is an **option** (also called a **flag**): it changes what a
   command does. `-a` means "all". Most commands have options, and they almost always
   start with `-`.

   The other words after a command are **arguments**: what the command works on. In
   `echo hello pet`, `hello` and `pet` are arguments. So every command line has the
   same shape:

   ```
   command  -options  arguments
   uname    -a
   echo               hello pet
   ```

   Forgot the options? Most commands explain themselves with `--help`. Try
   `uname --help`. (Mission 02 shows you the full manual.)

4. Type `pet` again. XP went up! Every new command is a meal for your pet. (FOOD goes
   up too, until it's full: it can eat at most 50 an hour, so spamming doesn't work.)
   `pet learned` lists the commands it has tasted so far.

The `pet` command has a few more tricks: `pet mission` (which mission you're on, and
what's left in it), `pet tips` (what to try next), `pet badges` (your achievements),
`pet --help` (everything it can do).

## Terminal superpowers

You'll use these every day:

| Key | Does |
|---|---|
| **Tab** | Finishes the name you're typing. Press it twice to see all the choices |
| **↑** and **↓** | Scroll through your previous commands, to run one again or fix a typo |
| **Ctrl+C** | Stops the command that's running (or throws away what you typed) |
| **Ctrl+L** | Clears the screen (same as typing `clear`) |
| **q** | Quits programs that fill the screen, like `man`, `less` and `htop` |
| **Ctrl+Shift+C** / **Ctrl+Shift+V** | Copy and paste in the desktop terminal. Plain Ctrl+C means "stop"! |

Try it:
- Type `who`, then press **Tab** twice. It lists every command that starts with `who`.
- Type `date`, press Enter, then press **↑**. Your last command is back, ready to run again.

## Bonus: when things go wrong

Type a command that doesn't exist, like `helo`. The terminal says
`bash: helo: command not found`. What does the pet do?

Every command finishes with a number called the **exit code**. You don't normally
see it, but you can ask for the last one:

```bash
echo $?
```

`$?` is a special **variable** that holds the exit code of the last command.

- `0` means everything went fine.
- Anything else means something went wrong. Each program picks its own numbers.
- `127` always means "command not found".

Scripts and programs use exit codes to decide what to do next (you'll see that in
[Mission 06](06-first-script.md)).

**You learned:** the terminal, the prompt, commands and options, Tab and ↑,
exit codes.

**Go further:** Software Carpentry,
[Introducing the Shell](https://swcarpentry.github.io/shell-novice/01-intro.html), and
MIT's Missing Semester, [The Shell](https://missing.csail.mit.edu/2020/course-shell/)
(the first half).
