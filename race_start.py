"""
Race-start graphic (title card + starting grid) and the shared building blocks of
every full-screen graphic: fonts, palette, pixel helpers, header, car panels,
slide in / slide out. The scenes themselves are in broadcast.py.

All data comes from the globals in main.py (DRIVERS, DRIVER_NUMS, RACE,
FEATURE_RACE_GRID, SPRINT_RACE_GRID). Optional extras main.py may define:
    TEAMS      = {"Karel Lukeš": "Gatito Racing", ...}   (shown under the name;
                                                          falls back to surname)
    CAR_MODELS = {1: "Tatuus F4-T421", ...}               (per car number)
    CAR_MODEL  = "Tatuus F4-T421"                         (one model for everyone)
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assetts"
FONTS = ROOT / "fonts"
BUILD = ROOT / "build"
BUILD.mkdir(exist_ok=True)

# Make the bundled fonts visible to Pango before manim renders any text.
_fc = BUILD / "fonts.conf"
_fc.write_text(
    '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
    '  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>\n'
    # Quantico lacks some Czech letters (Č Ď Ě Ň Ť Ů): borrow them from Oxanium
    '  <alias binding="same"><family>Quantico</family><accept><family>Oxanium</family></accept></alias>\n'
    # ...but Oxanium only comes in ExtraBold: regular-weight Quantico borrows from Space Grotesk
    '  <match target="pattern"><test name="family"><string>Quantico</string></test>'
    '<test name="weight" compare="less"><const>bold</const></test>'
    '<edit name="family" mode="append" binding="same"><string>Space Grotesk</string></edit></match>\n'
    f"  <dir>{FONTS}</dir>\n  <cachedir>{BUILD / 'fontcache'}</cachedir>\n</fontconfig>\n"
)
os.environ["FONTCONFIG_FILE"] = str(_fc)

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from manim import *

import main as data

# --------------------------------------------------------------------------- #
#  Data
# --------------------------------------------------------------------------- #
LEAGUE = "M&J LEAGUE"
TEAMS = getattr(data, "TEAMS", {})
CAR_MODELS = getattr(data, "CAR_MODELS", {})
CAR_MODEL = getattr(data, "CAR_MODEL", "Formula 4")
NUM_TO_DRIVER = {n: d for d, n in data.DRIVER_NUMS.items()}
NUM_DISPLAY = getattr(data, "DRIVER_NUMS_DISPLAY", {})

# --------------------------------------------------------------------------- #
#  Look & timing
# --------------------------------------------------------------------------- #
C = dict(
    bg="#100e1c",
    band="#18112e",
    line="#39334f",
    text="#fff9ef",
    soft="#c8c1e8",
    dim="#8f88b0",
    accent="#654cf4",
    accent2="#5140c6",
    box="#352868",
    card_top="#201a33",
    card_img="#251d3b",
    card_band="#2d2252",
    card_band2="#3a2b72",
    card_bot="#161223",
    card_edge="#2b2346",
    chip="#241d3b",
    badge="#251d45",
    t_b1="#291875",
    t_b2="#4d33d6",
    t_b3="#654cf4",
    t_b4="#201458",
)
STYLES = {  # font, weight, slant
    "display": ("Barlow Condensed", "HEAVY", ITALIC),
    "name": ("Barlow Condensed", SEMIBOLD, NORMAL),
    "mono": ("Quantico", BOLD, NORMAL),
    "mono_reg": ("Quantico", NORMAL, NORMAL),
    "brand": ("Oxanium", ULTRABOLD, NORMAL),
}
CAR_HEIGHT = 0.72  # car height as fraction of the image panel
CAR_NOSE_X = 0.28  # where the nose sits (fraction of panel width)
CAR_GROUND = 0.95  # where the wheels touch (fraction of panel height)

TITLE_HOLD = 2.2
ROW_HOLD = 3.0

# --------------------------------------------------------------------------- #
#  Pixel-space helpers (design is laid out on a 1920x1080 canvas)
# --------------------------------------------------------------------------- #
U = config.frame_height / 1080  # scene units per design pixel


def P(x, y):
    return np.array([(x - 960) * U, (540 - y) * U, 0.0])


def rect(x0, y0, x1, y1, color, opacity=1.0):
    r = Rectangle(
        width=(x1 - x0) * U,
        height=(y1 - y0) * U,
        stroke_width=0,
        fill_color=color,
        fill_opacity=opacity,
    )
    return r.move_to(P((x0 + x1) / 2, (y0 + y1) / 2))


def poly(pts, color):
    return Polygon(
        *[P(x, y) for x, y in pts], stroke_width=0, fill_color=color, fill_opacity=1
    )


def hline(x0, x1, y, color, px=2):
    return Line(P(x0, y), P(x1, y), stroke_width=px / 1.35, color=color)


_CAP = {}


def label(s, style, cap, color, tracking=0.0):
    """Text whose capital height is `cap` design px. Returns glyph group with .baseline."""
    font, weight, slant = STYLES[style]
    if style not in _CAP:
        _CAP[style] = (
            Text("H", font=font, weight=weight, slant=slant, font_size=100).height / 100
        )
    t = Text(
        "H" + s,
        font=font,
        weight=weight,
        slant=slant,
        font_size=cap * U / _CAP[style],
        color=color,
    )
    ref, glyphs = t[0], VGroup(*t[1:])
    if tracking:
        step = tracking * cap / 0.7 * U  # tracking is given in em
        idx = [i for i, ch in enumerate(s) if not ch.isspace()]
        for g, i in zip(glyphs, idx):
            g.shift(RIGHT * step * i)
    glyphs.baseline = ref.get_bottom()[1]
    return glyphs


def place(m, x, base, anchor="l"):
    cur = {"l": m.get_left, "r": m.get_right, "c": m.get_center}[anchor]()[0]
    m.shift(RIGHT * (P(x, 0)[0] - cur) + UP * (P(0, base)[1] - m.baseline))
    m.baseline = P(0, base)[1]
    return m


def mono_row(parts, cap, color, x, base, anchor="l", gap=36, tracking=0.14):
    """e.g. ["SEASON 6", "/", "RACE 3"] laid out with wide gaps, as in the design."""
    g = VGroup(*[label(p, "mono", cap, color, tracking) for p in parts])
    for a, b in zip(g, g[1:]):
        b.shift(RIGHT * (a.get_right()[0] + gap * U - b.get_left()[0]))
        b.shift(UP * (a.baseline - b.baseline))
        b.baseline = a.baseline
    g.baseline = g[0].baseline
    return place(g, x, base, anchor)


# --------------------------------------------------------------------------- #
#  Raster helpers (backgrounds with hairlines, car panels)
# --------------------------------------------------------------------------- #
SS = 2  # supersampling for anti-aliased raster shapes


def rgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4)) + (a,)


def _layer(w, h, fill=(0, 0, 0, 0)):
    return Image.new("RGBA", (w * SS, h * SS), fill)


def _poly(img, pts, color):
    ImageDraw.Draw(img).polygon([(x * SS, y * SS) for x, y in pts], fill=color)
    return img


def _lines(w, h, slope, spacing, color, width=1.4, offset=0.0):
    """'/'-diagonal hairlines across a w x h layer (slope = dx per dy)."""
    img = _layer(w, h)
    d = ImageDraw.Draw(img)
    x = -slope * h + offset
    while x < w + spacing:
        d.line(
            [(x * SS, h * SS), ((x + slope * h) * SS, 0)],
            fill=color,
            width=max(1, round(width * SS)),
        )
        x += spacing
    return img


def _clip(img, pts):
    mask = _poly(Image.new("L", img.size, 0), pts, 255)
    a = np.minimum(np.asarray(img.getchannel("A")), np.asarray(mask))
    img.putalpha(Image.fromarray(a))
    return img


def _done(img, w, h):
    return np.asarray(img.resize((w, h), Image.LANCZOS))


def frame_image(arr):
    im = ImageMobject(arr)
    im.stretch_to_fit_width(arr.shape[1] * U).stretch_to_fit_height(arr.shape[0] * U)
    return im.move_to(P(arr.shape[1] / 2, arr.shape[0] / 2))


def grid_background():
    """The grid background as one flat image (its layers combined)."""
    out = Image.new("RGBA", (1920, 1080))
    for arr in grid_layers():
        out.alpha_composite(Image.fromarray(arr))
    return np.asarray(out)


def grid_layers():
    """The grid background as three layers that can move separately:
    dark indigo base, lighter indigo band, hairlines."""
    w, h = 1920, 1080
    dark = _layer(w, h, rgb(C["bg"]))
    band = _poly(_layer(w, h), [(1545, 0), (w, 0), (w, h), (1050, h)], rgb(C["band"]))
    lines = _lines(w, h, 0.458, 92, (255, 255, 255, 12))
    return [_done(img, w, h) for img in (dark, band, lines)]


def grid_background_mob():
    """Grid background as a Group of its layers (bottom-most first, z -3 .. -2.8)."""
    g = Group(*[frame_image(a).set_z_index(-3 + 0.1 * k) for k, a in enumerate(grid_layers())])
    g.layered = True  # slide_in / slide_out move each layer on its own
    return g


def title_base():
    w, h = 1920, 1080
    return _done(_layer(w, h, rgb(C["bg"])), w, h)  # plain, no horizontal lines


def title_bands():
    """Separate layers so each band can slide in on its own."""
    w, h = 1920, 1080
    specs = [
        ([(1313, 0), (w, 0), (w, h), (952, h)], C["t_b1"], 0.334, 22),
        ([(1608, 0), (w, 0), (w, h), (1180, h)], C["t_b2"], 0.334, 26),
        ([(1810, 0), (w, 0), (w, h), (1500, h)], C["t_b3"], 0.334, 22),
        ([(w, 765), (w, h), (1555, h)], C["t_b4"], None, 0),
    ]
    out = []
    for pts, col, slope, la in specs:
        img = _poly(_layer(w, h), pts, rgb(col))
        if slope:
            img.alpha_composite(
                _clip(_lines(w, h, slope, 46, (255, 255, 255, la)), pts)
            )
        out.append(_done(img, w, h))
    return out


# --------------------------------------------------------------------------- #
#  Car images: white backdrop -> transparent (cached in build/cars)
# --------------------------------------------------------------------------- #
def processed_car(num):
    src = ASSETS / f"{num}.jpg"
    dst = BUILD / "cars" / f"{num}.png"
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return Image.open(dst)
    dst.parent.mkdir(exist_ok=True)

    a = np.asarray(Image.open(src).convert("RGB")).astype(np.int16)
    mn, sat = a.min(2), a.max(2) - a.min(2)

    # 1) bright, neutral pixels connected to the image border = backdrop
    lab, n = ndimage.label((mn >= 226) & (sat <= 16))
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, edge[edge > 0])

    # 2) enclosed see-through holes (under the halo etc.) that match the backdrop exactly
    bgcols = np.array([a[0, 0], a[-1, 0]])
    near = (np.abs(a[:, :, None, :] - bgcols[None, None]).max(-1) <= 5).any(-1)
    idx = np.arange(n + 1)
    size = ndimage.sum(np.ones_like(lab), lab, idx)
    frac = ndimage.mean(near, lab, idx)
    holes = idx[(size > 150) & (frac > 0.9) & (idx > 0)]
    bg |= np.isin(lab, holes)

    # 3) grey ground shadow under the car -> soft black shadow
    ys, _ = np.where(~bg)
    top, bot = ys.min(), ys.max()
    soft = (mn >= 70) & (sat <= 12) & ~bg
    soft[: int(bot - 0.12 * (bot - top))] = False
    lab2, _ = ndimage.label(soft | bg)
    touching = np.unique(lab2[bg])
    shadow = np.isin(lab2, touching[touching > 0]) & soft

    car = ndimage.binary_erosion(~(bg | shadow), iterations=1)
    car_a = ndimage.gaussian_filter(car.astype(np.float32), 0.7)
    lum = a.mean(2)
    sh_a = np.clip((250 - lum) / 250 * 1.6, 0, 0.55) * shadow
    alpha = np.maximum(car_a, sh_a)
    col = np.where((car_a > 0.01)[..., None], a, 0)
    rgba = np.dstack([col, alpha * 255]).clip(0, 255).astype(np.uint8)

    ys, xs = np.where(alpha > 0.02)
    rgba = rgba[
        max(ys.min() - 4, 0) : ys.max() + 5, max(xs.min() - 4, 0) : xs.max() + 5
    ]
    img = Image.fromarray(rgba, "RGBA")
    img.save(dst)
    return img


class CarPanel(ImageMobject):
    """Card image area: striped panel + car, re-composited each frame so the car
    can slide in while being clipped by the panel edges."""

    def __init__(
        self, num, w=848, h=309, nose=CAR_NOSE_X, height=CAR_HEIGHT, ground=CAR_GROUND, **kw
    ):
        self.w, self.h = w, h
        bg = _layer(w, h, rgb(C["card_img"]))
        # band tops scale with the width, the slant stays the same for any height
        s = 130 / 309 * h
        b1 = [(w * 373 / 848, 0), (w, 0), (w, h), (w * 373 / 848 - s, h)]
        b2 = [(w * 785 / 848, 0), (w, 0), (w, h), (w * 785 / 848 - s, h)]
        _poly(bg, b1, rgb(C["card_band"]))
        _poly(bg, b2, rgb(C["card_band2"]))
        bg.alpha_composite(
            _clip(_lines(w, h, 0.42, 46, (255, 255, 255, 20), offset=13), b1)
        )
        self.bg = _done(bg, w, h)[..., :3].astype(np.float32)

        car = processed_car(num)
        ch = round(h * height)
        cw = round(car.width * ch / car.height)
        car = car.convert("RGBa").resize((cw, ch), Image.LANCZOS).convert("RGBA")
        c = np.asarray(car).astype(np.float32)
        self.car_rgb, self.car_a = c[..., :3], c[..., 3:] / 255
        self.cx, self.cy = round(w * nose), round(h * ground) - ch

        super().__init__(self.render(0, 1), **kw)
        self.stretch_to_fit_width(w * U).stretch_to_fit_height(h * U)

    def render(self, dx, alpha):
        out = self.bg.copy()
        ch, cw = self.car_a.shape[:2]
        x = self.cx + int(round(dx))
        x0, x1 = max(x, 0), min(x + cw, self.w)
        if x1 > x0:
            y0 = self.cy
            sa = self.car_a[:, x0 - x : x1 - x]
            dst = out[y0 : y0 + ch, x0:x1]
            dst[:] = self.car_rgb[:, x0 - x : x1 - x] * sa + dst * (1 - sa)
        a = np.full((self.h, self.w, 1), 255 * alpha, np.float32)
        return np.concatenate([out, a], 2).astype(np.uint8)

    def show(self, dx, alpha):
        self.pixel_array = self.render(dx, alpha)


# --------------------------------------------------------------------------- #
#  Track map: centre-line of the outline in assetts/map.png
# --------------------------------------------------------------------------- #
def track_path(x0, y0, x1, y1):
    from skimage import measure

    m = np.asarray(Image.open(ASSETS / "map.png").convert("RGBA"))[..., 3] > 40
    lab, _ = ndimage.label(~m)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    outside = np.isin(lab, edge[edge > 0])
    infield = ~m & ~outside
    f = ndimage.distance_transform_edt(~outside) - ndimage.distance_transform_edt(
        ~infield
    )
    c = max(measure.find_contours(f, 0), key=len)[::6]  # (row, col)

    mh, mw = m.shape
    s = min((x1 - x0) / mw, (y1 - y0) / mh)
    ox, oy = (x0 + x1 - mw * s) / 2, (y0 + y1 - mh * s) / 2
    pts = [P(ox + col * s, oy + row * s) for row, col in c]
    path = VMobject().set_points_smoothly(pts + [pts[0]])
    return path


# --------------------------------------------------------------------------- #
#  Building blocks
# --------------------------------------------------------------------------- #
def car_no(num):
    """Car number as it should be shown (DRIVER_NUMS_DISPLAY in main.py)."""
    return NUM_DISPLAY.get(NUM_TO_DRIVER.get(num), str(num))


def two(n):
    return f"{n:02d}"


def short_name(driver):
    """First name; full name if another driver shares it.
    Anything that isn't in DRIVERS is shown exactly as written."""
    if driver not in data.DRIVERS:
        return driver
    first = driver.split()[0]
    same = [d for d in data.DRIVERS if d.split()[0] == first]
    return first if len(same) == 1 else driver


