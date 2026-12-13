"""`pet preview`: draw every screen and every mood into PNG files.

Uses the real screen code with fake music, a fake Pi and a pet in a temp folder,
so it works on any laptop. Great for designing faces: change faces.py, run
`pet preview`, look at the pictures.
"""
import random
import tempfile
import time
from pathlib import Path

from pipet import config
from pipet.pet import model, mood
from pipet.pet.engine import PetEngine
from pipet.pet.state import CommandEvent, Event
from pipet.pisugar import Battery
from pipet.ui.app import App
from pipet.ui.display import PreviewDisplay
from pipet.ui.player import DemoPlayer
from pipet.ui.system import DemoSystem

# 2:00 pm today, so the pet isn't asleep in the pictures
NOON = time.mktime(time.localtime()[:3] + (14, 0, 0, 0, 0, -1))


def demo_app(out: Path):
    tmp = Path(tempfile.mkdtemp())
    clock = {"now": NOON}
    engine = PetEngine(tmp / "state.json", tmp / "commands.log", tmp / ".pet",
                       rng=random.Random(4), now=NOON)
    engine.state.name = "Mochi"
    for i, cmd in enumerate(["ls", "cd", "pwd", "cat", "echo", "man", "nano", "mkdir", "cp",
                             "mv", "head", "whoami", "date", "clear", "history", "touch"]):
        model.apply_command(engine.state, CommandEvent(NOON - 86400 * 3 + i * 600, 0, [cmd]), engine.rules)
    engine.state.stats.update(food=72, fun=64)
    engine.state.last_event = None
    engine.state.last_activity_at = NOON - 60
    app = App(PreviewDisplay(out), DemoPlayer(), DemoSystem(), engine, clock=lambda: clock["now"])
    app.refresh_sensors()
    return app, engine, clock


def render_all(out: Path) -> int:
    config.PET_USER = "pi"          # pictures end up in the docs: no real usernames
    app, engine, clock = demo_app(out)
    st = engine.state

    def shot(name, *presses):
        for p in presses:
            app.press(p)
        app.draw(name)

    def menu(name, *path):
        app.message = None
        app.menu.close()
        app.view = "pet"
        app.press("long")
        for label in path:
            for _ in range(60):
                texts, cursor = app.menu.view()[1], app.menu.view()[3]
                if texts[cursor].strip(" •").startswith(label):
                    break
                app.press("single")
            app.press("double")
        app.draw(name)

    def react(kind, detail):
        st.last_event = {"kind": kind, "detail": detail, "at": clock["now"]}

    # moods on the home screen
    shot("01-pet-happy")
    react("new_command", "grep")
    shot("02-pet-new-command")
    react("level_up", "4")
    shot("03-pet-level-up")
    react("confused", "sl")
    shot("04-pet-confused")
    react("combo", mood.merged([Event("achievement", "First redirect >"), Event("mission", "04 Pipes")]))
    shot("04b-pet-mission-done")
    st.last_event = None
    st.stats["food"] = 15
    shot("05-pet-hungry")
    st.stats["food"] = 72
    app.sys.health.temp_c = 74
    app.refresh_sensors()
    shot("06-pet-hot")
    app.sys.health.temp_c = 48
    app.refresh_sensors()
    clock["now"] = NOON + 3 * 3600
    st.music_since = NOON
    st.last_command_at = NOON - 60
    shot("07-pet-bored")
    st.music_since = None
    app.player.pause()
    day = clock["now"]
    clock["now"] = NOON + 9 * 3600 + 15 * 60          # 23:15: it only sleeps at night
    st.last_activity_at = st.last_command_at = clock["now"] - 15 * 60
    shot("08-pet-sleeping")
    clock["now"] = day
    st.fainted, st.stats["food"] = True, 0
    engine.tick(clock["now"], False)
    shot("09-pet-fainted")
    st.fainted, st.rescue, st.stats["food"] = False, None, 72
    st.last_activity_at = clock["now"]
    app.player.toggle()

    # menus and info screens
    menu("10-menu")
    menu("11-pet-menu", "Pet")
    menu("12-pet-stats", "Pet", "Stats")
    menu("13-learned", "Pet", "Learned commands")
    menu("14-try-next", "Pet", "What to try next")
    menu("15-achievements", "Pet", "Achievements")
    menu("16-pi-health", "System", "Pi health")
    menu("17-now-playing", "Now playing")
    menu("18-library", "Library")
    menu("19-ip-address", "System", "IP address")
    menu("24-network", "System", "Network")
    app.sys.batt = Battery(23, True)
    app.refresh_sensors()
    app.menu.close()
    app.message = None
    app.view = "pet"
    shot("20-pet-charging")

    # a brand-new pet is an egg: it says how to connect, the first command hatches it
    st.hatched, st.last_event = False, None
    app.sys.batt = Battery(78, False)
    app.sys.ips = []
    app.refresh_sensors()
    shot("21-egg-no-network")
    app.sys.ips = [("eth0", "192.168.1.42")]
    app.refresh_sensors()
    shot("22-egg-ssh")
    app.sys.ips = [("eth0", "192.168.1.42"), ("wlan0", "192.168.1.77")]
    app.refresh_sensors()
    shot("22b-egg-wifi")
    model.apply_command(st, CommandEvent(clock["now"], 0, ["hostname"]), engine.rules)
    app.refresh_sensors()
    shot("23-hatched")
    return app.display.count
