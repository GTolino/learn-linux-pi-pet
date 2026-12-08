"""The pet's faces. Plain text (kaomoji), drawn big in DejaVu Sans Mono.

Inspired by Pwnagotchi's faces (github.com/evilsocket/pwnagotchi). These are our
own. Every character here is in DejaVu Sans Mono, the font on Raspberry Pi OS;
tests/test_pet.py checks that, so the screen never shows a blank box.

Add your own: pick a mood name, draw a face, use it in mood.py.
"""

FACES = {
    "happy":    "(◕‿‿◕)",
    "neutral":  "(◕_◕)",
    "excited":  "(ᵔ◡◡ᵔ)",
    "proud":    "(⌐■_■)",
    "love":     "(♥‿‿♥)",
    "bored":    "(-__-)",
    "hungry":   "(╥_╥)",
    "confused": "(◔_◔)",
    "sick":     "(◑_◐)",
    "hot":      "(°△°)",
    "busy":     "(≖_≖)",
    "sleeping": "(⇀‿‿↼)",
    "fainted":  "(×_×)",
    "egg":      "(◜ ‿ ◝)",
}
