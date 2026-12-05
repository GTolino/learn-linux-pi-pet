"""The `pet` command.

For you:
    pet                      how is your pet? (face, stats, what to try next)
    pet name Mochi           give it a name
    pet learned              every command it has tasted
    pet tips                 commands to try next
    pet badges               achievements
    pet revive CODE          rescue it when it faints

For the device:
    pet button single|double|long   what the PiSugar button runs (you can run it too!)
    pet screen                      run the e-ink screen (normally systemd does this)
    pet preview [DIR]               draw every screen to PNG files (works on a laptop)
    pet wifi list                   saved Wi-Fi networks
    sudo pet wifi add [SSID]        save a new network (asks for the password)
    sudo pet wifi forget SSID       remove one
    sudo pet wifi fallback          no known Wi-Fi within a minute? start the hotspot (run at boot)
    sudo pet pisugar-setup          point the PiSugar button at `pet button`
"""
import argparse
import getpass
import json
import os
import sys
import tempfile
import time
from pathlib import Path

from pipet import config, events, net, pisugar
from pipet.pet import model


def _state() -> model.PetState:
    try:
        return model.PetState.from_dict(json.loads(config.STATE_FILE.read_text()))
    except (OSError, ValueError):
        return None


def _bar(value: float, width: int = 10) -> str:
    full = round(width * max(0, min(100, value)) / 100)
    return "█" * full + "░" * (width - full)


# --- for her ------------------------------------------------------------------------

def cmd_status(_args) -> None:
    from pipet.pet import mood
    from pipet.pet.sources import VitalsReader
    st = _state()
    if st is None:
        print("No pet yet! Is the screen running?  systemctl status pet-screen")
        return
    rules, curriculum = model.load_rules(), model.load_curriculum()
    vitals = VitalsReader().read(pisugar.battery())
    m = mood.current(st, rules, curriculum, time.time(), vitals)
    lvl = model.level(st, rules)
    print(f"\n   {m.face}    {st.name} · level {lvl}")
    print(f"              \"{m.speech}\"\n")
    print(f"   food  {_bar(st.food)} {st.food:3.0f}%")
    print(f"   fun   {_bar(st.fun)} {st.fun:3.0f}%")
    nxt = model.xp_to_next(st, rules)
    print(f"   xp    {st.xp}" + (f"  ({nxt} more for level {lvl + 1})" if nxt else "  (max level!)"))
    print(f"   knows {len(st.known)} commands · {len(st.achievements)} badges")
    crave = model.cravings(st, rules, curriculum, 3)
    if crave:
        print("\n   It wants to taste:")
        for c in crave:
            print(f"     {c['name']:<10} {c['hint']:<32} try: {c['try']}")
    print()


def cmd_learned(_args) -> None:
    st = _state()
    if not st or not st.known:
        print("Nothing yet! Run a command, like:  ls")
        return
    for name, info in sorted(st.known.items(), key=lambda kv: -kv[1]["count"]):
        print(f"  {name:<14} ×{info['count']:<5} first: {time.strftime('%d %b', time.localtime(info['first']))}")
    print(f"\n  {len(st.known)} commands")


def cmd_tips(_args) -> None:
    st = _state() or model.PetState()
    rules, curriculum = model.load_rules(), model.load_curriculum()
    crave = model.cravings(st, rules, curriculum, 8)
    if not crave:
        print("It has tasted everything unlocked so far. Level up for more!")
    for c in crave:
        print(f"  {c['name']:<10} {c['hint']}\n  {'':<10} try: {c['try']}\n")


def cmd_badges(_args) -> None:
    st = _state() or model.PetState()
    for key, title in model.ACHIEVEMENTS.items():
        mark = "★" if key in st.achievements else "·"
        print(f"  {mark} {title}")


def _request(text: str) -> None:
    """Ask the screen (the only one allowed to change the pet) to do something, wait for its answer."""
    before = _state()
    before_event = before.last_event if before else None
    if not events.send("cmd:" + text):
        sys.exit("The pet's screen isn't running, so it can't hear you.\n"
                 "Check:  systemctl status pet-screen")
    for _ in range(40):
        time.sleep(0.1)
        st = _state()
        if st and st.last_event != before_event and st.last_event:
            print(st.last_event["detail"] if st.last_event["kind"] == "said" else
                  "You saved me! Thank you!!")
            return
    print("No answer from the screen. Is it busy? Try again in a moment.")


def cmd_name(args) -> None:
    _request("name " + " ".join(args.name))


def cmd_revive(args) -> None:
    _request("revive " + args.code)


# --- for the device -------------------------------------------------------------------

def cmd_button(args) -> None:
    """Called by pisugar-server on every press: pass it to the screen."""
    events.send(args.gesture)


