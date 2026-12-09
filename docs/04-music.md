# 04 · Music

The music is played by **MPD** (Music Player Daemon), a program running in the
background. A *daemon* is a program with no window that does a job all the time.
The e-ink screen, the `mpc` command and phone apps are all remote controls for it.

## Adding songs

Songs go in the **Music** folder in your home folder: `~/Music`. MP3, FLAC, OGG,
M4A all work. Folders inside it are fine (`~/Music/Artist/Album/song.mp3`).

- **On the desktop:** copy them with the file manager, from a USB stick.
- **From a USB stick in a terminal:** it appears under `/media/yourname/`:
  ```bash
  ls /media/$USER/
  cp -r /media/$USER/STICK/my-songs ~/Music/
  ```
- **From a laptop over the network:** `scp song.mp3 yourname@pi-pet.local:~/Music/`

New songs show up by themselves (or: hold the button → **System › Rescan music folder**).
The song name and artist come from **tags** stored inside the file.
A song without tags still plays: the screen shows its file name, and in the
**Library** it's under **Unknown artist** (at the end of the list).

## The button

On the pet screen: **tap** = play / pause, **double tap** = next song (or start the
music, if it's stopped).
Hold → **Library** to pick an artist or album, or **Shuffle everything**.
**Playback ›** has shuffle, repeat, volume and a sleep timer.
**Now playing** shows the big music screen:

![](img/17-now-playing.png)

## From the terminal

```bash
mpc                    # what's playing
mpc toggle             # play / pause
mpc next               # next song
mpc volume 60          # set the volume (0-100)
mpc volume +10         # louder;  mpc volume -10  quieter
mpc ls                 # what's in ~/Music
mpc search any daft    # find songs
mpc clear; mpc add / ; mpc shuffle; mpc play    # everything, shuffled
mpc save chill         # save the queue as a playlist called "chill"
ncmpcpp                # a full music player in the terminal (q to quit)
```

## From your phone

MPD listens on the network (port 6600), so a phone app can be a remote: search your
app store for an *MPD client* (M.A.L.P. on Android, Rigelian on iPhone). Server:
`pi-pet.local` (or the Pi's IP address), port `6600`.

## Where does the sound go?

To the desktop's sound system, **PipeWire**, which sends it to the headphone jack,
HDMI or Bluetooth. Pick the output with the speaker icon at the top of the desktop,
or from a terminal:

```bash
wpctl status           # list outputs ("Sinks"); * marks the one in use
wpctl set-default 52   # use the number from the list
```

MPD runs as **you** (a "user service"), not as root:

```bash
systemctl --user status mpd
nano ~/.config/mpd/mpd.conf      # its settings
systemctl --user restart mpd     # after changing them
```

## Music and the pet

Music makes the pet a little happier, but after two hours of only music it gets
bored: *"Just music again? Teach me something!"* One command is enough to cheer it up.
