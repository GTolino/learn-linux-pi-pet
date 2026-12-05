# Mission 06 · Your first script

**Goal:** write your own program, make it runnable, run it.

A **script** is a text file full of commands. Instead of typing them one by one,
you run the file and the computer types them for you.

```bash
mkdir -p ~/bin
cd ~/bin
nano hello.sh
```

Type this into nano:

```bash
#!/bin/bash
# My first script. Lines starting with # are comments: the computer skips them.

name=$(whoami)
echo "Hi $name! Today is $(date +%A)."
echo "The Pi has been on for: $(uptime -p)"
```

Save with **Ctrl+O** then Enter, quit with **Ctrl+X**. Now run it:

```bash
./hello.sh
```

*Permission denied!* A new file isn't allowed to run until you say so. Look:

```bash
ls -l hello.sh       # -rw-r--r--
```

Those letters are **permissions**: `r` read, `w` write, `x` execute (run). There
are three groups of them: for you, for your group, for everyone else. Give it `x`:

```bash
chmod +x hello.sh
ls -l hello.sh       # -rwxr-xr-x   now it has x
./hello.sh
```

It works! Your pet earns **Ran your own script**.

`./` means "in this folder". The first line, `#!/bin/bash`, tells Linux which
program reads the file (bash, the same one you type into).

## Make it do more

Open it again (`nano hello.sh`) and add these lines at the end:

```bash
read -p "What's your favourite song? " song
echo "Nice, $song is a great choice."

for i in 1 2 3; do
  echo "Feeding the pet, spoonful $i"
  sleep 1
done
```

- `song` is a **variable**: a name for a value. `$song` gets the value back.
- `read` waits for you to type something.
- `for ... do ... done` is a **loop**: it repeats the lines inside.

**Challenges**
- A script `~/bin/party.sh` that starts the music (`mpc play`), shows a `figlet`
  banner (Mission 05) and the battery: `echo "get battery" | nc -q 1 127.0.0.1 8423`
- A script that counts your songs: `find ~/Music -type f | wc -l`
- Log out and in again (or SSH in again), then type just `hello.sh`, without `./`.
  It works from any folder now, because your `~/bin` folder is in your **PATH**: the
  list of folders Linux looks in for commands. See it: `echo $PATH`

**You learned:** scripts, `#!`, permissions, `chmod`, variables, `read`, loops, PATH.
