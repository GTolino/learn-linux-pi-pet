# Mission 04 · Pipes

**Goal:** connect commands together, and find anything on the Pi. This is Linux's
superpower.

**You'll need:** [Mission 03](03-find-its-brain.md) (the pet's log, `head` and `tail`).

Most Linux commands do **one small job** well: count lines, find words, sort a list.
The magic is that you can connect them, like LEGO bricks, to do big jobs.

## Two new symbols

Normally a command prints its **output** (the text it answers with) on the screen.
You can send that output somewhere else:

| Symbol | Name | Does |
|---|---|---|
| `\|` | **pipe** | sends the output into the **next command**, instead of the screen |
| `>` | **redirect** | saves the output **into a file**. If the file exists, it's replaced! |
| `>>` | redirect (append) | adds the output **at the end** of a file, keeping what was there |

The `|` key is usually next to Enter, next to the left Shift, or on the 1 key, with
Shift (or AltGr). (Reading this in `less`? In the tables, `\|` is just `|`: don't type the
backslash.)

## Try them

Type each line, read the output, then look at the explanation:

```bash
ls /usr/bin | wc -l
```
`ls /usr/bin` lists the programs installed. Instead of printing that huge list, the
pipe hands it to `wc -l`. `wc` means "word count", and `-l` means "count lines".
Answer: how many programs are installed.

```bash
ls /usr/bin | grep py
```
`grep` is a filter: it lets through only the lines that contain the word you give it.
Here: only the programs with `py` in the name (lots of them are Python things).

```bash
cat /etc/os-release | grep NAME
```
The whole file goes into `grep`, which keeps only the lines with `NAME`.
(`grep` is picky: `name` in small letters wouldn't match. `grep -i` ignores upper and lower case.)

```bash
history | tail -5
```
`history` lists every command you've typed. `tail -5` keeps the last 5.

```bash
ls -l / > ~/root-folder.txt
cat ~/root-folder.txt
```
The first line prints nothing! The output went into the file `root-folder.txt` in
your home folder. `cat` shows it.

```bash
echo "first line" > ~/test.txt
echo "second line" >> ~/test.txt
cat ~/test.txt
```
`>` started a new file, `>>` added to the end. Now run the first line again and
`cat` the file: `>` threw away everything that was there.

Your pet loves pipes: bonus food, and a badge for your first pipe and your first
redirect. See your badges with `pet badges`.

## Errors go somewhere else

Try this:

```bash
ls /nope > ~/out.txt
```

The error still appears on the screen, and `out.txt` is empty! A program has **two**
outputs: the normal one (**stdout**, "standard output") and one for errors
(**stderr**, "standard error"). `>` only catches the normal one. `2>` catches the errors:

```bash
ls /nope 2> ~/errors.txt     # nothing on screen
cat ~/errors.txt             # here it is
ls /nope 2> /dev/null        # throw the errors away
```

`/dev/null` is a special file that swallows everything you send it: the Linux
rubbish chute. You'll see `2> /dev/null` a lot. It means "I don't care about the errors".

## Find things

Two ways to search the whole Pi:

```bash
find ~ -name "*.txt"                 # files by NAME: every .txt file in your home
find ~/Music -name "*.mp3" | wc -l   # how many mp3 files you have
grep "food" ~/pi-pet/pipet/pet/rules.toml      # lines with "food" in ONE file
grep -rn "hungry" ~/pi-pet/pipet     # -r = in every file in every folder, -n = line numbers
```

- `find` looks at **names** (and sizes, dates...): "where's that file?"
- `grep -r` looks **inside** files: "which file says that?"

The quotes around `"*.txt"` matter: they stop the shell from swapping `*` for the files
in the folder you're in (the wildcards from Mission 02), so `find` gets the pattern itself.
Searching outside your home, add `2> /dev/null` to hide the *Permission denied* errors:
`find / -name "hostname" 2> /dev/null`.

## Which commands do you use most?

The pet's log knows. This is a long one, five commands in a row:

```bash
cut -f4 ~/.local/state/pet/commands.log | tr ' ' '\n' | sort | uniq -c | sort -n | tail
```

Don't just copy it: **build it up piece by piece.** Run the first part, look at the
output, then press **↑** to get it back, add the next part at the end, and run it again.
(`...` in the table means "what you already have": don't type it.)

| Step | Command | What it does |
|---|---|---|
| 1 | `cut -f4 ~/.local/state/pet/commands.log` | keeps only the 4th column of each line (the command names). `-f` means "field" |
| 2 | `... \| tr ' ' '\n'` | `tr` means "translate": it changes every space into a new line, so `ls grep` becomes two lines |
| 3 | `... \| sort` | sorts the lines alphabetically, so the same names end up next to each other |
| 4 | `... \| uniq -c` | squashes identical neighbouring lines into one, and `-c` counts them. (That's why it needed sorting first) |
| 5 | `... \| sort -n` | sorts again, by number this time (`-n`), smallest first |
| 6 | `... \| tail` | the last 10: your top 10! |

## Challenges

- How many commands has your pet heard in total? (Hint: count the lines of the log.)
- Save your top 10 commands into `~/top10.txt` with `>`.
- Find every command you've typed that used `ls`: `history | grep ls`
- Which files in `~/pi-pet/missions` mention `sudo`? (`grep -l` prints only the file names.)
- Find every folder called `pet` on the whole Pi, without the error messages.

**You learned:** output, `|`, `>`, `>>`, stdout and stderr, `2>`, `/dev/null`, `grep`,
`grep -r`, `find`, `wc`, `sort`, `uniq`, `cut`, `tr`, `history`, and building a long
command one step at a time.

**Go further:** Software Carpentry,
[Pipes and Filters](https://swcarpentry.github.io/shell-novice/04-pipefilter.html) and
[Finding Things](https://swcarpentry.github.io/shell-novice/07-find.html). Then MIT's
Missing Semester, [Data Wrangling](https://missing.csail.mit.edu/2020/data-wrangling/).
