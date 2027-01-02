"""AI-for-Infrastructure reels: Manim scene and component library.

Run through reels.pipeline (it sets REELS_BUILD_DIR). A storyboard scene of type T is drawn by c_T.
Timing comes from timeline.json (measured audio), never from fixed durations; `sync` tokens in a scene
make diagram boxes, steps and code lines appear exactly when they are spoken.
"""
from __future__ import annotations

import json
import math
import os
import random
from pathlib import Path

import manimpango
import numpy as np
from manim import (DOWN, LEFT, ORIGIN, PI, RIGHT, UP, AddTextLetterByLetter, Annulus, Arc, Arrow, Circle, Create,
                   Ellipse, FadeIn, FadeOut, ImageMobject, Line, Polygon, Rectangle, RoundedRectangle, Scene, Text,
                   VGroup, config, linear, rate_functions, smooth)
from PIL import Image, ImageDraw, ImageFilter

from reels.config import ROOT, load_config

CFG = load_config()
config.pixel_width = CFG["video"]["width"]
config.pixel_height = CFG["video"]["height"]
config.frame_width = 9
config.frame_height = 16
config.frame_rate = CFG["video"]["fps"]

P_ = CFG["palette"]
BG, PANEL, PANEL2, BORDER = P_["bg"], P_["panel"], P_["panel2"], P_["border"]
TEXT, MUTED = P_["text"], P_["muted"]
CYAN, YELLOW, GREEN, CORAL, PURPLE, ORANGE = P_["cyan"], P_["yellow"], P_["green"], P_["coral"], P_["purple"], P_["orange"]
FPS = config.frame_rate
# Subtitles sit in a band at about 74% of the height: above the caption / buttons that Facebook Reels and
# YouTube Shorts draw over the bottom of the video. Lesson content stays above that band.
SUB_Y = -3.95
CONTENT_BOTTOM = -3.0
SUB_MAX_CHARS = 22

for _f in CFG["font"]["files"]:
    manimpango.register_font(str(ROOT / _f))
FONT = {"b": CFG["font"]["family"], "r": CFG["font"]["family_regular"], "m": CFG["font"]["mono"]}


def ease_back(t):
    return rate_functions.ease_out_back(t)


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ----------------------------------------------------------------------------------- background
def variation(queue_id: str) -> dict:
    """Small per-video differences (background, accent, hook layout, transitions, outro line) so the
    daily reels are not visual copies of each other. Seeded by the queue id: a lesson always renders
    the same way. Brand pill, subtitles, fonts and text colours stay constant."""
    # Rotations by lesson number: each step size is coprime with its list length, so two consecutive
    # lessons never share an element. The full combination repeats only after 60 lessons.
    glows = [(CYAN, PURPLE), (PURPLE, CYAN), (GREEN, CYAN), (CYAN, ORANGE), (PURPLE, CORAL), (GREEN, PURPLE)]
    pos = ["tr_bl", "tl_br", "top_bottom", "right_left"]
    grids = ["square90", "square120", "dots", "none"]
    accents = [CYAN, GREEN, ORANGE, PURPLE, CORAL]
    motions = ["up", "left", "right", "zoom"]
    lines = ["A new AI lesson every day", "One small AI lesson a day", "AI, one step at a time", "Learn AI in small steps"]
    digits = "".join(ch for ch in queue_id if ch.isdigit())
    n = int(digits) if digits else random.Random(queue_id).randrange(1000)
    return {
        "glow": glows[n % 6],
        "glow_pos": pos[n % 4],
        "grid": grids[(3 * n) % 4],
        "accent": accents[(2 * n) % 5],
        "hook_layout": ["icon_top", "title_top"][n % 2],
        "motion": motions[(3 * n + 1) % 4],
        "outro_line": lines[(n + 1) % 4],
    }


def make_background(path: Path, var: dict | None = None):
    """Dark navy gradient, two soft glows and a faint grid (style varies per video). 1080x1920."""
    var = var or {"glow": (CYAN, PURPLE), "glow_pos": "tr_bl", "grid": "square90"}
    w, h = 1080, 1920
    t = np.linspace(0, 1, h)[:, None, None]
    a, b = np.array(rgb(P_["bg2"]), float), np.array(rgb(P_["bg"]), float)
    arr = np.repeat((a * (1 - t) + b * t).astype(np.uint8), w, axis=1)
    im = Image.fromarray(arr, "RGB").convert("RGBA")
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    boxes = {
        "tr_bl": ([w - 520, 40, w + 260, 820], [-320, h - 900, 420, h - 160]),
        "tl_br": ([-260, 40, 520, 820], [w - 420, h - 900, w + 320, h - 160]),
        "top_bottom": ([140, -260, 940, 520], [140, h - 620, 940, h + 160]),
        "right_left": ([w - 460, 560, w + 300, 1320], [-300, 160, 460, 920]),
    }[var["glow_pos"]]
    d.ellipse(boxes[0], fill=rgb(var["glow"][0]) + (46,))
    d.ellipse(boxes[1], fill=rgb(var["glow"][1]) + (40,))
    im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(150)))
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    if var["grid"] in ("square90", "square120"):
        step = 90 if var["grid"] == "square90" else 120
        for x in range(0, w, step):
            g.line([(x, 0), (x, h)], fill=(255, 255, 255, 9), width=2)
        for y in range(0, h, step):
            g.line([(0, y), (w, y)], fill=(255, 255, 255, 9), width=2)
    elif var["grid"] == "dots":
        for x in range(45, w, 90):
            for y in range(45, h, 90):
                g.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255, 22))
    Image.alpha_composite(im, grid).convert("RGB").save(path)


