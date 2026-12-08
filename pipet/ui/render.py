"""Drawing the screens. Every function returns a 250x122 black & white image.

This is the best file to start hacking on: change a number, run
`pet preview` on your laptop and look at the PNGs.

Coordinates: (0, 0) is the top-left corner, x grows right, y grows down.
"""
import math
import os
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

from pipet import config
from pipet.pet.faces import FACES
from pipet.pisugar import Battery
from pipet.ui.player import PlayerState

W, H = config.SCREEN_W, config.SCREEN_H
BLACK, WHITE = 0, 255
HEADER_H = 16

# DejaVu is the font on Raspberry Pi OS. On a laptop, point PET_FONT_DIR at a folder
# with the DejaVu .ttf files to see exactly what the Pi will show.
_DEJAVU_DIRS = [os.environ.get("PET_FONT_DIR", ""), "/usr/share/fonts/truetype/dejavu"]
_FONT_FILES = {
    "regular": [f"{d}/DejaVuSans.ttf" for d in _DEJAVU_DIRS]
               + ["/System/Library/Fonts/Supplemental/Arial.ttf"],
    "bold": [f"{d}/DejaVuSans-Bold.ttf" for d in _DEJAVU_DIRS]
            + ["/System/Library/Fonts/Supplemental/Arial Bold.ttf"],
    "mono": [f"{d}/DejaVuSansMono.ttf" for d in _DEJAVU_DIRS]
            + ["/System/Library/Fonts/Supplemental/Arial Unicode.ttf"],
}
_font_cache = {}


def font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    """A font at this size, loaded once and remembered."""
    kind = "mono" if mono else "bold" if bold else "regular"
    key = (size, kind)
    if key not in _font_cache:
        for path in _FONT_FILES[kind]:
            if path and Path(path).exists():
                _font_cache[key] = ImageFont.truetype(path, size)
                break
        else:
            _font_cache[key] = ImageFont.load_default(size)
    return _font_cache[key]


def new_canvas() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    """A blank white screen, and a pen to draw on it."""
    img = Image.new("1", (W, H), WHITE)
    return img, ImageDraw.Draw(img)


def fit(draw: ImageDraw.ImageDraw, text: str, f, max_width: int) -> str:
    """Cut text with '…' so it fits in max_width pixels."""
    if draw.textlength(text, font=f) <= max_width:
        return text
    while text and draw.textlength(text + "…", font=f) > max_width:
        text = text[:-1]
    return text.rstrip() + "…"


def mmss(seconds: float) -> str:
    """134 -> '2:14'."""
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


# --- small building blocks --------------------------------------------------------

def draw_battery(draw, battery: Optional[Battery], right: int, top: int, color=WHITE) -> None:
    """Battery icon + percentage, right-aligned at x=right."""
    f = font(11, bold=True)
    label = "--%" if battery is None else f"{battery.percent}%"
    tw = draw.textlength(label, font=f)
    # icon body 20x9 with a small nub on the right
    bx = right - 23
    draw.rectangle((bx, top + 2, bx + 19, top + 11), outline=color)
    draw.rectangle((bx + 20, top + 5, bx + 21, top + 8), fill=color)
    if battery is not None:
        fill_w = round(16 * battery.percent / 100)
        if fill_w:
            draw.rectangle((bx + 2, top + 4, bx + 1 + fill_w, top + 9), fill=color)
        if battery.plugged:   # little lightning bolt = charging
            lx = bx - 10
            draw.polygon([(lx + 5, top + 1), (lx, top + 7), (lx + 3, top + 7),
                          (lx + 2, top + 12), (lx + 7, top + 5), (lx + 4, top + 5)], fill=color)
            bx = lx
    draw.text((bx - tw - 4, top), label, font=f, fill=color)


def draw_header(draw, title: str, battery: Optional[Battery], right_text: str = "") -> None:
    """The black bar at the top: a title, and the battery (or right_text) on the right."""
    draw.rectangle((0, 0, W - 1, HEADER_H - 1), fill=BLACK)
    draw.text((4, 1), title, font=font(11, bold=True), fill=WHITE)
    if right_text:
        f = font(11)
        draw.text((W - 4 - draw.textlength(right_text, font=f), 1), right_text, font=f, fill=WHITE)
    else:
        draw_battery(draw, battery, W - 3, 1)


def draw_state_icon(draw, state: str, x: int, y: int, color=WHITE) -> None:
    """A little play triangle, pause bars or stop square."""
    if state == "play":
        draw.polygon([(x, y), (x, y + 9), (x + 8, y + 4.5)], fill=color)
    elif state == "pause":
        draw.rectangle((x, y, x + 2, y + 9), fill=color)
        draw.rectangle((x + 5, y, x + 7, y + 9), fill=color)
    else:
        draw.rectangle((x, y + 1, x + 7, y + 8), fill=color)


