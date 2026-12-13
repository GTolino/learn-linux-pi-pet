# Hatch day

There's an egg on the screen. Something is inside, and it's waiting for you.
This page gets you from the box to a hatched pet in about 15 minutes.
It hatches once it's on your Wi-Fi.

(There's a printed version of this page in the box: [print/hatch-day.pdf](print/hatch-day.pdf).)

**You need:** the Pi, the **Ethernet cable** from the box, your home **router**
(the box your Wi-Fi comes from), a **laptop** at home, and the **card** with your
username and password.

## 1. Plug it in

Plug the Ethernet cable into the Pi, and the other end into a free socket on the
back of your router. Use one of the numbered sockets, not the one marked
*WAN* or *Internet*.

Press the PiSugar button to switch it on. The little green light on the Pi
flickers while it starts. That takes about a minute.

## 2. Wait for the egg to talk

![](img/21-egg-no-network.png)

At first it says **No network yet**. When the cable is working, it changes to a
line like this (give it a minute):

![](img/22-egg-ssh.png)

That line is how you reach the Pi from your laptop. Keep it on screen.

## 3. Connect from your laptop

Your laptop has to be on your home Wi-Fi (not a phone hotspot or a guest network).
Open a **terminal**:
- **Windows:** press the Start key, type `PowerShell`, press Enter.
- **Mac:** press Cmd+Space, type `Terminal`, press Enter.

Type the line from the egg exactly, for example:

```bash
ssh yourname@192.168.1.42
```

The first time it asks *Are you sure you want to continue connecting?* Type `yes`.
Then type the password from the card. **Nothing appears while you type a
password**, not even dots. That's normal: type it and press Enter.

You're in! Everything you type now runs on the Pi.

## 4. Change your password

First, a password only you know:

```bash
passwd
```

It asks for the old one (from the card), then the new one twice.

## 5. Give it your Wi-Fi

The egg won't hatch on the cable: it wants Wi-Fi, so you can always reach it
without the cable.

```bash
sudo raspi-config
```

Use the arrow keys and Enter: **System Options** → **Wireless LAN**. If it asks for
a country, pick yours. Then type your Wi-Fi's **name** (exactly, capitals
matter) and its **password**. Finish with the arrow keys → **Finish**.

The Pi 3 only sees **2.4 GHz** Wi-Fi. If your router shows two networks, like
`Home` and `Home-5G`, pick the one without *5G*.

Within a minute the egg notices:

![](img/22b-egg-wifi.png)

(If the Wi-Fi was quick, it may hatch the moment you leave raspi-config: leaving it
counts as a command. Then step 6 is already done. Just type `hostname -I` anyway.)

## 6. Hatch it

Type any command. This one shows the Pi's addresses: one for the cable, one for Wi-Fi.

```bash
hostname -I
```

Look at the screen: **it hatched!**

![](img/23-hatched.png)

Give it a name (up to 12 letters):

```bash
pet name Mochi
```

## 7. Unplug the cable

Type `exit` to leave the Pi, unplug the cable, and wait half a minute. Hold the
PiSugar button to open the menu → **System** → **IP address**. It shows the
`ssh` line for Wi-Fi. Use that one from now on. (In the menu: **tap** = move down,
**double-tap** = choose, **hold** = back. It closes by itself after 30 seconds.)

You did it! Now ask the pet what's next:

```bash
pet mission
```

It lists the missions, the little adventures that teach you Linux, and shows
which one you're on: **Mission 01** to start with. To read it on the Pi:
`less ~/pi-pet/missions/01-say-hi.md` (arrows to scroll, `q` to leave). Read
[03 Meet your pet](03-meet-your-pet.md) to learn what it likes to eat.

> **Good to know:** one day `ssh` may stop working "for no reason", with an error like
> `ssh: connect to host 192.168.1.42 port 22: Connection timed out` (or *No route to
> host*). The Pi is fine: your router gave it a **new address**. Hold the button →
> **System** → **Network** shows the Pi's Wi-Fi address now: use that one. To make the
> address stay the same for good, do [Mission 15](../missions/15-a-fixed-address.md)
> when you feel ready.

## 8. Meet GitHub (optional, 10 minutes)

**GitHub** is a website where people keep code and work on it together. Your pet's
whole code lives there, with every mission. It's public: anyone can read it,
including you, right now, from your phone or laptop:

**[github.com/GTolino/learn-linux-pi-pet](https://github.com/GTolino/learn-linux-pi-pet)**
→ open the `missions` folder. They look nicer there than on the Pi.

Later you'll change the pet's code and share your changes there (Missions 12 and 13).
For that you need your own account. You can make one now:

1. Sign up for free on [github.com](https://github.com). Pick a username you'll be
   happy to keep.
2. Keep your email private: click your picture (top right) → **Settings** →
   **Emails** → tick **Keep my email addresses private**.
3. Send your username to the person who gave you the Pi. They'll invite you to the
   pet's project, so you can work on it together later.

## If something doesn't work

| What happens | Try this |
|---|---|
| The egg says *give me Wi-Fi* after `raspi-config` | The Wi-Fi name or password was wrong, or it's a 5 GHz network. Run `sudo raspi-config` again |
| Still **No network yet** after two minutes | Check both ends of the cable, try another socket on the router. Then hold the button → **System** → **Reboot** |
| `ssh` says *timed out* or *could not resolve* | Is the laptop on your home Wi-Fi? Copy the line from the egg again, every dot and number |
| Later on: `ssh` says *port 22: Connection timed out* or *No route to host* | The Pi got a new address. **System › Network** shows it. [Mission 15](../missions/15-a-fixed-address.md) makes it stay the same |
| `ssh` says *Permission denied* | The password is wrong. Capitals matter, and nothing shows while you type |
| No free socket on the router, or no laptop | Use a TV or monitor instead: [02 First boot, option A](02-first-boot.md). Add your Wi-Fi with the network icon at the top right of the desktop. Then the first command you type in a terminal hatches the egg |
| You forgot the new password | Ask the person who gave you the Pi: it can be fixed from another computer |
