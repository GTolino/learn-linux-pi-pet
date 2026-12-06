# Mission 05 · Install new programs

**Goal:** install programs from the terminal, and find out what `sudo` means.

On your phone you get apps from an app store. Linux had that idea first: a
**package manager** downloads programs, installs them and keeps them up to date.
On Raspberry Pi OS it's called **`apt`**. A **package** is one program, ready to
install. (It needs internet.)

## sudo: asking to be the boss

Your user can change your own files, but not the rest of the system. Installing a
program changes the whole computer, so it needs **`sudo`** ("superuser do").

`sudo` runs **one** command as **root**: the administrator, who is allowed to change
everything. It asks for **your** password first.

> **When you type your password, nothing appears**: no letters, no dots. That's
> on purpose, so nobody looking can count the letters. Type it and press Enter.

## Install your first program

```bash
sudo apt update
```
Downloads the newest **list** of programs from the internet. It doesn't install
anything yet. Always do this first: otherwise `apt` may look for versions that
don't exist any more.

```bash
apt search cowsay
```
Searches the list. Each result has the package name in green and a description
under it. (No `sudo`: just looking doesn't change anything.)

```bash
sudo apt install cowsay
```
Downloads and installs it. If it asks `Do you want to continue? [Y/n]`, press **Y**
then Enter. (The capital letter is the answer you get if you just press Enter.)

```bash
cowsay hello pet
which cowsay
```
A cow says hello! `which` shows where the program was put: in `/usr/games`.

## A few more

You can install several at once, separated by spaces:

```bash
sudo apt install figlet sl fortune-mod lolcat
```

| Try | What it is |
|---|---|
| `figlet Mochi` | writes in BIG letters made of characters |
| `sl` | what happens when you mistype `ls`... (wait for it, or Ctrl+C) |
| `fortune` | a random saying. Run it a few times |
| `fortune \| cowsay` | pipes! ([Mission 04](04-pipes.md)) The cow says the fortune |
| `fortune \| cowsay \| lolcat` | ...in rainbow colours |

The package is called `fortune-mod` but the command is `fortune`. Names don't
always match: `apt show fortune-mod` tells you more about a package.

Don't want one any more?

```bash
sudo apt remove sl
```

## Keep everything up to date

Every few weeks, update the whole Pi:

```bash
sudo apt update             # the newest list
sudo apt full-upgrade       # install the new versions of everything you have
```

## Be careful with sudo

> As root, the computer never says "are you sure?". It does exactly what you typed,
> even if that deletes everything. Never paste a `sudo` command from the internet
> that you don't understand. Read it first, and look up each part with `man`.

Your pet earns the **Used sudo** badge.

## Challenges

- `apt show figlet` describes a program. How big is it? (Look for `Installed-Size`.)
- How many packages are installed? `apt list --installed | wc -l`
- Make the cow say the Pi's temperature: `vcgencmd measure_temp | cowsay`
- What's this? `cowsay -l`. Now try `cowsay -f dragon hi`

**You learned:** packages, `apt update`, `install`, `remove`, `search`, `show`,
`sudo`, root, being careful.
