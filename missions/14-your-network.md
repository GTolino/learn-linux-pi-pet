# Mission 14 · Your network

**Goal:** understand how your Pi talks to other computers. Only explore networks you
own or have permission to look at, like your home network.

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

The full story. The Pi has several **network interfaces** (ways to connect), each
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
curl -s https://example.com | head
```

`curl` downloads a web page and prints it. You see what a browser sees before it
draws it: **HTML**, the language of web pages. `-s` is "silent" (no progress bar), and
`head` keeps the first 10 lines.

Try `curl wttr.in`: the weather, for the terminal!

## Challenges

- From your laptop, `ping pi-pet.local`. Is the IP the same as `hostname -I` on the Pi?
  (The pet shows it too: hold the button, **System › IP address**.)
- Find your phone's IP in its Wi-Fi settings. Which part is the same as the Pi's?
  That's the part that means "this home network".
- `ping -c 3 1.1.1.1` and `ping -c 3 one.one.one.one` reach the same computer. What does
  the second one need first? (Hint: DNS.)
- Open `http://pi-pet.local:8421` in a browser on your laptop. Which port is that?

**You learned:** IP addresses, interfaces, routes, the router, DNS, ports, `ping`,
`ip`, `ss`, `curl`.

Next, when you feel ready: [Mission 15](15-a-fixed-address.md), why the Pi's address
can change, and how to make it stay the same.
