"""
The full-screen broadcast graphics, rendered with Manim:

    Intro         feature race start (title card + starting grid), slides out into the race
    Intermission  slides in, feature race results, sprint race start, slides out into the race
    Outro         slides in, sprint race results, championship standings, fades out

Render (1080p60; -t = transparent, so the race footage shows as they slide in and out):
    manim -qh -t -a broadcast.py
    manim -qh -t broadcast.py Intermission

Output: media/videos/broadcast/1080p60/<Scene>.mov
The overlays (replay, penalty, onboard) are separate: see overlays.py.
"""

import main as data

# race_start sets up the bundled fonts, so it comes before manim
from race_start import C, play_race_start
from results import ResultsPage, StandingsPage, enter, fade_out, open_page
from manim import *


class Intro(Scene):
    """Feature race start; ends by sliding out into the race."""

    def construct(self):
        self.camera.background_color = C["bg"]
        play_race_start(self, 0)


class Intermission(Scene):
    """Slides in over the feature race: its results, then the sprint race start,
    which ends by sliding out into the sprint race."""

    def construct(self):
        gbg, header = open_page(self, data.RACE["races"][0])
        page = ResultsPage(0)
        enter(self, gbg, header, page)
        page.show(self)
        play_race_start(self, 1, carry=(gbg, header, page.anim_out(), page.leftovers()))


class Outro(Scene):
    """Slides in over the sprint race: its results, then the championship standings."""

    def construct(self):
        gbg, header = open_page(self, data.RACE["races"][1])
        page = ResultsPage(1)
        enter(self, gbg, header, page)
        page.show(self)

        table = StandingsPage(badge_box=page.titles.box)
        self.play(
            LaggedStart(page.anim_out(keep_box=True), table.anim_in(self), lag_ratio=0.4)
        )
        self.remove(*page.leftovers(keep_box=True))
        table.show(self)
        fade_out(self, gbg)