# --- whole screens ----------------------------------------------------------------

def now_playing(p: PlayerState, battery: Optional[Battery],
                sleep_timer_min: Optional[int] = None) -> Image.Image:
    """The big music screen: song, artist, album, progress, and the settings at the bottom."""
    img, d = new_canvas()
    label = {"play": "PLAYING", "pause": "PAUSED"}.get(p.state, "STOPPED")
    draw_header(d, "", battery)
    draw_state_icon(d, p.state, 5, 3)
    d.text((17, 1), label, font=font(11, bold=True), fill=WHITE)

    if p.queue_length == 0:
        d.text((6, 22), "No music queued", font=font(17, bold=True), fill=BLACK)
        d.text((6, 46), "Hold the button for the menu,", font=font(12), fill=BLACK)
        d.text((6, 62), "or copy songs into ~/Music", font=font(12), fill=BLACK)
    else:
        t = p.track
        d.text((6, 19), fit(d, t.title or "Unknown title", font(18, bold=True), W - 12),
               font=font(18, bold=True), fill=BLACK)
        d.text((6, 43), fit(d, t.artist, font(13), W - 12), font=font(13), fill=BLACK)
        d.text((6, 60), fit(d, t.album, font(12), W - 12), font=font(12), fill=BLACK)

        # progress bar
        f = font(10)
        y = 81
        left, right = mmss(t.elapsed), mmss(t.duration) if t.duration else "--:--"
        d.text((6, y - 2), left, font=f, fill=BLACK)
        rw = d.textlength(right, font=f)
        d.text((W - 6 - rw, y - 2), right, font=f, fill=BLACK)
        x0, x1 = 38, int(W - 12 - rw)
        d.rectangle((x0, y + 2, x1, y + 7), outline=BLACK)
        if t.duration:
            done = x0 + round((x1 - x0) * min(1, t.elapsed / t.duration))
            d.rectangle((x0, y + 2, done, y + 7), fill=BLACK)

    # footer
    d.line((0, 101, W, 101), fill=BLACK)
    bits = []
    if p.queue_length:
        bits.append(f"{p.position}/{p.queue_length}")
    if p.shuffle:
        bits.append("shuffle")
    if p.repeat:
        bits.append("repeat")
    bits.append(f"vol {p.volume}")
    if sleep_timer_min:
        bits.append(f"zz {sleep_timer_min}m")
    f = font(10)
    d.text((4, 106), " · ".join(bits), font=f, fill=BLACK)
    return img


ROW_H = 21
VISIBLE_ROWS = (H - HEADER_H) // ROW_H     # 5


