# 02 · First boot

Your Pi runs **Raspberry Pi OS**, a version of **Linux** made for the Raspberry Pi.
Linux is an operating system, like Windows or macOS. It runs most of the
internet's servers, every Android phone and lots of gadgets, and almost all of it
can be controlled by typing commands. That's what your pet is here to help you learn.

**The very first time?** There's an egg on the screen: follow [Hatch day](hatch-day.md).
It gets you connected with the cable and hatches your pet. This page is for every
time after that.

## Option A: with a monitor, keyboard and mouse

1. Plug in the HDMI screen, keyboard and mouse, then press the PiSugar button
   (or plug in USB power).
2. Log in with the username and password you were given.
3. **Change the password** to one only you know. Open a terminal (next step) and type:
   ```bash
   passwd
   ```
   It asks for the old password, then the new one twice. Nothing appears while
   you type a password: that's normal, Linux doesn't even show dots.
4. Open a **terminal**: the black-screen icon at the top, or press **Ctrl+Alt+T**.

## Option B: from a laptop (SSH)

SSH lets you type commands on the Pi from another computer. Connect the Pi to
the same network as your laptop (Wi-Fi, or the Ethernet cable to your router),
then on the laptop open a terminal (Windows: *PowerShell*, Mac: *Terminal*):

```bash
ssh yourname@pi-pet.local
```

Type `yes` the first time (it's asking if you trust this computer), then your
password. If `pi-pet.local` isn't found, find the Pi's IP address on the pet's
screen: hold the button → **System › IP address**.
More in [05 Getting in](05-getting-in.md).

## Say hi

In the terminal, type this and press Enter:

```bash
pet
```

That's your pet! Now look at the e-ink screen and type a few more:

```bash
whoami
date
ls
```

Each one is a command the pet has never tasted, so it gets excited and its
FOOD bar goes up. (Still an egg? It hatches once the Pi is on Wi-Fi: see [Hatch day](hatch-day.md).) Give it a name:

```bash
pet name Mochi
```

You've started [Mission 1](../missions/01-say-hi.md). Next: [03 Meet your pet](03-meet-your-pet.md).

## Turning it off

Hold the PiSugar button → **Shut down** → **Yes**. Wait until the screen says
*Goodbye*, then about 15 seconds before switching off the PiSugar. From a terminal:
`sudo poweroff`. Pulling the power while Linux is running can damage the SD card.