def meta_row(season_race):
    """'SEASON 6 / RACE 3' in the top right corner."""
    return mono_row(
        [f"SEASON {data.RACE['season']}", "/", f"RACE {season_race}"],
        18,
        C["text"],
        1828,
        109,
        "r",
    )


def make_header(season_race):
    """League mark, season/race and the rule under them: shared by every full-screen graphic."""
    return VGroup(
        poly([(92, 113), (105, 113), (120, 82), (107, 82)], C["accent"]),
        poly([(108, 113), (121, 113), (136, 82), (123, 82)], C["accent"]),
        place(label(LEAGUE, "brand", 28, C["text"]), 154, 110),
        meta_row(season_race),
        hline(92, 1828, 137, C["line"]),
    )


class Card:
    def __init__(self, x0, pos, num):
        driver = NUM_TO_DRIVER[num]
        first, _, last = driver.partition(" ")
        pole = pos == 1
        w, top = 848, 328
        v = VGroup(
            rect(x0, top, x0 + w, top + 3, C["accent"] if pole else C["card_edge"]),
            rect(x0, top + 3, x0 + w, 481, C["card_top"]),
            rect(x0, 790, x0 + w, 858, C["card_bot"]),
            rect(x0 + 22, 350, x0 + 134, 462, C["accent"] if pole else C["box"]),
            place(
                label("POLE" if pole else "GRID", "mono", 11, "#e6e0ff", 0.16),
                x0 + 34,
                373,
            ),
            place(label(two(pos), "display", 56, C["text"]), x0 + 32, 445),
            place(label(first, "name", 50, C["text"]), x0 + 157, 417),
            place(
                label(TEAMS.get(driver, last).upper(), "mono", 15, C["soft"], 0.2),
                x0 + 160,
                452,
            ),
            place(
                label(CAR_MODELS.get(num, CAR_MODEL), "name", 28, C["text"]),
                x0 + 25,
                838,
            ),
            place(
                label(f"CAR N° {car_no(num)}", "mono", 14, C["soft"], 0.2),
                x0 + w - 26,
                831,
                "r",
            ),
        )
        v.save_state()
        self.vec = v
        self.img = CarPanel(num).move_to(P(x0 + w / 2, 481 + 309 / 2))
        self.img_home = self.img.get_center()
        self.group = Group(self.vec, self.img)

    def animate_in(self, run_time=1.0):
        def upd(_, a):
            p = rate_functions.ease_out_cubic(min(a / 0.7, 1))
            off = DOWN * (1 - p) * 40 * U
            self.vec.restore()
            self.vec.shift(off).fade(1 - p)
            self.img.move_to(self.img_home + off)
            self.img.show((1 - rate_functions.ease_out_quart(a)) * 220, p)

        return UpdateFromAlphaFunc(self.group, upd, run_time=run_time)

    def animate_out(self, run_time=0.5):
        def upd(_, a):
            p = rate_functions.ease_in_cubic(a)
            off = LEFT * p * 70 * U
            self.vec.restore()
            self.vec.shift(off).fade(p)
            self.img.move_to(self.img_home + off)
            self.img.show(-p * 120, 1 - p)

        return UpdateFromAlphaFunc(self.group, upd, run_time=run_time)


