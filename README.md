# Liga graphics

Renders the league's broadcast graphics as videos with [Manim](https://www.manim.community/):
the intro / intermission / outro full-screen graphics and the replay, penalty and onboard overlays.

## Setup (once)

```sh
uv venv .venv                     # skip if .venv already exists
uv pip install --python .venv/bin/python manim pillow numpy scipy scikit-image
```

You also need `ffmpeg` on your PATH. The fonts (Barlow Condensed, Quantico, Oxanium) live in `fonts/` and are picked up automatically; nothing is installed system-wide.

## Before each race weekend

Edit the globals in `main.py`:

| Variable            | What it is                                                         |
| ------------------- | ------------------------------------------------------------------ |
| `DRIVERS`           | Full names, `"First Last"`                                         |
| `DRIVER_NUMS`       | Driver name → car number                                           |
| `DRIVER_NUMS_DISPLAY` | Driver name → car number as shown on screen (e.g. `"08"`, `"1"`) |
| `RACE`              | `track`, `season`, and `races` = season race numbers `[feature, sprint]` |
| `FEATURE_RACE_GRID` | Car numbers in grid order (P1 first) for the feature race         |
| `SPRINT_RACE_GRID`  | Same for the sprint race                                           |

Optional extras (add to `main.py` if you want them):

```python
TEAMS = {"Karel Lukeš": "Gatito Racing", ...}  # shown under the name (default: surname)
CAR_MODEL = "Tatuus F4"                        # one model for everyone (default: "Formula 4")
CAR_MODELS = {1: "Tatuus F4", ...}             # or per car number
```

### Assets (`assetts/`)

- `<car number>.jpg` – side shot of each car on a white background, nose facing **left**
  (e.g. `77.jpg`). The white background is removed automatically; the cleaned
  images are cached in `build/cars/` and rebuilt whenever the jpg changes.
- `map.png` – track outline on a transparent background. Replace it when the track changes.

Every number in the grids needs a matching jpg.

## Rendering

The full-screen graphics are three videos, all in `broadcast.py`:

| Scene          | What it shows                                        | Start            | End              |
| -------------- | ---------------------------------------------------- | ---------------- | ---------------- |
| `Intro`        | Feature race start (title card + starting grid)      | fades in         | slides out       |
| `Intermission` | Feature race results → sprint race start             | slides in        | slides out       |
| `Outro`        | Sprint race results → championship standings         | slides in        | fades out        |

Sliding in and out happens section by section from/to the right, over the race footage.
Render with `-t` (transparent background) so the footage shows through; the output is
then a `.mov` with alpha.

```sh
# quick low-res preview
.venv/bin/manim -ql -t -a broadcast.py

# full quality, 1080p60 (takes several minutes)
.venv/bin/manim -qh -t -a broadcast.py
.venv/bin/manim -qh -t broadcast.py Intermission     # or just one
```

Output lands in `media/videos/broadcast/<quality>/Intro.mov`, `Intermission.mov`, `Outro.mov`.
Add `-p` to open the video when it's done.

### Results & standings data

| Variable                 | What it is                                              |
| ------------------------ | ------------------------------------------------------- |
| `FEATURE_RACE_RESULTS`   | Car numbers in finishing order (winner first)           |
| `SPRINT_RACE_RESULTS`    | Same for the sprint race                                |
| `CHAMPIONSHIP_STANDINGS` | Driver name → points after both races (sorted for you)  |

The top three get podium cards with their car; everyone else is listed on the right.
When there are more drivers than fit (4 rows in the results, 5 in the standings) the
list scrolls up a full page at a time. Timing constants are at the top of `results.py`
(`HOLD`, `SCROLL_TIME`, `SCROLL_HOLD`, `END_HOLD`); the slide timing is `SLIDE_TIME`
and `SLIDE_EACH` in `race_start.py`.

## Overlays (replay bug, penalty bug, onboard name strap)

```sh
# everything (-t = transparent background)
.venv/bin/manim -qh -t -a overlays.py

# only some scenes: Replay, Penalty<nn><Name>, Onboard<Name>
.venv/bin/manim -qh -t overlays.py Replay OnboardMartinKratochvil Penalty01HonzaJelinek
```

There is one scene per driver in `DRIVERS` (`Onboard` + name without accents or spaces)
and one per penalty (`Penalty` + its number in the list + name).

Penalties come from `PENALTIES` in `main.py`, one `(driver, penalty, reason)` per entry:

```python
PENALTIES = [
    ("Honza Jelínek", "10s", "Irresponsible driving"),
]
```

A driver from `DRIVERS` is shown by first name (full name when two drivers share it);
anything else is shown exactly as written. The reason is shown in capitals.

Output is a transparent 1080p60 `.mov` (QuickTime Animation, with alpha) per scene in
`media/videos/overlays/1080p60/`, ready to drop on top of footage:

- `Replay.mov` – top left, slides in from the left
- `Penalty01HonzaJelinek.mov`, … – top right, slides in from the right
- `OnboardMartinKratochvil.mov`, … – bottom right, slides in from the right

Each sits flush against its screen edge, holds, then slides back out. Rendering everything takes under a minute.

Heights, vertical positions and hold times are constants at the top of `overlays.py`
(`*_TOP`, `*_HEIGHT`, `*_HOLD`, `IN_TIME`, `OUT_TIME`). Text that is too long shrinks to
stay clear of the stripes.

## Tweaking

Constants at the top of `race_start.py`:

- `TITLE_HOLD`, `ROW_HOLD` – seconds the title card / each grid row stays on screen
- `CAR_HEIGHT`, `CAR_NOSE_X`, `CAR_GROUND` – car size and position inside its card
- `C` – colour palette; `LEAGUE` – league name in the header

## Troubleshooting

- **Text in the wrong font** – Manim caches rendered text. Delete `media/texts/` and render again.
- **Car has leftover white patches or missing parts** – delete its PNG from `build/cars/` after
  replacing the jpg; the background removal expects a plain white/light-grey backdrop.
