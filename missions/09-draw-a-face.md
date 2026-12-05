# Mission 09 · Draw a face

**Goal:** change the code: give your pet a new face.

The faces are in `pipet/pet/faces.py`, a **Python** file:

```bash
cd ~/pi-pet
nano pipet/pet/faces.py
```

Change the `happy` face, for example `"(◕‿‿◕)"` → `"(^‿‿^)"`. Save, then draw all
the screens as pictures without touching the real screen:

```bash
pet preview ~/preview
ls ~/preview
```

Open them in the desktop's file manager. Happy with it? Put it on the real screen:

```bash
sudo systemctl restart pet-screen
```

Not every character exists in the screen's font (DejaVu Sans Mono). The tests check
that every face can be drawn:

```bash
python3 -m unittest tests.test_pet
```

**Go further**
- Add a new mood: a face in `faces.py`, and when to use it in `pipet/pet/mood.py`.
- Change how the home screen looks: `pipet/ui/render.py`, function `pet_home`. Move
  things by changing the numbers (x, y). `pet preview` after each change.
- Make it say something new: the `REACTIONS` and tips in `mood.py`.

**You learned:** editing Python, previewing, tests, restarting after a code change.
