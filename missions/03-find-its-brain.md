# Mission 03 · Find its brain

**Goal:** find where the pet keeps its memories, and watch it eat in real time.

Files and folders whose name starts with a `.` are **hidden**. `ls` doesn't show
them, `ls -a` does.

```bash
cd
ls -a                 # see .local? .bashrc?
cd .local/state/pet
ls -l
```

Two files:

- `commands.log`: what the pet heard. Look at the last few lines: `tail commands.log`.
  Each line is: time (seconds since 1 Jan 1970!), exit code, flags, command names.
- `state.json`: its brain. `cat state.json`. Can you find its name? Its food?
  The commands it knows?

Now watch it live. Open **two** terminals. In the first:

```bash
tail -f ~/.local/state/pet/commands.log
```

In the second, run some commands. Each one appears in the first terminal as soon
as you press Enter. Ctrl+C stops `tail -f`.

**Challenges**
- Convert a time from the log into a date: `date -d @1733412000`
- What happens in the log if you start a command with a space?
- Read the hook that writes the log: `less /etc/pi-pet/pet-hook.bash`

**You learned:** hidden files, `ls -a`, `tail`, `tail -f`, JSON, Unix time.
