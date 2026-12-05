# Mission 05 · Install new programs

**Goal:** install programs from the terminal, and find out what `sudo` means.

On your phone you get apps from an app store. Linux had that idea first: a
**package manager** downloads programs, installs them and keeps them up to date.
On Raspberry Pi OS it's called `apt`. (It needs internet.)

Installing changes the whole computer, not just your files, so it needs
**`sudo`** ("superuser do"). `sudo` runs one command as **root**, the
administrator who is allowed to change everything. It asks for your password.

```bash
sudo apt update              # get the newest list of programs (always do this first)
apt search cowsay            # look for a program
sudo apt install cowsay      # install it (press Y if it asks)
cowsay hello pet
which cowsay                 # where did it go?
```

Now a few more. You can install several at once:

```bash
sudo apt install figlet sl fortune-mod lolcat
figlet Mochi                 # BIG letters
sl                           # what happens when you mistype `ls`...
fortune                      # a random saying
fortune | cowsay             # pipes! (Mission 04)
fortune | cowsay | lolcat    # ...in colour
```

Don't want one any more?

```bash
sudo apt remove sl
```

> **Careful with `sudo`.** As root, the computer never says "are you sure?". It does
> exactly what you typed, even if that deletes everything. Never paste a `sudo`
> command from the internet that you don't understand. Read it first, look up each
> part with `man`.

Your pet earns the **Used sudo** badge.

**Challenges**
- `apt show figlet` describes a program. How big is it?
- Find out how many programs are installed: `apt list --installed | wc -l`
- Make the cow say what the Pi's temperature is: `vcgencmd measure_temp | cowsay`

**You learned:** packages, `apt`, `sudo`, root, being careful.
