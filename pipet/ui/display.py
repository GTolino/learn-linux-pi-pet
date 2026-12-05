"""Getting a picture onto the e-ink screen.

The screens are drawn as normal images with Pillow (see render.py). This file
only *sends* finished images somewhere:

  EpdDisplay     -> the real Waveshare 2.13" V4 e-ink panel
  PreviewDisplay -> PNG files, so you can design screens on a laptop

About e-ink: a *full* refresh flashes black/white a few times but leaves a
perfect image. A *partial* refresh is quick and flash-free but leaves faint
"ghosts" behind, so every FULL_REFRESH_EVERY partials we do a full one.
"""
from pathlib import Path

from PIL import Image

from pipet import config


class PreviewDisplay:
    def __init__(self, out_dir: Path):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.count = 0

    def show(self, image: Image.Image, name: str = "") -> None:
        self.count += 1
        path = self.out_dir / (name or f"frame-{self.count:03d}")
        image.convert("L").resize((image.width * 2, image.height * 2), Image.NEAREST).save(f"{path}.png")

    def sleep(self) -> None: pass
    def close(self) -> None: pass


class EpdDisplay:
    def __init__(self):
        # Downloaded from Waveshare by scripts/40-app.sh (not stored in git).
        from pipet.ui.waveshare_epd import epd2in13_V4
        self.epd = epd2in13_V4.EPD()
        self.awake = False
        self.partials = 0

    def show(self, image: Image.Image, name: str = "") -> None:
        if config.ROTATE_180:
            image = image.rotate(180)
        buf = self.epd.getbuffer(image)
        if not self.awake or self.partials >= config.FULL_REFRESH_EVERY:
            self.epd.init()
            self.epd.displayPartBaseImage(buf)   # full refresh, and remember it as the base
            self.awake, self.partials = True, 0
        else:
            self.epd.displayPartial(buf)
            self.partials += 1

    def sleep(self) -> None:
        """Power down the panel controller. The image stays visible (that's e-ink!)."""
        if self.awake:
            self.epd.sleep()
            self.awake = False

    def close(self) -> None:
        self.sleep()