# ---------------------------------------------------------------------------------------- icons
def icon(name: str, size: float = 1.0, color: str = CYAN, dark: str = PANEL) -> VGroup:
    """Flat vector icons (no image files). Returned centred at the origin, `size` units tall."""
    F = dict(fill_opacity=1, stroke_width=0)
    g = VGroup()

    def rr(w, h, r=0.08, c=color, **k):
        return RoundedRectangle(width=w, height=h, corner_radius=r, fill_color=c, **{**F, **k})

    def dot(x, y, r, c=color):
        return Circle(radius=r, fill_color=c, **F).move_to([x, y, 0])

    def ln(a, b, c=dark, w=4):
        return Line([*a, 0], [*b, 0], stroke_color=c, stroke_width=w)

    if name == "database":
        g.add(Rectangle(width=0.8, height=0.7, fill_color=color, **F))
        g.add(Ellipse(width=0.8, height=0.28, fill_color=color, **F).shift(DOWN * 0.35))
        g.add(Ellipse(width=0.8, height=0.28, fill_color=color, **F).shift(UP * 0.35))
        for y in (0.12, -0.14):
            g.add(Arc(radius=0.4, start_angle=PI, angle=PI, stroke_color=dark, stroke_width=3).stretch(0.35, 1).shift(UP * y))
    elif name == "server":
        for i, y in enumerate((0.33, 0, -0.33)):
            g.add(rr(0.9, 0.26, 0.06).shift(UP * y))
            g.add(dot(-0.33, y, 0.045, dark), ln((-0.18, y), (0.12, y), dark, 3))
            g.add(dot(0.34, y, 0.045, GREEN if i != 1 else YELLOW))
    elif name == "cloud":
        g.add(dot(-0.22, -0.05, 0.22), dot(0.05, 0.08, 0.3), dot(0.3, -0.07, 0.2))
        g.add(rr(0.95, 0.26, 0.13).shift(DOWN * 0.15))
    elif name == "gear":
        pts = []
        for i in range(16):
            r = 0.5 if (i // 2) % 2 == 0 else 0.38
            a = i * PI / 8
            pts.append([r * math.cos(a), r * math.sin(a), 0])
        g.add(Polygon(*pts, fill_color=color, **F), dot(0, 0, 0.17, dark))
    elif name == "doc":
        g.add(rr(0.7, 0.95, 0.07))
        for y in (0.22, 0.04, -0.14, -0.3):
            g.add(ln((-0.22, y), (0.22 if y > -0.3 else 0.05, y), dark, 4))
    elif name == "search":
        g.add(Annulus(inner_radius=0.17, outer_radius=0.29, fill_color=color, **F).shift(UL_ * 0.12))
        g.add(Line([0.18, -0.18, 0], [0.46, -0.46, 0], stroke_color=color, stroke_width=11))
    elif name == "chat":
        g.add(rr(0.95, 0.68, 0.16).shift(UP * 0.1))
        g.add(Polygon([-0.25, -0.2, 0], [-0.1, -0.2, 0], [-0.3, -0.42, 0], fill_color=color, **F))
        for x in (-0.25, 0, 0.25):
            g.add(dot(x, 0.1, 0.06, dark))
    elif name == "user":
        g.add(dot(0, 0.2, 0.2))
        g.add(Arc(radius=0.4, start_angle=0, angle=PI, stroke_width=0, fill_color=color, fill_opacity=1).shift(DOWN * 0.38))
    elif name == "lock":
        g.add(Arc(radius=0.22, start_angle=0, angle=PI, stroke_color=color, stroke_width=9).shift(UP * 0.12))
        g.add(rr(0.7, 0.5, 0.08).shift(DOWN * 0.18), dot(0, -0.18, 0.07, dark))
    elif name == "chip":
        g.add(rr(0.6, 0.6, 0.06))
        for k in (-0.2, 0, 0.2):
            g.add(rr(0.07, 0.16, 0.02).shift([k, 0.38, 0]), rr(0.07, 0.16, 0.02).shift([k, -0.38, 0]),
                  rr(0.16, 0.07, 0.02).shift([0.38, k, 0]), rr(0.16, 0.07, 0.02).shift([-0.38, k, 0]))
        g.add(rr(0.26, 0.26, 0.04, dark))
    elif name == "bulb":
        g.add(dot(0, 0.12, 0.3), rr(0.26, 0.1, 0.03).shift(DOWN * 0.26), rr(0.2, 0.08, 0.03).shift(DOWN * 0.38))
        g.add(ln((-0.1, 0.0), (0.0, -0.12), dark, 3), ln((0.0, -0.12), (0.1, 0.0), dark, 3))
    elif name in ("network", "brain"):
        layers = [[0.3, -0.3], [0.42, 0, -0.42], [0.3, -0.3]]
        xs = [-0.38, 0, 0.38]
        for i in range(2):
            for y1 in layers[i]:
                for y2 in layers[i + 1]:
                    g.add(ln((xs[i], y1), (xs[i + 1], y2), color, 2.5))
        for x, ys in zip(xs, layers):
            for y in ys:
                g.add(dot(x, y, 0.085))
        if name == "brain":
            g.add(Circle(radius=0.56, stroke_color=color, stroke_width=4, fill_opacity=0))
    elif name == "code":
        g.add(Line([-0.12, 0.28, 0], [-0.4, 0, 0], stroke_color=color, stroke_width=9),
              Line([-0.4, 0, 0], [-0.12, -0.28, 0], stroke_color=color, stroke_width=9),
              Line([0.12, 0.28, 0], [0.4, 0, 0], stroke_color=color, stroke_width=9),
              Line([0.4, 0, 0], [0.12, -0.28, 0], stroke_color=color, stroke_width=9),
              Line([0.06, 0.32, 0], [-0.06, -0.32, 0], stroke_color=color, stroke_width=7))
    elif name == "shield":
        g.add(Polygon([-0.4, 0.4, 0], [0.4, 0.4, 0], [0.4, -0.05, 0], [0, -0.5, 0], [-0.4, -0.05, 0], fill_color=color, **F))
        g.add(Line([-0.17, -0.02, 0], [-0.04, -0.15, 0], stroke_color=dark, stroke_width=7),
              Line([-0.04, -0.15, 0], [0.2, 0.15, 0], stroke_color=dark, stroke_width=7))
    elif name == "chart":
        for i, h in enumerate((0.35, 0.6, 0.9)):
            g.add(rr(0.22, h, 0.04).move_to([-0.3 + i * 0.3, -0.45 + h / 2, 0]))
    elif name == "clock":
        g.add(Annulus(inner_radius=0.36, outer_radius=0.47, fill_color=color, **F))
        g.add(Line([0, 0, 0], [0, 0.26, 0], stroke_color=color, stroke_width=7), Line([0, 0, 0], [0.19, -0.08, 0], stroke_color=color, stroke_width=7))
    elif name == "bolt":
        g.add(Polygon([0.1, 0.5, 0], [-0.3, -0.05, 0], [-0.02, -0.05, 0], [-0.12, -0.5, 0], [0.32, 0.08, 0], [0.04, 0.08, 0], fill_color=color, **F))
    elif name == "tag":
        g.add(Polygon([-0.45, 0.2, 0], [0.1, 0.2, 0], [0.45, 0, 0], [0.1, -0.2, 0], [-0.45, -0.2, 0], fill_color=color, **F), dot(-0.3, 0, 0.06, dark))
    elif name == "eye":
        g.add(Ellipse(width=0.95, height=0.55, fill_color=color, **F), dot(0, 0, 0.17, dark), dot(0.05, 0.05, 0.05, color))
    elif name == "check":
        g.add(Line([-0.35, 0, 0], [-0.1, -0.28, 0], stroke_color=GREEN, stroke_width=14), Line([-0.1, -0.28, 0], [0.4, 0.3, 0], stroke_color=GREEN, stroke_width=14))
    elif name == "cross":
        g.add(Line([-0.3, 0.3, 0], [0.3, -0.3, 0], stroke_color=CORAL, stroke_width=14), Line([-0.3, -0.3, 0], [0.3, 0.3, 0], stroke_color=CORAL, stroke_width=14))
    else:
        g.add(dot(0, 0, 0.4))
    g.scale_to_fit_height(size)
    if g.width > size * 1.3:
        g.scale_to_fit_width(size * 1.3)
    return g


UL_ = np.array([-1.0, 1.0, 0.0])


class ReelVideo(Scene):
    # ------------------------------------------------------------------------------ setup
    def setup(self):
        self.build = Path(os.environ["REELS_BUILD_DIR"])
        self.sb = json.loads((self.build / "storyboard.json").read_text(encoding="utf-8"))
        self.tl = {t["id"]: t for t in json.loads((self.build / "timeline.json").read_text(encoding="utf-8"))}
        self.camera.background_color = BG
        self._clock = 0.0
        self._amb: list = []
        self._cw: dict = {}
        self.content: list = []
        self.cur_end = 0.0
        self.rng = random.Random(self.sb["queue_id"])
        self.var = variation(self.sb["queue_id"])
        m = self.var["motion"]
        # entrance offset for staged reveals and the matching exit when a scene clears
        self.enter = {"up": UP * 0.25, "left": LEFT * 0.35, "right": RIGHT * 0.35, "zoom": ORIGIN}[m]
        self.exit_shift = {"up": UP * 0.2, "left": LEFT * 0.3, "right": RIGHT * 0.3, "zoom": ORIGIN}[m]
        self.exit_scale = 0.92 if m == "zoom" else 1.0
        print(f"Variation: {self.var}", flush=True)

    # ------------------------------------------------------------------------------ main loop
    def construct(self):
        self.add_updater(self._tick)
        bg = self.build / "bg.png"
        make_background(bg, self.var)
        self.add(ImageMobject(str(bg)).set_height(16).set_z_index(-30))
        self.build_particles()
        self.build_brand()
        self.build_captions()
        print(f"ReelVideo: {self.sb['queue_id']} {self.sb['title']} | {len(self.sb['scenes'])} scenes", flush=True)
        for s in self.sb["scenes"]:
            tl = self.tl[s["id"]]
            self.wait_until(tl["start"])
            self.cur_end = tl["end"]
            getattr(self, "c_" + s["type"])(s, tl)
            if self.time - tl["end"] > 0.08:
                print(f"  WARNING: {s['id']} overran its audio by {self.time - tl['end']:.2f}s", flush=True)
            self.wait_until(tl["end"])
        self.wait(0.4)

    # ------------------------------------------------------------------------------ timing
    def wait_until(self, t):
        remaining = t - self.time
        if remaining >= 1 / FPS:
            self.wait(remaining)

    def P(self, *anims, rt=0.5, rate=None):
        left = self.cur_end - self.time
        rt = max(1 / FPS, min(rt, left if left > 1 / FPS else rt))
        kw = {"run_time": rt}
        if rate:
            kw["rate_func"] = rate
        self.play(*anims, **kw)

    def beats(self, tl, n, span=1.0, lead=0.1):
        """n absolute times for staged reveals. Uses `sync` times when the scene has them."""
        b = tl["beats"]
        if len(b) == n:
            return list(b)
        s = tl["speech_start"] + lead
        e = tl["speech_start"] + (tl["speech_end"] - tl["speech_start"]) * span - 0.5
        e = max(e, s)
        return [s] if n == 1 else [s + (e - s) * i / (n - 1) for i in range(n)]

    def reveal(self, mob, at, rt=0.45, shift=None):
        self.wait_until(at - 0.05)
        shift = self.enter if shift is None else shift
        self.P(FadeIn(mob, shift=shift, scale=0.92 if self.var["motion"] == "zoom" else 0.97), rt=rt, rate=smooth)

    # ------------------------------------------------------------------------------ ambient
    def ambient(self, mob, kind, **kw):
        self._amb.append({"m": mob, "kind": kind, "last": 0.0, **kw})
        return mob

    def _tick(self, dt):
        if dt <= 0:
            return
        self._clock += dt
        t = self._clock
        for a in self._amb:
            m, k = a["m"], a["kind"]
            if k == "bob":
                off = a["amp"] * math.sin(t * a["freq"] + a["ph"])
                m.shift(UP * (off - a["last"]))
                a["last"] = off
            elif k == "pulse":
                s = 1 + a["amp"] * math.sin(t * a["freq"] + a["ph"])
                m.scale(s / (a["last"] or 1.0))
                a["last"] = s
            elif k == "rise":
                m.shift(UP * a["speed"] * dt)
                if m.get_center()[1] > 8.4:
                    m.set_y(-8.4)

    # ------------------------------------------------------------------------------ text helpers
    def cw(self, size, font="b"):
        """Average character width (scene units) of English text in this font and size."""
        key = (size, font)
        if key not in self._cw:
            sample = "The model reads tokens and predicts the next one in the sequence."
            self._cw[key] = Text(sample, font=FONT[font], font_size=size).width / len(sample)
        return self._cw[key]

    def wrap(self, s, size, max_w, font="b"):
        s = str(s)
        limit = max(6, int(max_w / self.cw(size, font)))
        lines, cur = [], ""
        for w in s.split():
            if cur and len(cur) + 1 + len(w) > limit:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        lines.append(cur)
        return "\n".join(lines)

    def T(self, s, size=48, color=TEXT, font="b", max_w=7.2, wrap=True, align=None):
        s = self.wrap(s, size, max_w, font) if wrap else str(s)
        kw = {"line_spacing": 0.9} if "\n" in s else {}
        t = Text(s, font=FONT[font], font_size=size, color=color, **kw)
        if t.width > max_w:
            t.scale_to_fit_width(max_w)
        return t

    def card(self, w, h, fill=PANEL, stroke=BORDER, r=0.35, sw=3):
        sh = RoundedRectangle(width=w, height=h, corner_radius=r, fill_color="#000000", fill_opacity=0.28,
                              stroke_width=0).shift(DOWN * 0.1)
        rr = RoundedRectangle(width=w, height=h, corner_radius=r, fill_color=fill, fill_opacity=1,
                              stroke_color=stroke, stroke_width=sw)
        return VGroup(sh, rr)

    def pill(self, s, color=CYAN, size=32, fill=PANEL):
        t = self.T(s, size, color, wrap=False, max_w=6.0)
        c = self.card(t.width + 0.7, t.height + 0.42, fill=fill, stroke=color, r=0.4, sw=2.5)
        t.move_to(c[1].get_center())
        return VGroup(c, t)

    def add_content(self, *mobs):
        self.content.extend(mobs)
        return mobs[0] if len(mobs) == 1 else mobs

    def clear_content(self, rt=0.28):
        mobs = [m for m in self.content]
        if mobs:
            self.play(*[FadeOut(m, shift=self.exit_shift, scale=self.exit_scale) for m in mobs], run_time=rt)
            gone = {id(x) for m in mobs for x in m.get_family()}
            self._amb = [a for a in self._amb if id(a["m"]) not in gone]
            self.remove(*mobs)
        self.content = []

    def fit_in(self, group, top=4.35, bottom=CONTENT_BOTTOM, cx=0.0):
        """Scale a group down if it is too tall, then centre it vertically in the safe area."""
        avail = top - bottom
        if group.height > avail:
            group.scale_to_fit_height(avail)
        group.move_to([cx, (top + bottom) / 2, 0])
        return group

    # ------------------------------------------------------------------------------ brand + atmosphere
    def build_brand(self):
        ps = Text("PS>", font=FONT["m"], font_size=26, color=CYAN)
        name = self.T("PowerShell Academy", 28, TEXT, wrap=False, max_w=4.5)
        row = VGroup(ps, name).arrange(RIGHT, buff=0.22)
        c = self.card(row.width + 0.7, row.height + 0.42, fill=PANEL, stroke=BORDER, r=0.4, sw=2)
        row.move_to(c[1].get_center())
        grp = VGroup(c, row).move_to([0, 5.0, 0]).set_z_index(60)
        self.add(grp)

    def build_particles(self):
        for _ in range(16):
            r = self.rng.uniform(0.03, 0.09)
            c = Circle(radius=r, fill_color=self.rng.choice([CYAN, PURPLE, CYAN]), fill_opacity=self.rng.uniform(0.18, 0.4), stroke_width=0)
            c.move_to([self.rng.uniform(-4.3, 4.3), self.rng.uniform(-8, 8), 0]).set_z_index(-20)
            self.ambient(c, "rise", speed=self.rng.uniform(0.15, 0.5))
            self.add(c)

    # ------------------------------------------------------------------------------ subtitles
    @staticmethod
    def caption_chunks(words: list, scene_end: float, max_chars: int = SUB_MAX_CHARS, max_words: int = 4) -> list:
        """Group timed words into short subtitle lines: at most max_words words / max_chars characters,
        breaking after punctuation. Each chunk stays up until the next one starts (or shortly after its
        last word). Returns [{"words": [...], "start", "end"}]."""
        chunks, cur = [], []
        for w in words:
            if cur and len(" ".join(x["text"] for x in cur + [w])) > max_chars:
                chunks.append(cur)
                cur = []
            cur.append(w)
            if len(cur) >= max_words or w["text"][-1:] in ",.?!:;":
                chunks.append(cur)
                cur = []
        if cur:
            chunks.append(cur)
        out = []
        for i, c in enumerate(chunks):
            nxt = chunks[i + 1][0]["start"] if i + 1 < len(chunks) else min(scene_end, c[-1]["end"] + 0.35)
            out.append({"words": c, "start": c[0]["start"], "end": max(nxt, c[-1]["end"])})
        return out

    def build_captions(self):
        """Burned-in subtitles for viewers who scroll with the sound off (not on the outro)."""
        self._caps, self._cap_i, self._cap_shown = [], 0, None
        for s in self.sb["scenes"]:
            tl = self.tl[s["id"]]
            if s["type"] == "outro" or not tl.get("captions"):
                continue
            for ch in self.caption_chunks(tl["captions"], tl["end"]):
                shown = [w["text"] for w in ch["words"]]
                shown[-1] = shown[-1].rstrip(",.;:")           # no trailing comma / full stop on screen
                text = " ".join(shown)
                t = Text(text, font=FONT["b"], font_size=54, color=TEXT, disable_ligatures=True)
                if t.width > 7.8:
                    t.scale_to_fit_width(7.8)
                # glyph ranges per word, for the yellow "now speaking" word (only if glyphs map 1:1)
                # (depending on the Manim version, spaces are or are not glyphs of their own)
                ranges = None
                for gap in (0, 1):
                    rr, k = [], 0
                    for w in shown:
                        rr.append((k, k + len(w)))
                        k += len(w) + gap
                    if k - gap == len(t.submobjects):
                        ranges = rr
                        break
                bg = RoundedRectangle(width=t.width + 0.7, height=t.height + 0.42, corner_radius=0.22,
                                      fill_color="#050b17", fill_opacity=0.78, stroke_width=0)
                g = VGroup(bg, t).move_to([0, SUB_Y, 0])
                self._caps.append({"start": ch["start"], "end": ch["end"], "g": g, "t": t, "ranges": ranges,
                                   "times": [(w["start"], w["end"]) for w in ch["words"]], "hl": None})
        # Every line stays in the scene for the whole video and only its opacity changes. (Swapping lines in
        # and out does not work: during an animation Manim draws a fixed list of objects, so old lines linger.)
        for c in self._caps:
            self._show_caption(c, False)
        self._cap_box = VGroup(*[c["g"] for c in self._caps]).set_z_index(80)
        self._cap_box.add_updater(lambda m, dt: self._update_caption())
        self.add(self._cap_box)

    @staticmethod
    def _show_caption(c, on: bool):
        bg, t = c["g"][0], c["g"][1]
        bg.set_fill(opacity=0.78 if on else 0.0)
        t.set_opacity(1.0 if on else 0.0)

    def _update_caption(self):
        t = self._clock
        while self._cap_i < len(self._caps) and t >= self._caps[self._cap_i]["end"]:
            self._cap_i += 1
        cur = None
        if self._cap_i < len(self._caps) and self._caps[self._cap_i]["start"] - 0.05 <= t:
            cur = self._caps[self._cap_i]
        if cur is not self._cap_shown:
            if self._cap_shown:
                self._show_caption(self._cap_shown, False)
            if cur:
                self._show_caption(cur, True)
            self._cap_shown = cur
        if cur and cur["ranges"]:
            k = 0
            for i, (a, b) in enumerate(cur["times"]):
                if t >= a - 0.03:
                    k = i
            if k != cur["hl"]:
                cur["t"].set_color(TEXT)
                lo, hi = cur["ranges"][k]
                VGroup(*cur["t"].submobjects[lo:hi]).set_color(YELLOW)
                cur["hl"] = k

    # ================================================================================= components
    def c_hook(self, s, tl):
        self.clear_content()
        acc = self.var["accent"]
        tag = self.pill(f"LESSON {self.sb['episode']}", acc, 30)
        ring = Circle(radius=1.45, fill_color=PANEL, fill_opacity=1, stroke_color=acc, stroke_width=5)
        ic = icon(s.get("icon", "brain"), 1.9, acc, PANEL).move_to(ring)
        badge = VGroup(ring, ic)
        title = self.T(s["title"], 80, TEXT, max_w=7.4)
        sub = self.T(s["subtitle"], 44, MUTED, "r", max_w=7.2) if s.get("subtitle") else None
        order = [tag, badge, title] if self.var["hook_layout"] == "icon_top" else [tag, title, badge]
        grp = VGroup(*order, *([sub] if sub else [])).arrange(DOWN, buff=0.55)
        self.fit_in(grp, 4.2, CONTENT_BOTTOM)
        self.add_content(grp)
        # The first frame already shows the lesson label and title (the first second decides the swipe,
        # and it is the frame platforms show before playback starts). Only the icon animates in.
        self.add(tag, title)
        self.P(FadeIn(badge, scale=0.6, rate_func=ease_back), rt=0.5)
        self.ambient(badge, "pulse", amp=0.03, freq=2.4, ph=0)
        if sub:
            self.wait_until(tl["speech_start"] + (tl["speech_end"] - tl["speech_start"]) * 0.45)
            self.P(FadeIn(sub, shift=UP * 0.2), rt=0.5)

    def c_concept(self, s, tl):
        self.clear_content()
        lab = self.pill("CONCEPT", CYAN, 28)
        term = self.T(s["term"], 92, YELLOW, max_w=6.8)
        tc = self.card(7.4, term.height + 1.0, fill=PANEL, stroke=YELLOW, r=0.45, sw=3.5)
        term.move_to(tc[1].get_center())
        head = VGroup(lab, VGroup(tc, term)).arrange(DOWN, buff=0.4)
        dtxt = self.T(s["definition"], 48, TEXT, "r", max_w=6.6)
        dc = self.card(7.4, dtxt.height + 0.9, fill=PANEL2, stroke=BORDER)
        dtxt.move_to(dc[1].get_center())
        defn = VGroup(dc, dtxt)
        parts = [head, defn]
        if s.get("example"):
            ex = self.T("e.g. " + s["example"], 42, CYAN, "r", max_w=6.8)
            parts.append(ex)
        grp = VGroup(*parts).arrange(DOWN, buff=0.5)
        self.fit_in(grp)
        self.add_content(grp)
        times = self.beats(tl, len(parts), span=0.8)
        self.P(FadeIn(head, scale=0.9, rate_func=ease_back), rt=0.55)
        self.ambient(term, "pulse", amp=0.015, freq=2.2, ph=0)
        for m, t in zip(parts[1:], times[1:]):
            self.reveal(m, t)

    def info_card(self, title, text, ic, accent, w=7.4):
        icn = icon(ic or "bulb", 1.3, accent, PANEL2)
        tt = self.T(title, 40, accent, max_w=w - 2.6, wrap=True)
        bt = self.T(text, 46, TEXT, "r", max_w=w - 2.6)
        col = VGroup(tt, bt).arrange(DOWN, buff=0.2, aligned_edge=LEFT)
        h = max(2.2, col.height + 0.8)
        c = self.card(w, h, fill=PANEL2, stroke=accent, r=0.4, sw=3)
        icn.move_to(c[1].get_left() + RIGHT * 0.95)
        col.next_to(icn, RIGHT, buff=0.35)
        col.align_to(icn, LEFT).shift(RIGHT * 1.45)
        col.set_y(c[1].get_center()[1])
        return VGroup(c, icn, col)

    def c_analogy(self, s, tl):
        self.clear_content()
        top = self.info_card(s["like"]["title"], s["like"]["text"], s["like"].get("icon", "user"), CYAN)
        bot = self.info_card(s["is"]["title"], s["is"]["text"], s["is"].get("icon", "brain"), YELLOW)
        arrow = VGroup(Arrow([0, 0.55, 0], [0, -0.55, 0], buff=0, color=MUTED, stroke_width=8, max_tip_length_to_length_ratio=0.5),
                       self.T("in AI & infrastructure", 32, MUTED, "r", wrap=False))
        arrow[1].next_to(arrow[0], RIGHT, buff=0.3)
        grp = VGroup(top, arrow, bot).arrange(DOWN, buff=0.35)
        self.fit_in(grp)
        self.add_content(grp)
        t1, t2 = self.beats(tl, 2, span=0.62)
        self.reveal(top, t1)
        self.reveal(arrow, t2 - 0.35, 0.35)
        self.reveal(bot, t2)

    def node_card(self, label, ic, note, w, h):
        c = self.card(w, h, fill=PANEL2, stroke=CYAN, r=0.35, sw=3.5)
        parts = [c]
        x0 = c[1].get_left()[0] + 0.3
        if ic:
            icn = icon(ic, min(0.95, h * 0.62), CYAN, PANEL2).move_to([x0 + 0.55, c[1].get_center()[1], 0])
            parts.append(icn)
            x0 += 1.25
        lt = self.T(label, 46, TEXT, max_w=w - (x0 - c[1].get_left()[0]) - 0.35, wrap=False)
        if note:
            nt = self.T(note, 30, MUTED, "r", max_w=lt.width + 1.5, wrap=False)
            col = VGroup(lt, nt).arrange(DOWN, buff=0.1, aligned_edge=LEFT)
        else:
            col = VGroup(lt)
        col.move_to([x0 + col.width / 2, c[1].get_center()[1], 0])
        parts.append(col)
        return VGroup(*parts)

    def c_diagram_flow(self, s, tl):
        self.clear_content()
        nodes = s["nodes"]
        n = len(nodes)
        title = self.T(s["title"], 46, MUTED, "r", max_w=7.2) if s.get("title") else None
        avail = 8.5 - (0.9 if title else 0)
        gap = 0.62
        h = min(1.7, (avail - gap * (n - 1)) / n)
        cards = [self.node_card(nd["label"], nd.get("icon"), nd.get("note"), 7.2, h) for nd in nodes]
        arrows = []
        stack = VGroup(*cards).arrange(DOWN, buff=gap)
        for a, b in zip(cards[:-1], cards[1:]):
            arrows.append(Arrow(a[0][1].get_bottom() + DOWN * 0.04, b[0][1].get_top() + UP * 0.04, buff=0, color=CYAN,
                                stroke_width=7, max_tip_length_to_length_ratio=0.45))
        grp = VGroup(*([title] if title else []), stack, *arrows)
        if title:
            stack.next_to(title, DOWN, buff=0.45)
            for ar, (a, b) in zip(arrows, zip(cards[:-1], cards[1:])):
                ar.put_start_and_end_on(a[0][1].get_bottom() + DOWN * 0.04, b[0][1].get_top() + UP * 0.04)
        self.fit_in(grp)
        self.add_content(grp)
        if title:
            self.P(FadeIn(title, shift=DOWN * 0.2), rt=0.35)
        times = self.beats(tl, n, span=0.92)
        for i, (c, t) in enumerate(zip(cards, times)):
            self.wait_until(t - 0.05)
            anims = [FadeIn(c, shift=self.enter, scale=0.97)]
            if i > 0:
                anims.append(Create(arrows[i - 1]))
            self.P(*anims, rt=0.45, rate=smooth)
            self.play(c[0][1].animate.set_stroke(YELLOW, 6), run_time=0.18)
            self.play(c[0][1].animate.set_stroke(CYAN, 3.5), run_time=0.3)

    def list_card(self, title, points, accent, w=7.4):
        tt = self.T(title, 50, accent, max_w=w - 1.0, wrap=False)
        rows = []
        for p in points:
            d = Circle(radius=0.09, fill_color=accent, fill_opacity=1, stroke_width=0)
            t = self.T(p, 42, TEXT, "r", max_w=w - 1.6)
            row = VGroup(d, t).arrange(RIGHT, buff=0.3, aligned_edge=UP)
            d.align_to(t, UP).shift(DOWN * 0.14)
            rows.append(row)
        col = VGroup(tt, *rows).arrange(DOWN, buff=0.22, aligned_edge=LEFT)
        c = self.card(w, col.height + 0.8, fill=PANEL2, stroke=accent, r=0.4, sw=3.5)
        col.move_to(c[1].get_center())
        col.align_to(c[1].get_left() + RIGHT * 0.55, LEFT)
        return VGroup(c, col)

    def c_compare(self, s, tl):
        self.clear_content()
        title = self.T(s["title"], 46, MUTED, "r", max_w=7.2) if s.get("title") else None
        top = self.list_card(s["top"]["title"], s["top"]["points"], CYAN)
        bot = self.list_card(s["bottom"]["title"], s["bottom"]["points"], ORANGE)
        vs = VGroup(Circle(radius=0.42, fill_color=BG, fill_opacity=1, stroke_color=MUTED, stroke_width=3),
                    self.T("vs", 32, MUTED, wrap=False))
        vs[1].move_to(vs[0])
        grp = VGroup(*([title] if title else []), top, vs, bot).arrange(DOWN, buff=0.28)
        self.fit_in(grp)
        self.add_content(grp)
        t1, t2 = self.beats(tl, 2, span=0.7)
        if title:
            self.P(FadeIn(title), rt=0.3)
        self.reveal(top, t1)
        self.reveal(vs, t2 - 0.3, 0.3)
        self.reveal(bot, t2)

    def c_steps(self, s, tl):
        self.clear_content()
        steps = s["steps"]
        title = self.T(s["title"], 46, MUTED, "r", max_w=7.2) if s.get("title") else None
        rows = []
        for i, st in enumerate(steps, 1):
            num = VGroup(Circle(radius=0.42, fill_color=CYAN, fill_opacity=1, stroke_width=0), self.T(str(i), 44, BG, wrap=False))
            num[1].move_to(num[0])
            t = self.T(st, 46, TEXT, "r", max_w=5.4)
            h = max(1.5, t.height + 0.7)
            c = self.card(7.4, h, fill=PANEL2, stroke=BORDER)
            num.move_to(c[1].get_left() + RIGHT * 0.8)
            t.next_to(num, RIGHT, buff=0.4).align_to(num, LEFT).shift(RIGHT * 0.95)
            t.set_y(c[1].get_center()[1])
            rows.append(VGroup(c, num, t))
        grp = VGroup(*([title] if title else []), *rows).arrange(DOWN, buff=0.4)
        self.fit_in(grp)
        self.add_content(grp)
        if title:
            self.P(FadeIn(title), rt=0.3)
        for r, t in zip(rows, self.beats(tl, len(rows), span=0.92)):
            self.reveal(r, t)

    def bubble(self, label, text, accent, fill, w=7.0):
        lab = self.T(label, 30, accent, wrap=False)
        body = self.T(text, 40, TEXT, "r", max_w=w - 0.9)
        col = VGroup(lab, body).arrange(DOWN, buff=0.18, aligned_edge=LEFT)
        c = self.card(w, col.height + 0.75, fill=fill, stroke=accent, r=0.38, sw=3)
        col.move_to(c[1].get_center())
        col.align_to(c[1].get_left() + RIGHT * 0.45, LEFT)
        return VGroup(c, col), body

    def c_chat_example(self, s, tl):
        self.clear_content()
        u, _ = self.bubble(s.get("prompt_label", "You"), s["prompt"], CYAN, PANEL2)
        a, abody = self.bubble(s.get("reply_label", "AI"), s["reply"], GREEN, PANEL)
        grp = VGroup(u, a).arrange(DOWN, buff=0.55)
        a.shift(RIGHT * 0.1)
        u.shift(LEFT * 0.1)
        self.fit_in(grp)
        self.add_content(grp)
        t1, t2 = self.beats(tl, 2, span=0.6)
        self.reveal(u, t1)
        self.wait_until(t2 - 0.05)
        self.P(FadeIn(a[0], shift=UP * 0.2), rt=0.35)
        n = max(1, len(abody.submobjects))
        self.add(a[1])          # label + reply text; the letter-by-letter animation starts from an empty text
        speech_left = max(1.0, tl["speech_end"] - self.time - 0.3)
        self.P(AddTextLetterByLetter(abody, time_per_char=min(0.04, speech_left / n), run_time=speech_left), rt=speech_left)

    def c_code_snippet(self, s, tl):
        self.clear_content()
        lines = s["lines"]
        bar = VGroup(*[Circle(radius=0.09, fill_color=c, fill_opacity=1, stroke_width=0) for c in (CORAL, YELLOW, GREEN)]).arrange(RIGHT, buff=0.16)
        ttl = self.T(s.get("title", "terminal"), 30, MUTED, "m", wrap=False, max_w=5)
        txts = []
        for ln_ in lines:
            col = GREEN if ln_.startswith("#") else (CYAN if ln_.startswith("$") else TEXT)
            txts.append(self.T(ln_, 38, col, "m", max_w=6.5, wrap=False))
        block = VGroup(*txts).arrange(DOWN, buff=0.3, aligned_edge=LEFT)
        w = 7.4
        panel = self.card(w, block.height + 1.7, fill="#0A1120", stroke=BORDER, r=0.3, sw=3)
        bar.move_to(panel[1].get_corner(UP + LEFT) + RIGHT * 0.75 + DOWN * 0.45)
        ttl.move_to(panel[1].get_top() + DOWN * 0.45)
        block.move_to(panel[1].get_center() + DOWN * 0.3)
        block.align_to(panel[1].get_left() + RIGHT * 0.5, LEFT)
        parts = [VGroup(panel, bar, ttl)]
        out = None
        if s.get("output"):
            o = self.T(s["output"], 38, GREEN, "m", max_w=6.8)
            oc = self.card(w, o.height + 0.8, fill=PANEL, stroke=GREEN, r=0.3, sw=3)
            o.move_to(oc[1].get_center())
            out = VGroup(oc, o)
            parts.append(out)
        allg = VGroup(VGroup(parts[0], block), *([out] if out else [])).arrange(DOWN, buff=0.45)
        self.fit_in(allg)
        self.add_content(allg)
        self.P(FadeIn(parts[0], scale=0.95), rt=0.4)
        times = self.beats(tl, len(lines), span=0.8)
        for tx, t in zip(txts, times):
            self.wait_until(t - 0.05)
            self.add(tx)
            self.P(AddTextLetterByLetter(tx, time_per_char=0.02, run_time=0.45), rt=0.45)
        if out:
            self.reveal(out, max(times[-1] + 0.9, tl["speech_end"] - 1.4))

    def c_big_number(self, s, tl):
        self.clear_content()
        parts = []
        if s.get("icon"):
            parts.append(icon(s["icon"], 1.6, CYAN, BG))
        val = self.T(s["value"], 190, YELLOW, wrap=False, max_w=7.2)
        lab = self.T(s["label"], 54, TEXT, "r", max_w=7.0)
        grp = VGroup(*parts, val, lab).arrange(DOWN, buff=0.6)
        self.fit_in(grp)
        self.add_content(grp)
        self.P(*[FadeIn(m, scale=0.8, rate_func=ease_back) for m in grp[:-1]], rt=0.6)
        self.ambient(val, "pulse", amp=0.02, freq=2.0, ph=0)
        self.reveal(lab, tl["speech_start"] + (tl["speech_end"] - tl["speech_start"]) * 0.4)

    def c_quiz(self, s, tl):
        self.clear_content()
        qt = self.T(s["question"], 54, TEXT, max_w=6.8)
        qc = self.card(7.4, qt.height + 1.0, fill=PANEL, stroke=YELLOW, r=0.45, sw=3.5)
        qt.move_to(qc[1].get_center())
        q = VGroup(qc, qt)
        rows = []
        for i, o in enumerate(s["options"]):
            lab = VGroup(Circle(radius=0.4, fill_color=BORDER, fill_opacity=1, stroke_width=0), self.T("ABC"[i], 40, TEXT, wrap=False))
            lab[1].move_to(lab[0])
            t = self.T(o, 46, TEXT, "r", max_w=5.4)
            h = max(1.4, t.height + 0.6)
            c = self.card(7.4, h, fill=PANEL2, stroke=BORDER)
            lab.move_to(c[1].get_left() + RIGHT * 0.75)
            t.next_to(lab, RIGHT, buff=0.4).align_to(lab, LEFT).shift(RIGHT * 0.9)
            t.set_y(c[1].get_center()[1])
            rows.append(VGroup(c, lab, t))
        grp = VGroup(q, *rows).arrange(DOWN, buff=0.4)
        self.fit_in(grp)
        self.add_content(grp)
        self.P(FadeIn(q, scale=0.95), rt=0.45)
        times = self.beats(tl, 3, span=0.5)
        for r, t in zip(rows, times):
            self.reveal(r, t, 0.4)
        b = tl["beats"]
        reveal_t = b[0] if len(b) == 1 else tl["speech_start"] + 0.72 * (tl["speech_end"] - tl["speech_start"])
        self.wait_until(reveal_t - 0.05)
        ans = rows[s["answer"] - 1]
        others = [r for i, r in enumerate(rows) if i != s["answer"] - 1]
        self.P(ans[0][1].animate.set_stroke(GREEN, 7).set_fill("#123524", 1), ans[1][0].animate.set_fill(GREEN),
               *[o.animate.set_opacity(0.35) for o in others], rt=0.5)
        self.ambient(ans, "pulse", amp=0.02, freq=3.0, ph=0)

    def c_takeaway(self, s, tl):
        self.clear_content()
        lab = self.pill("REMEMBER", GREEN, 30)
        ic = icon(s.get("icon", "bulb"), 1.7, YELLOW, PANEL)
        txt = self.T(s["text"], 58, TEXT, max_w=6.6)
        c = self.card(7.4, txt.height + 1.1, fill=PANEL, stroke=GREEN, r=0.45, sw=4)
        txt.move_to(c[1].get_center())
        grp = VGroup(lab, ic, VGroup(c, txt)).arrange(DOWN, buff=0.5)
        self.fit_in(grp)
        self.add_content(grp)
        self.P(FadeIn(lab), FadeIn(ic, scale=0.6, rate_func=ease_back), rt=0.5)
        self.ambient(ic, "pulse", amp=0.04, freq=2.6, ph=0)
        self.reveal(grp[2], tl["speech_start"] + 0.3, 0.5)

    def c_outro(self, s, tl):
        self.clear_content()
        brand = CFG["brand"]
        ps = Text("PS>", font=FONT["m"], font_size=64, color=CYAN)
        pc = self.card(ps.width + 0.9, ps.height + 0.9, fill=PANEL, stroke=CYAN, r=0.4, sw=4)
        ps.move_to(pc[1].get_center())
        logo = VGroup(pc, ps)
        name = self.T(brand["name"], 76, TEXT, max_w=7.4, wrap=False)
        tag = self.T(brand["series"], 42, MUTED, "r", max_w=7.2)
        msg = self.T(s.get("message", self.var["outro_line"]), 46, YELLOW, max_w=7.2)
        web = self.pill(brand["website"], CYAN, 38)
        grp = VGroup(logo, name, tag, msg, web).arrange(DOWN, buff=0.5)
        self.fit_in(grp)
        self.add_content(grp)
        self.P(FadeIn(logo, scale=0.6, rate_func=ease_back), rt=0.55)
        self.ambient(logo, "pulse", amp=0.03, freq=2.4, ph=0)
        self.P(FadeIn(name, shift=UP * 0.2), FadeIn(tag, shift=UP * 0.2), rt=0.5)
        self.reveal(msg, tl["speech_start"] + 0.5)
        self.reveal(web, tl["speech_start"] + (tl["speech_end"] - tl["speech_start"]) * 0.6)
