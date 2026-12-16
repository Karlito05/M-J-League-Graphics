"""
Broadcast overlays, rendered with Manim as transparent videos to drop straight onto
an editing timeline. Each one sits flush against its screen edge and slides in
from (and back out to) that edge:

  * Replay              – REPLAY bug, top left
  * Penalty<nn><Name>   – PENALTY bug, top right, one scene per entry in main.PENALTIES
  * Onboard<Name>       – ONBOARD name strap, bottom right, one scene per driver in main.DRIVERS

Render (-t = transparent background, output is .mov with alpha):
    manim -qh -t -a overlays.py                          # everything
    manim -qh -t overlays.py Replay                      # one scene
    manim -qh -t overlays.py OnboardMartinKratochvil Penalty01HonzaJelinek

Output: media/videos/overlays/1080p60/<SceneName>.mov
"""

import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# race_start sets up the bundled fonts and the 1920x1080 pixel helpers
from race_start import P, U, label, place
from manim import *

import main as data

# --------------------------------------------------------------------------- #
#  Look, placement & timing (px on the 1920x1080 frame, seconds)
# --------------------------------------------------------------------------- #
C = dict(
    bg="#100e1c",
    panel="#201a33",
    text="#fff9ef",
    sub="#c1bcb8",
    tag="#6155f5",
    b1="#291875",
    b2="#4d33d6",
    b3="#654cf4",
    b3p="#6249f0",
)

# Each graphic is drawn in its mockup's own pixels, then scaled to its on-screen
# height. Horizontally it is always flush with its screen edge.
REPLAY_TOP, REPLAY_HEIGHT = 75, 120
PENALTY_TOP, PENALTY_HEIGHT = 75, 120
ONBOARD_TOP, ONBOARD_HEIGHT = 800, 125

REPLAY_HOLD = 15.0
PENALTY_HOLD = 10.0
ONBOARD_HOLD = 30.0

IN_TIME = 0.75  # box slide-in
SETTLE = 0.25  # bands/text finishing after the box has arrived
OUT_TIME = 0.55  # box slide-out
OUT_DELAY = 0.12  # text starts fading before the box leaves
TAIL = 0.1  # empty frames at the very end

# shadow: box alpha, blur radius, vertical offset (px on screen, as in the mockups)
SHADOW = (0.34, 4, 4)


# --------------------------------------------------------------------------- #
#  Easing
# --------------------------------------------------------------------------- #
def clamp01(x):
    return min(max(x, 0.0), 1.0)


def ease_out_cubic(x):
    return 1 - (1 - clamp01(x)) ** 3


def ease_out_quart(x):
    return 1 - (1 - clamp01(x)) ** 4


def ease_in_cubic(x):
    return clamp01(x) ** 3


# --------------------------------------------------------------------------- #
#  Geometry helpers
# --------------------------------------------------------------------------- #
def clip_x(pts, x0, x1):
    """Clip a convex polygon to x0 <= x <= x1 (Sutherland–Hodgman, two edges)."""
    for inside, edge in ((lambda p: p[0] >= x0, x0), (lambda p: p[0] <= x1, x1)):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if inside(b):
                if not inside(a):
                    out.append(_cross(a, b, edge))
                out.append(b)
            elif inside(a):
                out.append(_cross(a, b, edge))
        pts = out
        if not pts:
            break
    return pts


def _cross(a, b, x):
    t = (x - a[0]) / (b[0] - a[0])
    return (x, a[1] + t * (b[1] - a[1]))


def shadow_image(w, h):
    """Soft drop shadow (as a raster) for a w x h box; returns (image, padding)."""
    a, blur, dy = SHADOW
    pad = blur * 4
    sh = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(sh).rectangle(
        [pad, pad + dy, pad + w - 1, pad + dy + h - 1], fill=round(255 * a)
    )
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    rgba = np.zeros((sh.height, sh.width, 4), np.uint8)
    rgba[..., 3] = np.asarray(sh)
    im = ImageMobject(rgba)
    im.stretch_to_fit_width(sh.width * U).stretch_to_fit_height(sh.height * U)
    return im, pad


