# Mission 14 · Your network

**Goal:** understand how your Pi talks to other computers, and how SSH, the way you've
been getting in since hatch day, really works. Only explore networks you own or have
permission to look at, like your home network.

**You'll need:** [Mission 04](04-pipes.md) (pipes), [Mission 07](07-dj.md) (servers and
ports).

## Addresses

Every device on a network has an **IP address**: a number other computers use to
find it, like a house number. At home they usually look like `192.168.1.42`.
Your router (the Wi-Fi box) hands them out.

```bash
hostname -I
```

The Pi's addresses, nothing else. (Capital `-I`! Small `-i` is different.)

```bash
ip addr
```

The full story. (Too long? `ip -br addr` shows one short line per interface.) The Pi has several **network interfaces** (ways to connect), each
with a name:

| Name | Is |
|---|---|
| `lo` | "loopback": the Pi talking to itself. Always `127.0.0.1` |
| `eth0` | the Ethernet cable socket |
| `wlan0` | Wi-Fi |

Look for the line starting with `inet` under `wlan0`: `inet 192.168.1.42/24`. That's
its address. (`/24` means the first three numbers are the network's, and the last
one is the device's own.) `state UP` means it's connected.

```bash
ip route
```

The **routes**: where the Pi sends things. The line `default via 192.168.1.1` is the
important one: anything that isn't on your home network (the whole internet!) goes
through your **router**, at that address.

## Is anyone there?

`ping` sends a tiny message and times how long the answer takes:

```bash
ping -c 4 192.168.1.1          # your router (use the address from `ip route`)
```

`-c 4` means "4 times" (without it, it goes on until Ctrl+C). Each line shows
`time=3.2 ms`: the answer took 3.2 milliseconds. At the end:
`4 packets transmitted, 4 received, 0% packet loss`. All came back!

```bash
ping -c 4 raspberrypi.com      # a website
```

Computers only understand numbers, so first the name has to become an IP address.
That's **DNS**, the internet's phone book: the line at the top shows the address it found.
Notice the times: the internet is much further away than your router.

## Who's listening?

Programs that wait for connections from other computers **listen** on a **port**: a
numbered door on the IP address. One address, thousands of doors.

```bash
sudo ss -tlnp
```

`ss` shows "sockets" (connections). The letters: `t` TCP connections, `l` only the
ones listening, `n` show numbers instead of names, `p` show which program.

In the `Local Address:Port` column, find:

| Port | Program | For |
|---|---|---|
| 22 | `sshd` | SSH: how your laptop logs in |
| 6600 | `mpd` | music remote controls |
| 8421 | `pisugar-server` | the battery's web page |
| 8423 | `pisugar-server` | the battery's command door (used in [Mission 06](06-first-script.md)!) |

`0.0.0.0` or `*` means "anyone on the network can connect". `127.0.0.1` means "only
programs on the Pi itself".

## The web, without a browser

```bash
curl wttr.in
```

The weather, for the terminal! `curl` downloads a web page and prints it. That site
sends text made for terminals. Most sites send **HTML**, the language of web pages,
which is what a browser sees before it draws anything:

```bash
curl -s https://example.com | head
```

`-s` is "silent" (no progress bar), and `head` keeps the first 10 lines.

## SSH, explained

You've typed `ssh yourname@...` since hatch day. Here's what it does. **SSH** ("secure
shell") gives you a terminal on another computer, over the network, with everything
**encrypted**: anyone watching the Wi-Fi sees only scrambled bytes, not your commands or
your password. On the Pi, the server `sshd` waits on port 22 (you saw it in `ss`).

**The fingerprint question.** The very first time, SSH asked:

```
The authenticity of host '192.168.1.42' can't be established.
ED25519 key fingerprint is SHA256:Yx3...
Are you sure you want to continue connecting (yes/no)?
```

Every SSH server has its own key, and the **fingerprint** is a short summary of it, like
an ID card. When you typed `yes`, your laptop saved it in a file called `known_hosts`.
From then on, it checks the ID every time: if a different computer ever answers at that
address, SSH refuses and shows a big warning. (That's the *REMOTE HOST IDENTIFICATION
HAS CHANGED* message from [Mission 15](15-a-fixed-address.md).)

### A key instead of a password

Typing the password every time is slow, and a password can be guessed. A **key pair**
is better: two matching files. The **private key** stays on your laptop, always. The
**public key** goes on the Pi. When you connect, the laptop proves it has the private
key without ever sending it.

**1. Make the pair, on your laptop** (Windows PowerShell or Mac Terminal, not on the Pi;
the pet can't hear these, it only tastes what you type on the Pi):

```bash
ssh-keygen -t ed25519
```

Press Enter for the place it suggests. It asks for a **passphrase**: a password that
protects the private key if someone ever gets your laptop. Recommended, but empty is
allowed. It makes two files in the `.ssh` folder of your laptop's home:
`id_ed25519` (private: **never** share or copy it anywhere) and `id_ed25519.pub`
(public: fine to share).

**2. Give the public key to the Pi.** Still on the laptop. On a **Mac**:

```bash
ssh-copy-id yourname@pi-pet.local
```

On **Windows** (PowerShell), which doesn't have `ssh-copy-id`:

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh yourname@pi-pet.local "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

It asks for your Pi password one last time. (If `pi-pet.local` doesn't work, use the
Pi's IP address instead, here and below.)

**3. Try it:** `ssh yourname@pi-pet.local`. No password! (Or just the passphrase, if you
set one.) On the Pi, look at what happened:

```bash
ls -l ~/.ssh
cat ~/.ssh/authorized_keys     # your laptop's public key: one long line
```

`authorized_keys` is the list of keys allowed to log in as you. Delete a line and that
laptop needs the password again. In `ls -l ~/.ssh` you may also see `pi-pet-deploy` and
`pi-pet-deploy.pub`: that's the other direction, a key the Pi used to log in to GitHub
and download the pet. Leave them alone.

### Copy files over SSH: scp

`scp` is `cp` across the network ([Mission 02](02-feed-it.md)). From the laptop:

```bash
scp song.mp3 yourname@pi-pet.local:Music/          # laptop → Pi's ~/Music
scp yourname@pi-pet.local:pi-diary.txt .           # Pi → this folder on the laptop
```

The `:` separates the computer from the path on it. Then on the Pi, `mpc update`, and the
song is in your library.

## Challenges

- From your laptop, `ping pi-pet.local` (Windows: `ping -4 pi-pet.local`). Is the IP the same as `hostname -I` on the Pi?
  (The pet shows it too: hold the button, **System › IP address**.)
- Find your phone's IP in its Wi-Fi settings. Which part is the same as the Pi's?
  That's the part that means "this home network".
- `ping -c 3 1.1.1.1` and `ping -c 3 one.one.one.one` reach the same computer. What does
  the second one need first? (Hint: DNS.)
- Open `http://pi-pet.local:8421` in a browser on your laptop. Which port is that?

**You learned:** IP addresses, interfaces, routes, the router, DNS, ports, `ping`,
`ip`, `ss`, `curl`, SSH, fingerprints and `known_hosts`, key pairs, `ssh-keygen`,
`authorized_keys`, `scp`.

**Go further:** MIT's Missing Semester,
[Command-line Environment](https://missing.csail.mit.edu/2020/command-line/), the "Remote
Machines" part (SSH, keys, copying files). Then
[OverTheWire Bandit](https://overthewire.org/wargames/bandit/): a free game played over
SSH, level by level, using everything from Missions 02 to 04. It's the best next step
after the missions.

Next, when you feel ready: [Mission 15](15-a-fixed-address.md), why the Pi's address
can change, and how to make it stay the same.