SLIDE_TIME = 1.5  # whole sequence of sections sliding in / out
SLIDE_EACH = 0.8  # one section's own slide


def _layers(m):
    return list(m.submobjects) if getattr(m, "layered", False) else [m]


def _lagged(anims):
    n = len(anims)
    lag = 0 if n < 2 else (SLIDE_TIME / SLIDE_EACH - 1) / (n - 1)
    return LaggedStart(*anims, lag_ratio=lag, run_time=SLIDE_TIME)


def slide_in(scene, sections):
    """Sections (first = background) slide in from the right one after another,
    over the race footage. Render with -t so the footage shows around them."""
    w = config.frame_width
    sections = [part for m in sections for part in _layers(m)]
    for m in sections:
        m.shift(RIGHT * w)
    scene.add(*sections)
    ease = rate_functions.ease_out_cubic
    scene.play(_lagged([m.animate(rate_func=ease).shift(LEFT * w) for m in sections]))


def slide_out(scene, background, sections=()):
    """Everything slides out to the right, revealing the race footage: the given
    sections rightmost first, then whatever else is on screen (header, rules) as
    one piece, the background last (its layers top-most first) so it never leaves
    ahead of the content."""
    w = config.frame_width
    covered = {id(m) for sec in [background, *sections] for m in sec.get_family()}

    def uncovered(m):
        # Groups left in the scene by earlier animations can hold pieces of a section;
        # moving such a group as well would fight the section's own slide (a jump).
        if not any(id(x) in covered for x in m.get_family()):
            return [m]
        return [u for sub in m.submobjects for u in uncovered(sub)]

    rest = [u for m in scene.mobjects for u in uncovered(m)]
    order = sorted(sections, key=lambda m: -m.get_right()[0])
    if rest:
        order.append(Group(*rest))
    ease = rate_functions.ease_in_cubic
    order += reversed(_layers(background))
    scene.play(_lagged([m.animate(rate_func=ease).shift(RIGHT * w) for m in order]))
    scene.clear()
    scene.wait(0.1)


