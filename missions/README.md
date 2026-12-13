# Missions

Small adventures, each one teaching something about Linux ([where to start](../docs/your-journey.md)). Do them in any order,
though the numbers are a good path. Every mission feeds your pet!

**Where am I?** Type `pet mission`. It ticks off the missions you've done and lists
what's left in the next one. It works that out from the commands your pet has tasted,
so there's nothing to tick yourself. To read a mission on the Pi:
`less ~/pi-pet/missions/04-pipes.md` (arrows to scroll, `q` to leave). Or read it on
[GitHub](https://github.com/GTolino/learn-linux-pi-pet/tree/main/missions), where it looks nicer.

Stuck? That's part of it. Try `man <command>` or `<command> --help`, search the
error message online, or read [06 Recovery](../docs/06-recovery.md).

| | Mission | You learn |
|---|---|---|
| 01 | [Say hi](01-say-hi.md) | The terminal, `pet`, options and arguments, `--help`, keyboard superpowers, exit codes |
| 02 | [Feed it](02-feed-it.md) | The file tree, paths: `pwd`, `ls`, `cd`, `cat`, `man`; your own files: `nano`, `cp`, `mv`, `rm`, wildcards `*` |
| 03 | [Find its brain](03-find-its-brain.md) | Hidden files, `file`, `head`, `tail -f`, `less`, JSON, Unix time |
| 04 | [Pipes](04-pipes.md) | `\|`, `>`, `>>`, stderr and `/dev/null`, `grep`, `sort`, `uniq`, `wc`, `find`, `grep -r` |
| 05 | [Install new programs](05-install-programs.md) | Users and groups, `id`, `sudo` and root, `apt`, being careful |
| 06 | [Your first script](06-first-script.md) | Scripts, permissions and owners, `chmod`, variables, loops, `if`, PATH |
| 07 | [DJ from the terminal](07-dj.md) | `mpc`, playlists, clients and servers, ports |
| 08 | [Pi doctor](08-pi-doctor.md) | Processes, `htop`, `kill`, signals, Ctrl+Z / `fg`, temperature, `df` / `du` |
| 09 | [Services](09-services.md) | The boot, systemd, system and user services, `systemctl`, `journalctl`, your own timer, cron |
| 10 | [Change the rules](10-change-the-rules.md) | Config files, TOML, backups and `diff`, `~/.bashrc`, `alias`, `source`, your prompt |
| 11 | [Draw a face](11-draw-a-face.md) | Python, your first code change, tests, reading a traceback |
| 12 | [Git](12-git.md) | Git on your own: commits, `diff`, `log`, time travel, `.gitignore` |
| 13 | [Teamwork on GitHub](13-teamwork.md) | GitHub: push and pull, branches, pull requests, issues, reviews and comments |
| 14 | [Your network](14-your-network.md) | IP addresses, `ping`, `ip`, `ss`, DNS; SSH explained: fingerprints, keys, `scp` |
| 15 | [A fixed address](15-a-fixed-address.md) (advanced) | DHCP, MAC addresses, your router (advanced) |