def cmd_screen(args) -> None:
    from pipet.pet.engine import PetEngine
    from pipet.ui.app import App
    if args.demo:
        from pipet.ui.display import PreviewDisplay
        from pipet.ui.player import DemoPlayer
        from pipet.ui.system import DemoSystem
        tmp = Path(tempfile.mkdtemp())
        App(PreviewDisplay(Path(args.demo)), DemoPlayer(), DemoSystem(),
            PetEngine(tmp / "state.json", tmp / "commands.log", tmp / ".pet")).run()
        return
    import pwd
    import signal
    from pipet.ui.display import EpdDisplay
    from pipet.ui.player import MpdPlayer
    from pipet.ui.system import RealSystem
    # `systemctl stop` sends SIGTERM: exit normally, so the display is put to sleep properly.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    user = pwd.getpwnam(config.PET_USER)
    owner = (user.pw_uid, user.pw_gid)
    # (The Wi-Fi hotspot safety net is its own service, pet-hotspot, not part of the screen.)
    App(EpdDisplay(), MpdPlayer(), RealSystem(uid=user.pw_uid), PetEngine(owner=owner)).run()


def cmd_preview(args) -> None:
    from pipet.ui.preview import render_all
    out = Path(args.dir)
    count = render_all(out)
    print(f"Saved {count} screens in {out.resolve()}/")


def cmd_wifi(args) -> None:
    if args.action == "list":
        nets = net.saved_networks()
        for n in nets:
            print(f" {'*' if n.active else ' '} {n.ssid}")
        if not nets:
            print("No saved networks. Add one:  sudo pet wifi add")
        return
    if os.geteuid() != 0:
        sys.exit("Changing Wi-Fi settings needs sudo:  sudo pet wifi " + args.action)
    if args.action == "fallback":
        # What pet-hotspot.service runs at boot: wait for a known network, else start the hotspot.
        print("Wi-Fi:", net.hotspot_if_offline())
    elif args.action == "add":
        ssid = args.ssid or input("Network name (SSID): ").strip()
        if not ssid:
            sys.exit("No network name, nothing changed.")
        # getpass hides what you type, and the password never ends up in your shell history.
        password = getpass.getpass("Password (empty for an open network): ")
        problem = net.password_problem(password)
        if problem:
            sys.exit(problem + " Nothing changed.")
        if not net.add_network(ssid, password):
            sys.exit("Could not save it (nothing changed). Check: nmcli connection show")
        print(f"Saved {ssid!r}. The Pi joins it automatically when it's in range.")
        if input("Join it now? [y/N] ").lower().startswith("y"):
            print("Connected!" if net.connect(ssid) else "Not reachable right now.")
    elif args.action == "forget":
        if not args.ssid:
            sys.exit('Which one?  sudo pet wifi forget "Network name"')
        print(f"Removed {net.forget_network(args.ssid)} saved connection(s).")


def cmd_pisugar_setup(_args) -> None:
    if not pisugar.setup_buttons():
        sys.exit("Some PiSugar settings didn't stick: set them in the web UI, http://<ip>:8421")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="pet", description="Your Linux pet.")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("status", help="how is your pet?").set_defaults(fn=cmd_status)
    n = sub.add_parser("name", help="give your pet a name")
    n.add_argument("name", nargs="+")
    n.set_defaults(fn=cmd_name)
    sub.add_parser("learned", help="commands it has tasted").set_defaults(fn=cmd_learned)
    sub.add_parser("tips", help="commands to try next").set_defaults(fn=cmd_tips)
    sub.add_parser("badges", help="achievements").set_defaults(fn=cmd_badges)
    r = sub.add_parser("revive", help="rescue a fainted pet")
    r.add_argument("code")
    r.set_defaults(fn=cmd_revive)
    b = sub.add_parser("button", help="send a button press to the screen")
    b.add_argument("gesture", choices=["single", "double", "long"])
    b.set_defaults(fn=cmd_button)
    s = sub.add_parser("screen", help="run the e-ink screen")
    s.add_argument("--demo", metavar="DIR", help="fake everything, write frames to DIR")
    s.set_defaults(fn=cmd_screen)
    pv = sub.add_parser("preview", help="render all screens to PNG")
    pv.add_argument("dir", nargs="?", default="preview")
    pv.set_defaults(fn=cmd_preview)
    w = sub.add_parser("wifi", help="list, add or forget Wi-Fi networks")
    w.add_argument("action", choices=["list", "add", "forget", "fallback"])
    w.add_argument("ssid", nargs="?")
    w.set_defaults(fn=cmd_wifi)
    sub.add_parser("pisugar-setup", help="configure PiSugar buttons").set_defaults(fn=cmd_pisugar_setup)
    args = p.parse_args(argv)
    try:
        (args.fn if args.cmd else cmd_status)(args)
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
