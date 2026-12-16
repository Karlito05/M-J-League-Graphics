# Liga graphics

Renders the league's broadcast graphics as videos with [Manim](https://www.manim.community/):

- **Full-screen graphics** (`broadcast.py`): `Intro`, `Intermission` and `Outro`
- **Overlays** (`overlays.py`): replay bug, penalty bug and onboard name strap

## Setup (once)

```sh
uv venv .venv                     # skip if .venv already exists
uv pip install --python .venv/bin/python manim pillow numpy scipy scikit-image
```

You also need `ffmpeg` on your PATH. The fonts (Barlow Condensed, Quantico, Oxanium,
Space Grotesk) live in `fonts/` and are picked up automatically; nothing is installed
system-wide.

## Before each race weekend

Everything comes from the globals in `main.py`:

| Variable                 | What it is                                                               |
| ------------------------ | ------------------------------------------------------------------------ |
| `DRIVERS`                | Full names, `"First Last"`                                               |
| `DRIVER_NUMS`            | Driver name → car number                                                 |
| `DRIVER_NUMS_DISPLAY`    | Driver name → car number as shown on screen (e.g. `"08"`, `"1"`)         |
| `TEAMS`                  | Driver name → team, shown under the name (default: surname)              |
| `CAR_MODEL`              | Car model shown on the cards (or `CAR_MODELS = {car number: model}`)     |
| `RACE`                   | `track`, `season`, and `races` = season race numbers `[feature, sprint]` |
| `FEATURE_RACE_GRID`      | Car numbers in grid order (P1 first) for the feature race                |
| `SPRINT_RACE_GRID`       | Same for the sprint race                                                 |
| `FEATURE_RACE_RESULTS`   | Car numbers in finishing order (winner first)                            |
| `SPRINT_RACE_RESULTS`    | Same for the sprint race                                                 |
| `CHAMPIONSHIP_STANDINGS` | Driver name → points after both races (any order, sorted for you)       |
| `PENALTIES`              | `(driver, penalty, reason)` per penalty overlay                          |

Drivers are shown by first name, or full name when two drivers share a first name.

### Assets (`assetts/`)

- `<car number>.jpg` – side shot of each car on a white background, nose facing **left**
  (e.g. `77.jpg`). The white background is removed automatically; the cleaned
  images are cached in `build/cars/` and rebuilt whenever the jpg changes.
  Every car in the grids and results needs one.
- `map.png` – track outline on a transparent background. Replace it when the track changes.

## Full-screen graphics (`broadcast.py`)

| Scene          | What it shows                                    | Start     | End        |
| -------------- | ------------------------------------------------ | --------- | ---------- |
| `Intro`        | Feature race start (title card + starting grid)  | fades in  | slides out |
| `Intermission` | Feature race results → sprint race start         | slides in | slides out |
| `Outro`        | Sprint race results → championship standings     | slides in | fades out  |

Sliding in and out happens section by section from/to the right over the race footage:
the background in three layers (dark base, band, lines), then the header, titles, cards
and lists; sliding out goes the other way round, the dark base last.

The results show the top three as podium cards and everyone else in a list; the
standings show the leader's card and a table. When there are more drivers than fit
(4 rows in the results, 5 in the standings) the list pages up a full page at a time.

```sh
# quick low-res preview
.venv/bin/manim -ql -t -a broadcast.py

# full quality, 1080p60 (takes several minutes)
.venv/bin/manim -qh -t -a broadcast.py
.venv/bin/manim -qh -t broadcast.py Intermission     # or just one
```

`-t` renders a transparent background so the footage shows through as the graphics
slide; the output is a `.mov` with alpha in `media/videos/broadcast/<quality>/`.
Add `-p` to open the video when it's done.

## Overlays (`overlays.py`)

```sh
# everything
.venv/bin/manim -qh -t -a overlays.py

# only some scenes: Replay, Penalty<nn><Name>, Onboard<Name>
.venv/bin/manim -qh -t overlays.py Replay OnboardMartinKratochvil Penalty01HonzaJelinek
```

There is one scene per driver in `DRIVERS` (`Onboard` + name without accents or spaces)
and one per entry in `PENALTIES` (`Penalty` + its number in the list + name). The
penalty reason is shown in capitals.

Output is a transparent 1080p60 `.mov` per scene in `media/videos/overlays/1080p60/`,
ready to drop on top of footage:

- `Replay.mov` – top left, slides in from the left
- `Penalty01HonzaJelinek.mov`, … – top right, slides in from the right
- `OnboardMartinKratochvil.mov`, … – bottom right, slides in from the right

Each sits flush against its screen edge, holds, then slides back out. Text that is too
long shrinks to stay clear of the stripes.

## Code layout

- `main.py` – the race weekend's data
- `broadcast.py` – the `Intro`, `Intermission` and `Outro` scenes
- `race_start.py` – title card + starting grid, plus everything the full-screen graphics
  share: fonts, colours, header, car panels, slide in / slide out
- `results.py` – race results and championship standings pages
- `overlays.py` – the overlay scenes

## Tweaking

- `race_start.py`: `TITLE_HOLD`, `ROW_HOLD` (seconds on the title card / each grid row),
  `SLIDE_TIME`, `SLIDE_EACH` (whole slide sequence / one section), `CAR_HEIGHT`,
  `CAR_NOSE_X`, `CAR_GROUND` (car size and position in its card), `C` (colours),
  `LEAGUE` (league name in the header)
- `results.py`: `HOLD` (before the list starts paging), `SCROLL_TIME`, `SCROLL_HOLD`
  (one page / pause after it), `END_HOLD`
- `overlays.py`: `*_TOP`, `*_HEIGHT`, `*_HOLD`, `IN_TIME`, `OUT_TIME`

## Troubleshooting

- **Text in the wrong font** – Manim caches rendered text. Delete `media/texts/` and render again.
- **Car has leftover white patches or missing parts** – delete its PNG from `build/cars/` after
  replacing the jpg; the background removal expects a plain white/light-grey backdrop.
