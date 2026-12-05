# Mission 11 · Your network

**Goal:** understand how your Pi talks to other computers. Only explore networks you
own or have permission to look at, like your home network.

Every device on a network has an **IP address**:

```bash
hostname -I            # the Pi's addresses
ip addr                # all network interfaces: lo (itself), eth0 (cable), wlan0 (Wi-Fi)
ip route               # "default via ..." is your router
```

Is someone there? `ping` sends a tiny message and times the answer:

```bash
ping -c 4 192.168.1.1          # your router (use the address from `ip route`)
ping -c 4 raspberrypi.com      # a website: the name becomes an IP first (DNS)
```

Which programs on the Pi are listening for connections?

```bash
sudo ss -tlnp
```

Spot `sshd` (port 22: SSH), `mpd` (6600: music remotes) and `pisugar-server` (8421: its web page).

Fetch a web page without a browser:

```bash
curl -s https://example.com | head
```

**Challenges**
- From your laptop, `ping pi-pet.local`. What's its IP?
- Which network is the Pi on right now? `nmcli device status`
- Start the hotspot from the e-ink menu, connect your phone, and look at `ip addr` again.
  What's new?

**You learned:** IP addresses, interfaces, routes, DNS, ports, `ping`, `ip`, `ss`, `curl`.
