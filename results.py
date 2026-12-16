"""
Race results (feature & sprint) and championship standings, rendered with Manim.

Scenes:
    FeatureResults          feature race results, then straight into the sprint race
                            start (title card + starting grid) in one continuous video
    SprintResults           sprint race results, then the championship standings
    ChampionshipStandings   the standings on their own

Render (1080p60):
    manim -qh results.py FeatureResults SprintResults

All data comes from main.py: FEATURE_RACE_RESULTS / SPRINT_RACE_RESULTS (car numbers
in finishing order) and CHAMPIONSHIP_STANDINGS (driver -> points). The podium gets
cards; everyone else goes in a list that scrolls a page at a time when it doesn't fit.
"""

import main as data

# race_start sets up the bundled fonts, so it comes before manim
from race_start import (
    C,
    CAR_MODEL,
    CAR_MODELS,
    NUM_TO_DRIVER,
    TEAMS,
    U,
    Card,
    CarPanel,
    P,
    car_no,
    frame_image,
    grid_background,
    hline,
    label,
    make_header,
    mono_row,
    place,
    play_race_start,
    rect,
    short_name,
    two,
)
from manim import *

# --------------------------------------------------------------------------- #
#  Look & timing
# --------------------------------------------------------------------------- #
HI = "#282044"  # highlighted card header / leader row
ROW_A, ROW_B = "#201a33", "#1b162d"  # alternating list rows

HOLD = 4.0  # seconds on screen before the list starts scrolling
SCROLL_TIME = 0.9  # one page up
SCROLL_HOLD = 3.0  # pause after each page
END_HOLD = 3.0  # after the last row has scrolled in

# z layers: rows (0) < background patches hiding scrolled rows (1) < frame (2)
Z_MASK, Z_FRAME = 1, 2

_BG = None


def background():
    global _BG
    if _BG is None:
        _BG = grid_background()
    return _BG


def bg_patch(x0, y0, x1, y1):
    """A piece of the grid background, drawn over rows that have scrolled out."""
    arr = background()[y0:y1, x0:x1]
    im = ImageMobject(arr)
    im.stretch_to_fit_width((x1 - x0) * U).stretch_to_fit_height((y1 - y0) * U)
    return im.move_to(P((x0 + x1) / 2, (y0 + y1) / 2)).set_z_index(Z_MASK)


def fitted(s, style, cap, color, x, base, max_right, tracking=0.0):
    """Left-aligned label that shrinks until it ends before max_right."""
    while True:
        m = place(label(s, style, cap, color, tracking), x, base)
        if m.get_right()[0] <= P(max_right, 0)[0]:
            return m
        cap *= 0.95


def team(driver):
    return TEAMS.get(driver, driver.split()[-1]).upper()


# --------------------------------------------------------------------------- #
#  Shared page frame: subtitle, title, badge, bottom rule
# --------------------------------------------------------------------------- #
class Titles:
    def __init__(self, sub_parts, title, badge, badge_box=None):
        self.sub = mono_row(sub_parts, 17, C["soft"], 92, 195)
        self.title = place(label(title, "display", 70, C["text"]), 92, 285)
        self.own_box = badge_box is None
        self.box = badge_box or VGroup(
            rect(1604, 202, 1828, 270, C["badge"]),
            rect(1604, 202, 1609, 270, C["accent"]),
        )
        self.badge = place(label(badge, "display", 33, C["text"]), 1718.5, 254, "c")
        self.rule = hline(92, 1828, 959, C["line"])
        for m in self.all():
            m.set_z_index(Z_FRAME)
        self.badge.set_z_index(Z_FRAME + 0.1)  # always above its box

    def all(self):
        return [self.sub, self.title, self.box, self.badge, self.rule]

    def anim_in(self):
        ease = rate_functions.ease_out_cubic
        anims = [
            FadeIn(self.sub, shift=UP * 20 * U, rate_func=ease),
            FadeIn(self.title, shift=UP * 30 * U, rate_func=ease),
            FadeIn(self.badge, shift=LEFT * 30 * U, rate_func=ease),
        ]
        if self.own_box:
            anims += [FadeIn(self.box, shift=LEFT * 30 * U, rate_func=ease)]
            anims += [FadeIn(self.rule, rate_func=ease)]
        return AnimationGroup(*anims, run_time=0.8)

    def anim_out(self, keep_box=False):
        ease = rate_functions.ease_in_quad
        anims = [
            FadeOut(self.sub, shift=UP * 20 * U, rate_func=ease),
            FadeOut(self.title, shift=UP * 20 * U, rate_func=ease),
            FadeOut(self.badge, shift=RIGHT * 30 * U, rate_func=ease),
        ]
        if not keep_box:
            anims += [FadeOut(self.box, shift=RIGHT * 30 * U, rate_func=ease)]
            anims += [FadeOut(self.rule, rate_func=ease)]
        return AnimationGroup(*anims, run_time=0.6)


