# 05 · Access & Wi-Fi

## Three ways in

| How | You need | Good for |
|---|---|---|
| **Desktop** | HDMI screen, keyboard, mouse | Browsing, the file manager, a big terminal |
| **SSH** over Wi-Fi or cable | A laptop on the same network | Typing commands from your own computer |
| **SSH over the hotspot** | A laptop or phone, nowhere near a known Wi-Fi | Anywhere |

## SSH

```bash
ssh yourname@pi-pet.local
```

`pi-pet` is the Pi's **hostname** (its name on the network). If `.local` names
don't work on your network, use the IP address instead: on the e-ink screen, hold
the button → **Network › Status & IP address**. It even shows the exact `ssh` line.

![](img/19-network.png)

Tired of typing your password? Make a key on your laptop and copy it over (once):

```bash
ssh-keygen              # on the laptop: press Enter for every question
ssh-copy-id yourname@pi-pet.local
```

## Joining a new Wi-Fi network

The Pi remembers networks and joins them by itself when they're in range.

- **Desktop:** the network icon at the top right.
- **Terminal:**
  ```bash
  sudo pet wifi add          # asks for the name and password
  pet wifi list              # remembered networks (* = connected now)
  sudo pet wifi forget "Old network"
  ```
- Or the menu-based tool: `sudo nmtui`.
- **On the e-ink screen:** **Network › Saved networks** switches between remembered ones.

Behind all of them is **NetworkManager**. Its own command is `nmcli`, try
`nmcli device status` and `nmcli connection show`.

## The hotspot

If the Pi can't find any Wi-Fi it knows within a minute of starting up, it makes
its **own** network called `pi-pet`. The password is on the e-ink screen:
**Network › Status & IP address**. You can also start it by hand from **Network › Start hotspot**.
The program that does this at startup is its own little service: `systemctl status pet-hotspot`.

Connect your laptop or phone to `pi-pet`, then:

```bash
ssh yourname@10.42.0.1
```

There's no internet over the hotspot (the Pi isn't connected to anything else),
but you can do everything on the Pi itself. Add your Wi-Fi with
`sudo pet wifi add`, then reboot, and it joins it.

## The Ethernet cable

Plug it from the Pi into your router. The Pi gets an address by itself
(*Cable IP* on the Network screen). Handy when Wi-Fi isn't set up yet.
