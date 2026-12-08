# 05 · Getting in

## Three ways in

| How | You need | Good for |
|---|---|---|
| **Desktop** | HDMI screen, keyboard, mouse | Browsing, the file manager, a big terminal |
| **SSH** over Wi-Fi | A laptop on the same Wi-Fi | Typing commands from your own computer |
| **SSH** over the cable | The Ethernet cable from the Pi to your router | When Wi-Fi isn't working |

## SSH

```bash
ssh yourname@pi-pet.local
```

`pi-pet` is the Pi's **hostname** (its name on the network). If `.local` names
don't work on your network, use the IP address instead: on the e-ink screen, hold
the button → **System › IP address**. It shows the exact `ssh` line to type.

The address can change now and then (the router decides). If SSH suddenly can't find
the Pi, check the screen for the new one. To make it stay the same:
[Mission 15](../missions/15-a-fixed-address.md).

![](img/19-ip-address.png)

Tired of typing your password? Make a key on your laptop and copy it over (once):

```bash
ssh-keygen              # on the laptop: press Enter for every question
ssh-copy-id yourname@pi-pet.local
```

## Another Wi-Fi network

The Pi joins the Wi-Fi you gave it on [hatch day](hatch-day.md) by itself. To add
another one (at a friend's house, say):

- **On the desktop:** click the network icon at the top right and pick the network.
- **Without a screen:** connect the Ethernet cable, SSH in, then `sudo raspi-config`
  → *System Options* → *Wireless LAN*.

## The Ethernet cable

Plug it from the Pi into your router. The Pi gets an address by itself, and it
shows as *Cable* on **System › IP address**. Handy when Wi-Fi isn't working.