# --------------------------------------------------------------------------- #
#  Scrolling list
# --------------------------------------------------------------------------- #
class ScrollList:
    """Rows built at slots top, top + pitch, ... inside x0..x1. The first `visible`
    show; the rest wait below the window and scroll up a page at a time, hidden by
    patches of background above and below the window."""

    def __init__(self, rows, x0, x1, top, pitch, visible):
        self.rows, self.pitch, self.visible = rows, pitch, visible
        self.live = list(rows)
        self.masks = []
        if len(rows) > visible:
            self.masks = [
                bg_patch(x0, 0, x1, top),  # rows can leave a page above the window
                bg_patch(x0, top + visible * pitch, x1, 1080),
            ]

    def anim_in(self):
        """Shown rows slide in; waiting rows and masks are added as they are."""
        return LaggedStart(
            *[
                FadeIn(r, shift=LEFT * 40 * U, rate_func=rate_functions.ease_out_cubic)
                for r in self.rows[: self.visible]
            ],
            lag_ratio=0.12,
            run_time=1.0,
        )

    def add_waiting(self, scene):
        scene.add(*self.rows[self.visible :], *self.masks)

    def scroll(self, scene):
        """A page (`visible` rows) at a time; the last step only goes as far as
        needed, so the window always ends full."""
        while len(self.live) > self.visible:
            n = min(self.visible, len(self.live) - self.visible)
            scene.play(
                *[r.animate.shift(UP * n * self.pitch * U) for r in self.live],
                run_time=SCROLL_TIME,
                rate_func=rate_functions.ease_in_out_cubic,
            )
            scene.remove(*self.live[:n])  # now fully above the window
            del self.live[:n]
            scene.wait(SCROLL_HOLD)
        scene.remove(*self.masks)  # nothing left for them to hide
        return len(self.rows) > self.visible

    def anim_out(self):
        return LaggedStart(
            *[
                FadeOut(r, shift=RIGHT * 40 * U, rate_func=rate_functions.ease_in_quad)
                for r in self.live
            ],
            lag_ratio=0.08,
            run_time=0.6,
        )


# --------------------------------------------------------------------------- #
#  Race results
# --------------------------------------------------------------------------- #
# podium cards: x range, top edge, accent thickness, top of the car image,
# position box, its text size, name x / baseline / size, team baseline
PODIUM = {
    1: dict(x=(492, 924), top=380, edge=5, img=525, box=(509, 403, 619, 507),
            pcap=60, nx=636, nb=470, ncap=44, tb=494),
    2: dict(x=(92, 472), top=440, edge=3, img=568, box=(109, 462, 197, 549),
            pcap=46, nx=215, nb=517, ncap=38, tb=541),
    3: dict(x=(944, 1324), top=474, edge=3, img=602, box=(961, 496, 1049, 583),
            pcap=46, nx=1067, nb=551, ncap=38, tb=574),
}  # fmt: skip
CARD_IMG_BOTTOM, CARD_BOTTOM = 855, 911
LIST_X, LIST_TOP, LIST_ROW, LIST_VISIBLE = (1364, 1828), 383, 132, 4


class PodiumCard(Card):
    """Podium card; animates like the starting-grid cards (Card.animate_in/out)."""

    def __init__(self, pos, num):
        k, driver, hi = PODIUM[pos], NUM_TO_DRIVER[num], pos == 1
        (x0, x1), top, img = k["x"], k["top"], k["img"]
        bx0, by0, bx1, by1 = k["box"]
        v = VGroup(
            rect(x0, top, x1, top + k["edge"], C["accent"] if hi else C["box"]),
            rect(x0, top + k["edge"], x1, img, HI if hi else C["card_top"]),
            rect(x0, CARD_IMG_BOTTOM, x1, CARD_BOTTOM, C["card_bot"]),
            rect(bx0, by0, bx1, by1, C["accent"] if hi else C["box"]),
            place(
                label(f"P{pos}", "display", k["pcap"], C["text"]),
                (bx0 + bx1) / 2,
                (by0 + by1) / 2 + k["pcap"] / 2,
                "c",
            ),
            fitted(short_name(driver), "name", k["ncap"], C["text"], k["nx"], k["nb"], x1 - 16),
            fitted(team(driver), "mono", 10, C["soft"], k["nx"] + 1, k["tb"], x1 - 16, 0.2),
            fitted(CAR_MODELS.get(num, CAR_MODEL), "name", 21, C["text"], x0 + 16, 893, x1 - 100),
            place(label(f"N° {car_no(num)}", "mono", 11, C["soft"], 0.2), x1 - 17, 889, "r"),
        )  # fmt: skip
        v.save_state()
        self.vec = v
        h = CARD_IMG_BOTTOM - img
        self.img = CarPanel(num, x1 - x0, h, nose=0.12, height=0.68)
        self.img.move_to(P((x0 + x1) / 2, img + h / 2))
        self.img_home = self.img.get_center()
        self.group = Group(self.vec, self.img)


