# Mission 15 · A fixed address (advanced)

**Goal:** stop SSH from breaking "for no reason", by making sure the Pi always gets the
same IP address. Do [Mission 14](14-your-network.md) first.

You'll be logging in to your home **router**. It runs the whole family's internet, so
**ask whoever looks after it before you change anything**, and only change the one
setting this mission is about.

## Why SSH stops working

One day `ssh` on your laptop just hangs, and then says:

```
ssh: connect to host 192.168.1.42 port 22: Connection timed out
```

The Pi is fine. It just has a **new address**, and you're knocking on the old door.

Your router hands out addresses with **DHCP**. It doesn't give them away: it
**lends** them, for a few hours or days (the *lease*). When a lease runs out, the Pi asks
again and usually gets the same number back, but not always. A new address is likely:
- after the router restarts (a power cut, an update)
- after the Pi was switched off for a while
- when lots of new devices joined (visitors' phones!)

See your Pi's current lease:

```bash
ip addr show wlan0
```

Look for `valid_lft 85234sec`: the lease runs out in that many seconds (85234 is
about a day). Then the Pi renews it.

Sometimes it's even sneakier: another device got the old number. Then `ssh` reaches
the **wrong computer** and warns `REMOTE HOST IDENTIFICATION HAS CHANGED!`. That warning
protects you. Don't make it go away until you're sure the address is your Pi's.
Sure it's your Pi (the pet's screen shows that address)? Then, on the laptop,
`ssh-keygen -R 192.168.1.42` (your Pi's address) forgets the old ID, and `ssh` asks the
fingerprint question again.

## Three quick ways to find it again

1. **Look at the pet.** Hold the button → **System › Network** shows the Pi's Wi-Fi
   address (and **System › IP address** the exact `ssh` line).
2. **Use its name instead of the number.** The menu shows the Pi's name, like
   `ssh yourname@pi-pet.local`. The `.local` name finds the Pi whatever its address.
   It works on most home networks, but not all.
3. **Ask the router.** It keeps a list of every device it lent an address to. That's
   the next section, and it leads to the real fix.

## Meet your router

On the Pi, find the router's address:

```bash
ip route
```

The line `default via 192.168.1.1` (Mission 14) is the router. The pet shows it too:
**System › Network**, with the Pi's Wi-Fi address and MAC address.

![](../docs/img/24-network.png)

On your laptop, open a web browser and type that address, like `http://192.168.1.1`.
The router's own web page opens and asks for a password. It's often on a sticker
on the router, or the person who looks after the router knows it.

Every router's page looks different. Look for a list called **Connected devices**,
**Attached devices**, **Device list** or **DHCP clients**. Find your Pi in it: by its
**name** (the part before `.local` in the menu's `ssh` line, or `hostname` on the Pi) or by its
**MAC address**.

## MAC address: the Pi's serial number

An IP address can change. A **MAC address** never does: it's built into the Wi-Fi chip,
like a serial number. Six pairs of characters:

```bash
ip link show wlan0
```

After `link/ether` you see something like `b8:27:eb:12:34:56`. (The pet shows it under
**System › Network**.) Routers recognise devices by this, which is exactly what
you need for the fix.

## The fix: reserve an address

Tell the router: "the device with *this* MAC address always gets *this* IP address".
Routers call it **Address reservation**, **Reserved IP**, **Static lease**, **DHCP
binding** or **Fixed IP**. Can't find it? Search the web for your router's model name
plus `DHCP reservation`.

1. Find the setting (usually under *LAN*, *DHCP* or *Network*).
2. Pick the Pi from the list, or type its MAC address.
3. Use the address it has now (from `hostname -I`).
4. Save. Write down what you changed, and where.

Then check it on the Pi:

```bash
sudo reboot
```

Log in again and run `hostname -I`: the same address. It will stay that way now,
even after the router restarts.

**Why at the router and not on the Pi?** The router is the one handing out addresses,
so it never lends yours to another device. If you set an address on the Pi itself, the
router doesn't know it's taken, and one day it can lend the same number to a phone: two
devices, one address, neither works properly.

## Challenges

- Turn the Pi off for a day without a reservation, then check `hostname -I`. Did the
  address change?
- How many devices are in your router's list? Can you tell what each one is?
- Your laptop has a MAC address too. Find it (Windows: `ipconfig /all`, Mac:
  `ifconfig en0`). Is it in the router's list?
- Ask the Pi which devices it has talked to recently: `ip neigh`. Do you recognise the
  router's address and MAC address?

**You learned:** DHCP, leases, MAC addresses, your router's settings page, address
reservations, and why SSH sometimes "randomly" stops working.

**Go further:** [Linux Journey](https://linuxjourney.com), the "Network Config" lessons
(DHCP and how a computer gets its address). And the Raspberry Pi documentation on
[remote access](https://www.raspberrypi.com/documentation/computers/remote-access.html),
which covers finding the Pi's address in more ways.
