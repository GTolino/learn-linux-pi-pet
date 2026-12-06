# Mission 08 · Pi doctor

**Goal:** find out what makes the Pi (and the pet) sick, and how to fix it.

Look at the top bar of the pet's screen: temperature, CPU %, number of processes.
Those are the Pi's **vitals**. The pet reacts to them: it looks hot, sick or dizzy
when something is wrong.

## Processes

Every program that's running is a **process**. Each one gets a number, its
**PID** ("process ID"). Even with nothing open, a Linux computer runs a hundred or
more: the pet, the music, the desktop, the network...

```bash
htop
```

`htop` shows them all, live:

| Part | Means |
|---|---|
| Bars at the top, numbered 0 to 3 | the 4 cores of the processor. Full bar = that core is working at 100% |
| `Mem` | memory (RAM) in use, out of about 1 GB |
| `Load average` | how many programs wanted the processor, on average, over the last 1, 5 and 15 minutes. Up to 4 is fine on a Pi with 4 cores |
| `PID` column | the process number |
| `USER` | who it belongs to: you, or `root` (the system) |
| `CPU%` / `MEM%` | how much of the processor and memory it uses |
| `Command` | the program |

Press **F6** (or **>**) to choose what to sort by (pick `PERCENT_CPU`), **F3** (or **/**)
to search, **q** to quit.

## Make it work hard

```bash
yes > /dev/null &
yes > /dev/null &
jobs
```

- `yes` prints "y" forever, as fast as it can. Pointless, but very busy!
- `> /dev/null` throws the output away. `/dev/null` is a special file that eats
  everything you send to it: the Linux bin.
- `&` at the end runs the command **in the background**, so you get the prompt back
  straight away and can keep typing.
- `jobs` lists what you've started in the background from this terminal.

Watch the pet's screen for a few minutes. CPU %, temperature... How does the pet
feel? Look at `htop` again: there they are at the top. Now stop them:

```bash
pkill yes              # stop every process called "yes"
```

Or stop them one at a time: `kill %1` stops background job 1 from `jobs`, and
`kill 1234` stops the process with PID 1234. (`kill` sounds scary, but it just asks
a program to stop. It can only stop your own processes, unless you use `sudo`.)

## More checkups

| Command | Tells you |
|---|---|
| `vcgencmd measure_temp` | the processor's temperature. Under 60°C is relaxed. When it gets too hot (about 80°C) the Pi slows itself down to cool off |
| `vcgencmd get_throttled` | `throttled=0x0` means the power is fine. Anything else: the power supply (or battery) is too weak |
| `free -h` | memory. Look at `available`: how much is still free for new programs. `-h` = "human": MB and GB instead of bytes |
| `df -h /` | "disk free": how full the SD card is. `/` is the main part of the card |
| `uptime` | how long the Pi has been on, how many users are logged in, and the load average |
| `ps aux \| wc -l` | how many processes are running. `ps aux` lists them all, one per line |

`vcgencmd` is a Raspberry Pi tool: it asks the Pi's chip directly.

## Challenges

- Find the PID of the pet's screen: `pgrep -a -f "pet screen"`. (`pgrep` finds
  processes by name, `-a` shows the whole command, `-f` searches the whole command too.)
  Can you find it in `htop` with F3?
- Fill the SD card a bit: `fallocate -l 500M ~/big.file` makes a 500 MB file instantly.
  Check `df -h /` before and after, then delete it with `rm ~/big.file`.
  Careful: never fill the card completely, the Pi gets very confused!
- Open the web browser with a few tabs, then check `free -h`. Who's using the memory in `htop`?

**You learned:** processes, PIDs, `htop`, load, background jobs, `kill`, `/dev/null`,
the Pi's vitals.