def result_row(pos, num, slot):
    y = LIST_TOP + slot * LIST_ROW
    x0, x1 = LIST_X
    return VGroup(
        rect(x0, y, x1, y + LIST_ROW, ROW_A if pos % 2 == 0 else ROW_B),
        hline(x0, x1, y, C["line"], px=1.5),
        rect(1386, y + 32, 1464, y + 102, C["box"]),
        place(label(f"P{pos}", "display", 34, C["text"]), 1425, y + 84, "c"),
        fitted(short_name(NUM_TO_DRIVER[num]), "name", 42, C["text"], 1487, y + 88, x1 - 20),
    )  # fmt: skip


class ResultsPage:
    def __init__(self, idx):
        results = [data.FEATURE_RACE_RESULTS, data.SPRINT_RACE_RESULTS][idx]
        track = data.RACE["track"].upper()
        self.titles = Titles(
            [track, "/", f"ZÁVOD {idx + 1}"],
            "RACE RESULTS",
            ["FEATURE", "SPRINT"][idx],
        )
        # P3 first, the winner last
        self.cards = [PodiumCard(p, n) for p, n in reversed(list(enumerate(results[:3], 1)))]
        rest = results[3:]
        self.list = ScrollList(
            [result_row(p, n, i) for i, (p, n) in enumerate(enumerate(rest, 4))],
            *LIST_X, LIST_TOP, LIST_ROW, LIST_VISIBLE,
        )  # fmt: skip
        self.border = rect(LIST_X[0], LIST_TOP - 3, LIST_X[1], LIST_TOP, C["box"])
        self.border.set_z_index(Z_FRAME)
        if not rest:
            self.border.set_opacity(0)

    def anim_in(self, scene):
        self.list.add_waiting(scene)
        return LaggedStart(
            self.titles.anim_in(),
            LaggedStart(*[c.animate_in(1.1) for c in self.cards], lag_ratio=0.2),
            AnimationGroup(
                GrowFromEdge(self.border, LEFT, run_time=0.5), self.list.anim_in()
            ),
            lag_ratio=0.3,
        )

    def show(self, scene):
        scene.wait(HOLD)
        if self.list.scroll(scene):
            scene.wait(END_HOLD)

    def anim_out(self, keep_box=False):
        return AnimationGroup(
            self.titles.anim_out(keep_box),
            LaggedStart(*[c.animate_out(0.45) for c in reversed(self.cards)], lag_ratio=0.1),
            self.list.anim_out(),
            FadeOut(self.border),
        )  # fmt: skip

    def leftovers(self, keep_box=False):
        cards = [m for c in self.cards for m in (c.group, c.vec, c.img)]
        frame = [m for m in self.titles.all() if not keep_box or m is not self.titles.box]
        if keep_box:
            frame = [m for m in frame if m is not self.titles.rule]
        return cards + frame + self.list.live + [self.border]


# --------------------------------------------------------------------------- #
#  Championship standings
# --------------------------------------------------------------------------- #
TABLE_X, TABLE_TOP, TABLE_ROW, TABLE_VISIBLE = (768, 1828), 393, 104, 5


def standings():
    """[(rank, driver, points)], best first; equal points share a rank."""
    pts = data.CHAMPIONSHIP_STANDINGS
    order = sorted(pts, key=lambda d: -pts[d])
    return [(1 + sum(p > pts[d] for p in pts.values()), d, pts[d]) for d in order]


class LeaderCard(Card):
    def __init__(self, driver, points):
        num = data.DRIVER_NUMS[driver]
        v = VGroup(
            rect(92, 328, 728, 332, C["accent"]),
            rect(92, 332, 728, 504, HI),
            rect(92, 851, 728, 912, C["card_bot"]),
            place(label("CHAMPIONSHIP LEADER", "mono", 13, C["soft"], 0.2), 118, 370),
            fitted(short_name(driver), "name", 56, C["text"], 118, 452, 560),
            fitted(team(driver), "mono", 13, C["soft"], 118, 480, 560, 0.2),
            place(label(str(points), "display", 60, C["text"]), 702, 444, "r"),
            place(label("POINTS", "mono", 13, C["soft"], 0.2), 702, 472, "r"),
            fitted(CAR_MODELS.get(num, CAR_MODEL), "name", 22, C["text"], 116, 893, 540),
            place(label(f"CAR N° {car_no(num)}", "mono", 13, C["soft"], 0.2), 702, 889, "r"),
        )  # fmt: skip
        v.save_state()
        self.vec = v
        self.img = CarPanel(num, 636, 347, nose=0.15, height=0.8)
        self.img.move_to(P(410, 504 + 347 / 2))
        self.img_home = self.img.get_center()
        self.group = Group(self.vec, self.img)