def menu(title: str, labels: Sequence[str], has_children: Sequence[bool], cursor: int,
         battery: Optional[Battery]) -> Image.Image:
    """A list with the cursor's row in black, scrolled so the cursor is in the middle."""
    img, d = new_canvas()
    draw_header(d, title, battery, right_text=f"{cursor + 1}/{len(labels)}")
    first = max(0, min(cursor - VISIBLE_ROWS // 2, len(labels) - VISIBLE_ROWS))
    f = font(13)
    for row, i in enumerate(range(first, min(first + VISIBLE_ROWS, len(labels)))):
        y = HEADER_H + 1 + row * ROW_H
        selected = i == cursor
        color = WHITE if selected else BLACK
        if selected:
            d.rectangle((0, y, W - 7, y + ROW_H - 2), fill=BLACK)
        d.text((6, y + 2), fit(d, labels[i], f, W - 30), font=f, fill=color)
        if has_children[i]:
            d.text((W - 18, y + 1), "›", font=font(15, bold=True), fill=color)
    # scrollbar, only when the list is longer than the screen
    if len(labels) > VISIBLE_ROWS:
        track_h = H - HEADER_H - 2
        bar_h = max(8, track_h * VISIBLE_ROWS // len(labels))
        bar_y = HEADER_H + 1 + (track_h - bar_h) * first // (len(labels) - VISIBLE_ROWS)
        d.rectangle((W - 4, bar_y, W - 2, bar_y + bar_h), fill=BLACK)
    return img


def message(title: str, lines: List[str], battery: Optional[Battery] = None,
            footer: str = "") -> Image.Image:
    """A screen of text. A line starting with * is bold."""
    img, d = new_canvas()
    draw_header(d, title, battery)
    y = HEADER_H + 5
    for line in lines:
        bold = line.startswith("*")
        f = font(13, bold=bold)
        d.text((6, y), fit(d, line.lstrip("*"), f, W - 12), font=f, fill=BLACK)
        y += 17
    if footer:
        f = font(10)
        d.line((0, 101, W, 101), fill=BLACK)
        d.text((4, 106), footer, font=f, fill=BLACK)
    return img


# --- the pet ----------------------------------------------------------------------

def wrap(draw, text: str, f, max_width: int) -> List[str]:
    """Break text into lines that fit max_width pixels. A word too long for a
    whole line is cut with '…'."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=f) <= max_width:
            line = trial
            continue
        if line:
            lines.append(line)
        line = fit(draw, word, f, max_width)
    return lines + [line] if line else lines


def short_uptime(seconds: float) -> str:
    """How long the Pi has been on: '45m', '7h', '3d'."""
    m = int(seconds // 60)
    if m < 60:
        return f"{m}m"
    if m < 48 * 60:
        return f"{m // 60}h"
    return f"{m // 1440}d"


def draw_bar(draw, x: int, y: int, w: int, h: int, value: float) -> None:
    """A bar w pixels wide, filled in from the left by value (0-100)."""
    draw.rectangle((x, y, x + w, y + h), outline=BLACK)
    fill = round((w - 2) * max(0, min(100, value)) / 100)
    if fill:
        draw.rectangle((x + 1, y + 1, x + fill, y + h - 1), fill=BLACK)


# The home screen, top to bottom. Change a number, `pet preview`, look.
VITALS_Y = 2           # the black bar with the Pi's health
FACE_X, FACE_Y = 4, 20
NAME_Y = 58
SPEECH_X, SPEECH_LINES = 120, 4
STATS_Y = 78
MUSIC_LINE_Y = 96


def pet_home(face: str, speech: str, name: str, lvl: Optional[int], stats: Sequence[Tuple[str, float]],
             learned: int, vitals=None, battery: Optional[Battery] = None,
             music: Optional[PlayerState] = None, banner: str = "") -> Image.Image:
    """The home screen: Pi vitals on top, the pet and what it says, stats, the song.

        48°C CPU 12% PROC 112 UP 3h         78% ▭
        (◕‿‿◕)           Never tasted `grep`...
        Mochi · LV 4
        FOOD ▮▮▮▮▯  FUN ▮▮▯▯▯   23 cmds
        ▶ One More Time · Daft Punk

    stats is [(label, percent)], one bar each: [("FOOD", 72), ("FUN", 64)].
    banner, if given, is a bold line drawn instead of the stats (the egg's ssh line).
    lvl None: no level shown (an egg).
    """
    img, d = new_canvas()
    draw_vitals_bar(d, vitals, battery)
    draw_pet(d, face, name, lvl)
    draw_speech(d, speech)
    if banner:
        draw_banner(d, banner)
    else:
        draw_stats(d, stats, learned)
    draw_music_strip(d, music)
    return img


def draw_vitals_bar(d, vitals, battery: Optional[Battery]) -> None:
    """Top bar: how the Pi is doing, and the battery."""
    d.rectangle((0, 0, W - 1, HEADER_H - 1), fill=BLACK)
    bits = []
    if vitals is not None:
        if vitals.temp_c is not None:
            bits.append(f"{vitals.temp_c:.0f}°C")
        if vitals.cpu_pct is not None:
            bits.append(f"CPU {vitals.cpu_pct:.0f}%")
        bits.append(f"PROC {vitals.procs}")
        bits.append(f"UP {short_uptime(vitals.uptime_s)}")
    d.text((4, VITALS_Y), fit(d, "  ".join(bits), font(10), 170), font=font(10), fill=WHITE)
    draw_battery(d, battery, W - 3, 1)


def draw_pet(d, face: str, name: str, lvl: Optional[int]) -> None:
    """The face, big, with its name and level under it."""
    if face in DRAWN_FACES:
        DRAWN_FACES[face](d)
    else:
        d.text((FACE_X, FACE_Y), face, font=font(28, mono=True), fill=BLACK)
    f = font(11, bold=True)
    label = name if lvl is None else f"{name} · LV {lvl}"
    d.text((FACE_X + 2, NAME_Y), fit(d, label, f, SPEECH_X - 12), font=f, fill=BLACK)


# --- the egg: drawn, because no font has a good egg ------------------------------------
EGG_CX, EGG_TOP, EGG_W, EGG_H = 52, 21, 32, 35     # centre, top, width, height in pixels
EGG_CRACK_Y = EGG_TOP + 17                          # where the shell breaks
EGG_LID_LIFT = 3                                    # how far the top of the shell lifts off


def egg_outline(cx: float = EGG_CX, top: float = EGG_TOP, w: float = EGG_W, h: float = EGG_H,
                points: int = 120) -> List[Tuple[float, float]]:
    """Points around an egg: an oval that's narrower at the top."""
    out = []
    for i in range(points):
        t = 2 * math.pi * i / points
        x = cx + (w / 2) * math.cos(t) * (1 + 0.16 * math.sin(t))
        y = top + h / 2 + (h / 2) * math.sin(t)
        out.append((x, y))
    return out


def draw_egg(d) -> None:
    """A speckled egg, sitting still: waiting for a network."""
    d.polygon(egg_outline(), outline=BLACK, width=2)
    for x, y, r in [(46, 32, 2), (58, 38, 3), (50, 47, 2), (55, 28, 1.5)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=BLACK)


def draw_egg_hatching(d) -> None:
    """The top of the shell lifting off, two eyes peeking out: about to hatch."""
    outline = egg_outline()
    bottom = [(x, y) for x, y in outline if y >= EGG_CRACK_Y]
    lid = [(x, y - EGG_LID_LIFT) for x, y in outline if y <= EGG_CRACK_Y - 2]
    zigzag = [(EGG_CX + dx, EGG_CRACK_Y + dy) for dx, dy in
              [(-16, 0), (-10, -5), (-4, 0), (2, -5), (8, 0), (13, -4), (16, 0)]]
    for line in (bottom, zigzag, lid):
        d.line(line, fill=BLACK, width=2)
    for ex in (EGG_CX - 6, EGG_CX + 6):
        d.ellipse((ex - 2, EGG_CRACK_Y + 3, ex + 2, EGG_CRACK_Y + 7), fill=BLACK)


DRAWN_FACES = {FACES["egg"]: draw_egg, FACES["egg_hatching"]: draw_egg_hatching}


def draw_speech(d, speech: str) -> None:
    """What it says, right of the face: the biggest text size that fits."""
    max_w = W - SPEECH_X - 4
    for size in (11, 10, 9):
        lines = wrap(d, speech, font(size), max_w)
        if len(lines) <= SPEECH_LINES:
            break
    d.line((SPEECH_X - 5, FACE_Y + 2, SPEECH_X - 5, STATS_Y - 8), fill=BLACK)   # speech marker
    for i, line in enumerate(lines[:SPEECH_LINES]):
        d.text((SPEECH_X, FACE_Y - 1 + i * (size + 3)), line, font=font(size), fill=BLACK)


def draw_stats(d, stats: Sequence[Tuple[str, float]], learned: int) -> None:
    """A labelled bar per stat, sharing the row; how many commands it knows on the right."""
    label_font, small = font(10, bold=True), font(10)
    cmds = f"{learned} cmds"
    cmds_w = d.textlength(cmds, font=small)
    d.text((W - 4 - cmds_w, STATS_Y - 1), cmds, font=small, fill=BLACK)
    if not stats:
        return
    slot = (W - 4 - cmds_w - 10) / len(stats)          # room for each label + bar
    label_w = max(d.textlength(label, font=label_font) for label, _ in stats)
    bar_w = max(10, int(slot - label_w - 10))
    for i, (label, value) in enumerate(stats):
        x = 4 + round(i * slot)
        d.text((x, STATS_Y - 1), label, font=label_font, fill=BLACK)
        draw_bar(d, x + round(label_w) + 4, STATS_Y, bar_w, 9, value)


def draw_banner(d, text: str) -> None:
    """One bold line across the stats row, as big as fits."""
    for size in (12, 11, 10):
        if d.textlength(text, font=font(size, bold=True)) <= W - 8:
            break
    d.text((4, STATS_Y - 3), fit(d, text, font(size, bold=True), W - 8), font=font(size, bold=True), fill=BLACK)


def draw_music_strip(d, music: Optional[PlayerState]) -> None:
    """Bottom line: the song that's playing, or how to start some."""
    d.line((0, MUSIC_LINE_Y, W, MUSIC_LINE_Y), fill=BLACK)
    if music is not None and music.queue_length and music.state in ("play", "pause"):
        draw_state_icon(d, music.state, 5, MUSIC_LINE_Y + 8, color=BLACK)
        t = music.track
        text = " · ".join(x for x in (t.title, t.artist) if x)
        d.text((18, MUSIC_LINE_Y + 5), fit(d, text, font(11), W - 22), font=font(11), fill=BLACK)
    else:
        d.text((5, MUSIC_LINE_Y + 5), "music off · hold the button for the menu", font=font(10), fill=BLACK)
