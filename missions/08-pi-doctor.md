# Mission 08 · Pi doctor

**Goal:** find out what makes the Pi (and the pet) sick, and how to fix it.

Look at the top bar of the pet's screen: temperature, CPU %, number of processes.
Now:

```bash
htop
```

That's every **process** (running program) on the Pi. Sort by CPU with F6, quit with q.

**Make it work hard.** `yes` prints "y" forever, as fast as it can.
`> /dev/null` throws the output away. `&` runs it in the background:

```bash
yes > /dev/null &
yes > /dev/null &
jobs                   # your background jobs
```

Watch the pet's screen for a few minutes: CPU %, temperature... how does the pet
feel? Look at `htop` again. Now stop them:

```bash
pkill yes              # or: kill %1 %2
```

**More checkups**

```bash
vcgencmd measure_temp       # CPU temperature
vcgencmd get_throttled      # 0x0 = power OK. Anything else = the power supply is too weak
free -h                     # memory
df -h /                     # how full is the SD card?
uptime                      # how long it's been on, and the load
ps aux | wc -l              # how many processes
```

**Challenges**
- Find the process ID (PID) of the pet's screen: `pgrep -a -f "pet screen"`
- Fill the SD card a bit (`fallocate -l 500M ~/big.file`), check `df -h`, then
  delete it (`rm ~/big.file`). Careful: never fill it completely!

**You learned:** processes, PIDs, `htop`, `kill`, background jobs, the Pi's vitals.