def standings_row(rank, driver, points, gap, slot):
    y = TABLE_TOP + slot * TABLE_ROW
    x0, x1 = TABLE_X
    lead = rank == 1
    row = VGroup(
        rect(x0, y, x1, y + TABLE_ROW, HI if lead else ROW_B if rank % 2 == 0 else ROW_A),
        hline(x0, x1, y, C["line"], px=1.5),
        rect(792, y + 19, 865, y + 83, C["accent"] if lead else C["box"]),
        place(label(two(rank), "display", 30, C["text"]), 828.5, y + 66, "c"),
        fitted(short_name(driver), "name", 40, C["text"], 912, y + 76, 1420),
        place(label(str(points), "display", 42, C["text"]), 1577, y + 76, "r"),
        place(label("–" if gap == 0 else f"-{gap}", "mono", 17, C["soft"], 0.1), 1800, y + 62, "r"),
    )  # fmt: skip
    if lead:
        row.add(rect(x0, y, x0 + 5, y + TABLE_ROW, C["accent"]))
    return row


class StandingsPage:
    def __init__(self, badge_box=None):
        a, b = data.RACE["races"]
        self.titles = Titles(
            [f"AFTER RACE {a} & {b}"], "CHAMPIONSHIP STANDINGS", "OVERALL", badge_box
        )
        table = standings()
        _, leader, top = table[0]
        self.card = LeaderCard(leader, top)
        self.list = ScrollList(
            [standings_row(r, d, p, top - p, i) for i, (r, d, p) in enumerate(table)],
            *TABLE_X, TABLE_TOP, TABLE_ROW, TABLE_VISIBLE,
        )  # fmt: skip
        x0, x1 = TABLE_X
        lab = dict(style="mono", cap=13, color=C["soft"], tracking=0.2)
        self.head = VGroup(
            rect(x0, 328, x1, 331, C["box"]),
            rect(x0, 331, x1, 392, C["card_bot"]),
            place(label("RANK", **lab), 792, 368),
            place(label("DRIVER", **lab), 912, 368),
            place(label("POINTS", **lab), 1575, 368, "r"),
            place(label("TO LEADER", **lab), 1800, 368, "r"),
        ).set_z_index(Z_FRAME)

    def anim_in(self, scene):
        self.list.add_waiting(scene)
        return LaggedStart(
            self.titles.anim_in(),
            self.card.animate_in(1.1),
            AnimationGroup(
                FadeIn(self.head, shift=LEFT * 40 * U, rate_func=rate_functions.ease_out_cubic,
                       run_time=0.6),
                self.list.anim_in(),
            ),  # fmt: skip
            lag_ratio=0.3,
        )

    def show(self, scene):
        scene.wait(HOLD)
        if self.list.scroll(scene):
            scene.wait(END_HOLD)


# --------------------------------------------------------------------------- #
#  Scenes
# --------------------------------------------------------------------------- #
def open_page(scene, season_race):
    """Grid background + header (not yet shown)."""
    scene.camera.background_color = C["bg"]
    gbg = frame_image(background()).set_z_index(-3)
    scene.add(gbg)
    return gbg, make_header(season_race).set_z_index(Z_FRAME)


def outro(scene, gbg):
    scene.play(*[FadeOut(m) for m in scene.mobjects if m is not gbg], run_time=0.8)
    scene.wait(0.3)


def header_in(header):
    return FadeIn(header, shift=DOWN * 20 * U, rate_func=rate_functions.ease_out_cubic)


class FeatureResults(Scene):
    """Feature race results, then the sprint race start (title card + grid)."""

    def construct(self):
        gbg, header = open_page(self, data.RACE["races"][0])
        page = ResultsPage(0)
        self.play(header_in(header), page.anim_in(self))
        page.show(self)
        play_race_start(self, 1, carry=(gbg, header, page.anim_out(), page.leftovers()))


class SprintResults(Scene):
    """Sprint race results, then the championship standings."""

    def construct(self):
        gbg, header = open_page(self, data.RACE["races"][1])
        page = ResultsPage(1)
        self.play(header_in(header), page.anim_in(self))
        page.show(self)

        table = StandingsPage(badge_box=page.titles.box)
        self.play(
            LaggedStart(page.anim_out(keep_box=True), table.anim_in(self), lag_ratio=0.4)
        )
        self.remove(*page.leftovers(keep_box=True))
        table.show(self)
        outro(self, gbg)


class ChampionshipStandings(Scene):
    def construct(self):
        gbg, header = open_page(self, data.RACE["races"][1])
        table = StandingsPage()
        self.play(header_in(header), table.anim_in(self))
        table.show(self)
        outro(self, gbg)