def play_race_start(scene, idx, carry=None):
    """Title card + starting grid for race `idx` (0 = feature, 1 = sprint), ending by
    sliding out to the right over the race footage.

    Without `carry` it opens the broadcast: the header fades in as the bands sweep in.
    carry = (gbg, header, exit_anim, leftovers) continues from another graphic that is
    on screen over the grid background `gbg` with `header` showing: exit_anim plays as
    the title card comes in, then `leftovers` are removed from the scene."""
    grid = [data.FEATURE_RACE_GRID, data.SPRINT_RACE_GRID][idx]
    rows = [grid[i : i + 2] for i in range(0, len(grid), 2)]
    track = data.RACE["track"].upper()
    zavod = f"ZÁVOD {idx + 1}"
    season_race = data.RACE["races"][idx]

    # ---------------- persistent header ----------------
    base = frame_image(title_base())
    # fixed layer order: grid bg < title bg < bands < everything else (z 0)
    base.set_z_index(-2)
    if carry is None:
        gbg = grid_background_mob()
        header = make_header(season_race)
        scene.add(gbg, base)  # grid background waits underneath the title background
    else:
        gbg, header, exit_anim, leftovers = carry

    # ---------------- title card ----------------
    # each band on its own fixed layer (darkest at the back) so animation order can't restack them
    bands = [
        frame_image(b).set_z_index(-1 + 0.1 * k)
        for k, b in enumerate(title_bands())
    ]
    name = label(track, "display", 128, C["text"])
    if name.width > 880 * U:  # long track names: shrink to fit beside the map
        name = label(track, "display", 128 * 880 * U / name.width, C["text"])
    place(name, 90, 578)
    tag_txt = place(label(zavod, "brand", 24, C["text"]), 110, 672)
    tag_box = rect(92, 634, 92 + tag_txt.width / U + 36, 690, C["accent"])
    footer = VGroup(
        hline(92, 1828, 967, C["line"]),
        mono_row(["NEXT", "/", "STARTING GRID"], 15, C["dim"], 1828, 1007, "r"),
    )
    track_line = track_path(1170, 330, 1840, 720)
    track_line.set_stroke(C["text"], width=7).set_fill(opacity=0)
    track_line.set_stroke(C["bg"], width=14, background=True)

    for b in bands:
        b.shift(RIGHT * 1100 * U)
    if carry is None:
        scene.play(
            FadeIn(header, shift=DOWN * 20 * U),
            LaggedStart(
                *[b.animate.shift(LEFT * 1100 * U) for b in bands], lag_ratio=0.12
            ),
            run_time=1.1,
            rate_func=rate_functions.ease_out_cubic,
        )
    else:
        # swap the race number in the header while the title card slides in
        ease = rate_functions.ease_out_cubic
        new_meta = meta_row(season_race)
        title_in = AnimationGroup(
            FadeIn(base, rate_func=rate_functions.smooth),
            FadeOut(header[3], shift=UP * 12 * U, rate_func=ease),
            FadeIn(new_meta, shift=UP * 12 * U, rate_func=ease),
            LaggedStart(
                *[b.animate(rate_func=ease).shift(LEFT * 1100 * U) for b in bands],
                lag_ratio=0.12,
            ),
            run_time=1.1,
        )
        scene.play(LaggedStart(exit_anim, title_in, lag_ratio=0.45))
        scene.remove(*leftovers)
    scene.play(
        FadeIn(name, shift=RIGHT * 80 * U),
        GrowFromEdge(tag_box, LEFT),
        FadeIn(tag_txt, shift=RIGHT * 30 * U),
        FadeIn(footer),
        Create(track_line, run_time=2.0, rate_func=rate_functions.ease_in_out_sine),
        run_time=0.8,
        rate_func=rate_functions.ease_out_cubic,
    )
    scene.wait(TITLE_HOLD)

    # ---------------- transition to grid ----------------
    sub = mono_row([track, "/", zavod], 17, C["soft"], 92, 195)
    title = place(label("STARTING GRID", "display", 70, C["text"]), 92, 285)
    badge = VGroup(
        rect(1604, 212, 1828, 281, C["badge"]),
        rect(1604, 212, 1609, 281, C["accent"]),
    )
    # grid order: two rows like a real grid. Odd positions on the front (top) row, even
    # positions on the back row, shifted half a slot so each sits under a gap.
    # "GRID" lines up with the front row, "ORDER" with the back row.
    cw, chh, step = 104, 40, 136  # chip width / height, spacing within a row
    front, back = 925, 977  # row tops (12 px gap between rows)
    bottom = VGroup(
        hline(92, 1828, 905, C["line"]),
        place(label("GRID", "mono", 15, C["soft"], 0.14), 92, front + 27),
        place(label("ORDER", "mono", 15, C["soft"], 0.14), 92, back + 27),
    )
    chips = []
    for i, num in enumerate(grid):
        x = 200 + (i // 2) * step + (i % 2) * step / 2
        y = front if i % 2 == 0 else back
        box = rect(x, y, x + cw, y + chh, C["chip"])
        pos_txt = place(
            label(str(i + 1), "mono", 14, C["soft"], 0.1), x + 12, y + 27
        )  # bold position
        num_txt = place(
            label(f"/ {car_no(num)}", "mono_reg", 13, C["soft"], 0.1),
            pos_txt.get_right()[0] / U + 960 + 9,
            y + 27,
        )
        txt = VGroup(pos_txt, num_txt)
        chips.append(VGroup(box, txt))

    ease_in, ease_out = rate_functions.ease_in_quad, rate_functions.ease_out_cubic
    title_out = AnimationGroup(
        FadeOut(
            VGroup(name, tag_box, tag_txt), shift=LEFT * 60 * U, rate_func=ease_in
        ),
        FadeOut(track_line, shift=RIGHT * 120 * U, rate_func=ease_in),
        FadeOut(footer, rate_func=ease_in),
        # each band travels just far enough to clear the frame, so the narrow light
        # bands slide visibly instead of shooting off in a couple of frames
        LaggedStart(
            *[
                b.animate(rate_func=rate_functions.ease_in_sine).shift(
                    RIGHT * d * U
                )
                for b, d in zip(reversed(bands), (420, 480, 800, 1030))
            ],
            lag_ratio=0.1,
        ),
        FadeOut(base, rate_func=rate_functions.smooth),
        run_time=1.2,
    )
    grid_in = AnimationGroup(
        FadeIn(sub, shift=UP * 20 * U, rate_func=ease_out),
        FadeIn(title, shift=UP * 30 * U, rate_func=ease_out),
        FadeIn(badge, shift=LEFT * 30 * U, rate_func=ease_out),
        FadeIn(bottom, rate_func=ease_out),
        LaggedStart(
            *[FadeIn(c, shift=UP * 10 * U, rate_func=ease_out) for c in chips],
            lag_ratio=0.08,
        ),
        run_time=0.8,
    )
    scene.play(LaggedStart(title_out, grid_in, lag_ratio=0.55))
    scene.remove(*bands, base)

    # ---------------- rows ----------------
    row_txt = None
    pos = 0
    for r, row in enumerate(rows):
        cards = [
            Card(x0, pos + k + 1, num)
            for k, (x0, num) in enumerate(zip((92, 980), row))
        ]
        new_row = place(
            label(f"ROW {two(r + 1)}", "display", 40, C["text"]), 1716, 266, "c"
        )
        swaps = [FadeIn(new_row, shift=UP * 20 * U)]
        if row_txt:
            swaps.append(FadeOut(row_txt, shift=UP * 20 * U))
        chip_anims = []
        for i, c in enumerate(chips):
            on = pos <= i < pos + len(row)
            chip_anims += [
                c[0].animate.set_fill(C["accent2"] if on else C["chip"]),
                c[1].animate.set_color(C["text"] if on else C["soft"]),
            ]
        scene.play(
            LaggedStart(*[c.animate_in(1.1) for c in cards], lag_ratio=0.15),
            *swaps,
            *chip_anims,
            run_time=1.25,
        )
        scene.wait(ROW_HOLD)
        if r < len(rows) - 1:
            scene.play(
                LaggedStart(*[c.animate_out(0.45) for c in cards], lag_ratio=0.1)
            )
            for c in cards:
                scene.remove(c.group, c.vec, c.img)
        row_txt, pos = new_row, pos + len(row)

    # ---------------- outro ----------------
    slide_out(
        scene,
        gbg,
        [
            *[c.group for c in cards],
            VGroup(sub, title),
            VGroup(badge, row_txt),
            VGroup(bottom, *chips),
        ],
    )
