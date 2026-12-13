"""The `pet` command.

For you:
    pet                      how is your pet? (face, stats, what to try next)
    pet name Mochi           give it a name
    pet learned              every command it has tasted
    pet tips                 commands to try next
    pet mission              which mission you're on, and what's left in it
    pet badges               achievements
    pet revive CODE          rescue it when it faints

For the device:
    pet button single|double|long   what the PiSugar button runs (you can run it too!)
    pet screen                      run the e-ink screen (normally systemd does this)
    pet preview [DIR]               draw every screen to PNG files (works on a laptop)
    sudo pet pisugar-setup          point the PiSugar button at `pet button`
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional

from pipet import config, events, pisugar
from pipet.pet import achievements, missions, model
from pipet.pet.rules import load_curriculum, load_rules
from pipet.pet.state import PetState

REPLY_WAIT_SECONDS = 4


def _state(rules: Optional[dict] = None) -> Optional[PetState]:
    """The pet as the screen last saved it, or None if there isn't one (yet)."""
    try:
        return PetState.from_dict(json.loads(config.STATE_FILE.read_text()), rules or load_rules())
    except (OSError, ValueError, TypeError):
        return None


def _bar(value: float, width: int = 10) -> str:
    """72 -> '███████░░░'."""
    full = round(width * max(0, min(100, value)) / 100)
    return "█" * full + "░" * (width - full)


# --- for her ------------------------------------------------------------------------

def cmd_status(_args) -> None:
    from pipet.pet import mood
    from pipet.pet.faces import FACES
    from pipet.pet.sources import VitalsReader
    rules, curriculum = load_rules(), load_curriculum()
    st = _state(rules)
    if st is None:
        print("No pet yet! Is the screen running?  systemctl status pet-screen")
        return
    if not st.hatched:                  # this very command hatches it if the Pi is on Wi-Fi
        from pipet.ui.system import ip_addresses
        if mood.wifi_address(ip_addresses()):
            print(f"\n   {FACES['egg_hatching']}    An egg! You just typed a command: look at the screen, it's hatching.\n")
        else:
            print(f"\n   {FACES['egg']}    An egg! It hatches once the Pi is on Wi-Fi:")
            print("              sudo raspi-config  ->  System Options  ->  Wireless LAN\n")
        return
    vitals = VitalsReader().read(pisugar.battery())
    m = mood.current(st, rules, curriculum, time.time(), vitals)
    lvl = model.level(st, rules)
    print(f"\n   {m.face}    {st.name} · level {lvl}")
    print(f"              \"{m.speech}\"\n")
    for name, stat in rules["stats"].items():
        percent = 100 * st.stats.get(name, 0) / stat["max"]
        print(f"   {name:<5} {_bar(percent)} {percent:3.0f}%")
    nxt = model.xp_to_next(st, rules)
    print(f"   xp    {st.xp}" + (f"  ({nxt} more for level {lvl + 1})" if nxt else "  (max level!)"))
    print(f"   knows {len(st.known)} commands · {len(st.achievements)} badges")
    print(f"\n   {missions.where(st, missions.load_missions())}  → pet mission")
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
    rules, curriculum = load_rules(), load_curriculum()
    st = _state(rules) or PetState.newborn(rules, time.time())
    crave = model.cravings(st, rules, curriculum, 8)
    if not crave:
        print("It has tasted everything unlocked so far. Level up, or do your next mission (pet mission)!\n")
    for c in crave:
        print(f"  {c['name']:<10} {c['hint']}\n  {'':<10} try: {c['try']}\n")
    print(f"  {missions.where(st, missions.load_missions())}  → pet mission")


def cmd_mission(_args) -> None:
    """Every mission, ticked off, and what's left in the one you're on."""
    every = missions.load_missions()
    st = _state() or PetState.newborn(load_rules(), time.time())
    done, now = missions.finished(st, every), missions.current(st, every)
    print()
    for m in every:
        mark = "✓" if m.number in done else "→" if m is now else "·"
        extra = "  (advanced, whenever you're ready)" if m.optional else ""
        print(f"  {mark} {m.label}{extra}")
    print()
    if now is None:
        print("  You did them all! Mission 15 is there when you're ready, and then:")
        print("  make up your own. Change the pet, write scripts, build something.\n")
        return
    print(f"  Now: Mission {now.label}")
    goal = missions.goal(now)
    if goal:
        print(f"  {goal}")
    print(f"  Still to try: {', '.join(missions.describe(i) for i in missions.missing(st, now))}")
    print(f"\n  Read it:    less {now.short_path}")
    print(f"  On GitHub:  {missions.GITHUB}{now.file}")
    print("\n  Stuck? man <command>, or read ~/pi-pet/docs/06-recovery.md. Errors are normal!\n")


def cmd_badges(_args) -> None:
    st = _state()
    earned = st.achievements if st else {}
    for badge in achievements.ACHIEVEMENTS:
        print(f"  {'★' if badge.key in earned else '·'} {badge.title}")


def _request(text: str) -> None:
    """Ask the screen (the only one allowed to change the pet) to do something, wait for its answer.

    The screen answers by saving a "said" (or "revived") event in state.json, stamped
    with the time it handled the request: anything older isn't our answer.
    """
    rules, sent_at = load_rules(), time.time()
    if not events.send("cmd:" + text):
        sys.exit("The pet's screen isn't running, so it can't hear you.\n"
                 "Check:  systemctl status pet-screen")
    deadline = sent_at + REPLY_WAIT_SECONDS
    while time.time() < deadline:
        time.sleep(0.1)
        reply = _reply_since(_state(rules), sent_at)
        if reply:
            print(reply)
            return
    print("No answer from the screen. Is it busy? Try again in a moment.")


def _reply_since(st: Optional[PetState], sent_at: float) -> Optional[str]:
    ev = st.last_event if st else None
    if not ev or ev.get("at", 0) < sent_at:              # older: an answer to something else
        return None
    if ev.get("kind") == "said":
        return ev.get("detail", "")
    if ev.get("kind") == "revived":
        return "You saved me! Thank you!!"
    return None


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
    App(EpdDisplay(), MpdPlayer(), RealSystem(uid=user.pw_uid), PetEngine(owner=owner)).run()


def cmd_preview(args) -> None:
    from pipet.ui.preview import render_all
    out = Path(args.dir)
    count = render_all(out)
    print(f"Saved {count} screens in {out.resolve()}/")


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
    sub.add_parser("mission", aliases=["missions"], help="which mission you're on").set_defaults(fn=cmd_mission)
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
    sub.add_parser("pisugar-setup", help="configure PiSugar buttons").set_defaults(fn=cmd_pisugar_setup)
    args = p.parse_args(argv)
    try:
        (args.fn if args.cmd else cmd_status)(args)
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