# --------------------------------------------------------------------------- #
#  Overlay: a box that slides in from its screen edge
# --------------------------------------------------------------------------- #
class Overlay:
    """Mixed into a Scene. Subclasses describe the design in mockup px:
    a BW x BH box; panel() = mobjects fixed to the box; bands() = [(points, colour)]
    with their own lagging motion, clipped to the box; texts() = [(mobject,
    slide-in distance in px)]. SIDE = +1: flush right, enters from the right;
    -1: flush left, enters from the left."""

    BW = BH = 1
    SIDE = +1
    TOP = HEIGHT = 0
    HOLD = 5.0
    HAS_SHADOW = True

    def panel(self):
        return []

    def bands(self):
        return []

    def texts(self):
        return []

    # ---- mockup px -> screen ----
    def setup_box(self):
        self.k = self.HEIGHT / self.BH  # screen px per mockup px
        self.w = self.BW * self.k
        self.x0 = 1920 - self.w if self.SIDE > 0 else 0.0

    def to_screen(self, pts, dx=0.0):
        return [P(self.x0 + dx + x * self.k, self.TOP + y * self.k) for x, y in pts]

    def shape(self, pts, color):
        return Polygon(
            *self.to_screen(pts), stroke_width=0, fill_color=color, fill_opacity=1
        )

    def rect(self, x0, y0, x1, y1, color):
        return self.shape([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color)

    def text(self, s, style, cap, color, x, base, track=0.0, max_right=None):
        """Text whose ink starts at x on baseline `base` (mockup px); `track` = extra
        mockup px between letters. Shrinks to keep its ink left of max_right."""
        cap, track = cap * self.k, track * self.k
        limit = None if max_right is None else P(self.x0 + max_right * self.k, 0)[0]
        while True:
            m = label(s, style, cap, color, track * 0.7 / cap)
            place(m, self.x0 + x * self.k, self.TOP + base * self.k)
            if limit is None or m.get_right()[0] <= limit:
                return m
            cap, track = cap * 0.97, track * 0.97

    # ---- animation ----
    def state(self, t):
        """Box offset, per-band offsets and per-text (offset, opacity) at time t."""
        s = self.SIDE
        t_out = IN_TIME + SETTLE + self.HOLD
        if t < t_out:
            box = s * self.dist * (1 - ease_out_quart(t / IN_TIME))
            bands = [
                s * 110 * (1 - ease_out_cubic((t - 0.1 - 0.07 * i) / 0.6))
                for i in range(len(self.band_pts))
            ]
            texts = []
            for i, (_, dist) in enumerate(self.text_mobs):
                p = ease_out_cubic((t - 0.32 - 0.08 * i) / 0.5)
                texts.append((s * dist * (1 - p), p))
        else:
            u = t - t_out
            box = s * self.dist * ease_in_cubic((u - OUT_DELAY) / OUT_TIME)
            bands = [0.0] * len(self.band_pts)
            p = 1 - clamp01(u / 0.2)
            texts = [(-s * 20 * (1 - p), p) for _ in self.text_mobs]
        return box, bands, texts

    def apply(self, t):
        box, bands, texts = self.state(t)
        for m, home in self.fixed:
            m.move_to(home + RIGHT * box * U)
        for m, pts, off in zip(self.band_mobs, self.band_pts, bands):
            clipped = clip_x([(x + off / self.k, y) for x, y in pts], 0, self.BW)
            if len(clipped) < 3:
                m.set_fill(opacity=0)
                continue
            corners = self.to_screen(clipped, box)
            m.set_points_as_corners([*corners, corners[0]]).set_fill(opacity=1)
        for (m, _), home, (off, op) in zip(self.text_mobs, self.text_homes, texts):
            m.move_to(home + RIGHT * (box + off) * U).set_opacity(op)

    def construct(self):
        self.setup_box()
        bands = self.bands()
        self.band_pts = [pts for pts, _ in bands]
        self.band_mobs = [self.shape(pts, col) for pts, col in bands]
        self.text_mobs = self.texts()
        self.text_homes = [m.get_center() for m, _ in self.text_mobs]

        fixed, pad = self.panel(), 0
        if self.HAS_SHADOW:
            sh, pad = shadow_image(round(self.w), self.HEIGHT)
            sh.move_to(P(self.x0 + self.w / 2, self.TOP + self.HEIGHT / 2))
            fixed.insert(0, sh)
        self.fixed = [(m, m.get_center()) for m in fixed]
        self.dist = self.w + pad  # takes box and shadow fully off screen

        layers = fixed + self.band_mobs + [m for m, _ in self.text_mobs]
        everything = Group(*layers)
        self.add(*layers)
        self.apply(0)

        t_in = IN_TIME + SETTLE
        self.play(
            UpdateFromAlphaFunc(everything, lambda _, a: self.apply(a * t_in)),
            run_time=t_in,
            rate_func=linear,
        )
        self.wait(self.HOLD)
        t_out, dur = t_in + self.HOLD, OUT_DELAY + OUT_TIME
        self.play(
            UpdateFromAlphaFunc(everything, lambda _, a: self.apply(t_out + a * dur)),
            run_time=dur,
            rate_func=linear,
        )
        self.remove(*layers)
        self.wait(TAIL)


# --------------------------------------------------------------------------- #
#  The designs (coordinates in each mockup's own pixels)
# --------------------------------------------------------------------------- #
class Replay(Overlay, Scene):
    BW, BH, SIDE = 302, 91, -1
    TOP, HEIGHT, HOLD = REPLAY_TOP, REPLAY_HEIGHT, REPLAY_HOLD
    K = 0.4  # slant: dx per dy

    def panel(self):
        return [self.rect(0, 0, self.BW, self.BH, C["bg"])]

    def bands(self):
        k, h = self.K, self.BH
        return [  # darkest (widest) first, so the lighter ones sit on top
            ([(0, 0), (78.6, 0), (78.6 - k * h, h), (0, h)], C["b1"]),
            ([(0, 0), (50.6, 0), (50.6 - k * h, h), (0, h)], C["b2"]),
            ([(0, 0), (24.6, 0), (0, 24.6 / k)], C["tag"]),
        ]

    def texts(self):
        return [(self.text("REPLAY", "display", 44, C["text"], 84, 67.5, 1.6), 60)]


class _Onboard(Overlay):
    BW, BH, SIDE = 617, 127, +1
    TOP, HEIGHT, HOLD = ONBOARD_TOP, ONBOARD_HEIGHT, ONBOARD_HOLD
    K, BAR = 0.4, 43.5  # slant, height of the top bar
    NAME = ""

    def panel(self):
        bw, bh, bar, k = self.BW, self.BH, self.BAR, self.K
        return [
            self.rect(0, 0, bw, bh, C["panel"]),
            self.rect(0, 0, bw, bar, C["bg"]),
            self.shape([(0, 0), (192.5, 0), (192.5 - k * bar, bar), (0, bar)], C["tag"]),
        ]  # fmt: skip

    def bands(self):
        bw, bh, k = self.BW, self.BH, self.K
        b3_y = 55.25  # where the lightest band meets the right edge
        return [
            ([(546.5, 0), (bw, 0), (bw, bh), (546.5 - k * bh, bh)], C["b1"]),
            ([(599.5, 0), (bw, 0), (bw, bh), (599.5 - k * bh, bh)], C["b2"]),
            ([(bw, b3_y), (bw, bh), (bw - k * (bh - b3_y), bh)], C["b3"]),
        ]

    def texts(self):
        return [
            (self.text("ONBOARD", "mono", 15.5, C["text"], 23, 30, 0.2), 30),
            (self.text(self.NAME, "name", 43.5, C["text"], 24.5, 110, max_right=480), 60),
        ]  # fmt: skip


class _Penalty(Overlay):
    BW, BH, SIDE = 1315, 182, +1
    TOP, HEIGHT, HOLD = PENALTY_TOP, PENALTY_HEIGHT, PENALTY_HOLD
    K = 0.372
    HAS_SHADOW = False
    WHO = WHAT = REASON = ""

    def strip(self, x0, x1):  # slanted band between two edges (x at the top)
        k, h = self.K, self.BH
        return [(x0, 0), (x1, 0), (x1 - k * h, h), (x0 - k * h, h)]

    def panel(self):
        k, h = self.K, self.BH
        return [
            self.rect(0, 0, self.BW, h, C["bg"]),
            self.shape([(0, 0), (549.4, 0), (549.4 - k * h, h), (0, h)], C["b2"]),
            self.shape(self.strip(549.4, 598.9), C["b1"]),
        ]

    def bands(self):
        bw, bh, k = self.BW, self.BH, self.K
        b3_y = 63  # where the lightest band meets the right edge
        return [
            (self.strip(1263.9, 1400), C["b1"]),
            (self.strip(1300.4, 1400), C["b2"]),
            ([(bw, b3_y), (bw, bh), (bw - k * (bh - b3_y), bh)], C["b3p"]),
        ]

    def texts(self):
        line1 = f"{self.WHAT} - {self.WHO}"
        return [
            (self.text("PENALTY", "display", 88, C["text"], 42, 132, 3.1), 60),
            (self.text(line1, "name", 57, C["text"], 616, 93, max_right=1180), 50),
            (self.text(self.REASON.upper(), "mono_reg", 33, C["sub"], 619, 142, 0.45, max_right=1180), 40),
        ]  # fmt: skip


# --------------------------------------------------------------------------- #
#  One scene per driver / penalty
# --------------------------------------------------------------------------- #
def camel(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    words = "".join(c if c.isalnum() else " " for c in s).split()
    return "".join(w[:1].upper() + w[1:] for w in words)


def short_name(driver):
    """First name, as in the mockup; full name if another driver shares it.
    Anything that isn't in DRIVERS is shown exactly as written."""
    if driver not in data.DRIVERS:
        return driver
    first = driver.split()[0]
    same = [d for d in data.DRIVERS if d.split()[0] == first]
    return first if len(same) == 1 else driver


for _name in data.DRIVERS:
    _cls = f"Onboard{camel(_name)}"
    globals()[_cls] = type(_cls, (_Onboard, Scene), {"NAME": _name})

for _i, (_who, _what, _why) in enumerate(getattr(data, "PENALTIES", []), 1):
    _cls = f"Penalty{_i:02d}{camel(_who)}"
    globals()[_cls] = type(
        _cls,
        (_Penalty, Scene),
        {"WHO": short_name(_who), "WHAT": _what, "REASON": _why},
    )
