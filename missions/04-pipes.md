# Mission 04 · Pipes

**Goal:** connect commands together. This is Linux's superpower.

`|` (a **pipe**) sends the output of one command into the next one.
`>` (a **redirect**) saves the output into a file (`>>` adds to the end).

```bash
ls /usr/bin | wc -l                       # how many programs are installed?
ls /usr/bin | grep py                     # only the ones with "py" in the name
cat /etc/os-release | grep NAME
history | tail -5                         # your last 5 commands
ls -l / > ~/root-folder.txt               # save it
cat ~/root-folder.txt
```

Your pet loves pipes (bonus food, and an achievement for the first one of each).

**Which commands do you use most?** The pet's log knows:

```bash
cut -f4 ~/.local/state/pet/commands.log | tr ' ' '\n' | sort | uniq -c | sort -n | tail
```

Take it apart: run it piece by piece (first just `cut -f4 ...`, then add `| tr ...`,
and so on) and see what each part does.

**Challenges**
- How many commands has your pet heard in total? (`wc -l`)
- Save your top 10 commands into `~/top10.txt`.

**You learned:** `|`, `>`, `>>`, `grep`, `wc`, `sort`, `uniq`, `cut`, `tr`.
