#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Draws the app icons of the iOS UltraTheme and writes one resource overlay for each app.

Everything is drawn here from plain shapes. The visible part of an icon is 72 by 72, and the
canvas of the platform leaves 18 around it.

usage: generate.py [--preview FILE.svg]     (needs fontTools for the numbers)
"""
import functools
import math
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).parent
AIR = 18
NOTE = "<!-- Copyright (C) 2026 The Angel OS Project. SPDX-License-Identifier: Apache-2.0\n     Written by icons/generate.py. -->"


# Shapes are lists of (command, points), with absolute M, L, C and Z.
def moved(path, dx=0, dy=0, turn=0, scale=1):
    c, s = math.cos(math.radians(turn)) * scale, math.sin(math.radians(turn)) * scale
    return [(k, [(x * c - y * s + dx, x * s + y * c + dy) for x, y in p]) for k, p in path]


def poly(*points):
    return [("M", [points[0]])] + [("L", [p]) for p in points[1:]] + [("Z", [])]


def oval(cx, cy, rx, ry=None):
    ry = ry or rx
    k = 0.5523
    return [
        ("M", [(cx + rx, cy)]),
        ("C", [(cx + rx, cy + ry * k), (cx + rx * k, cy + ry), (cx, cy + ry)]),
        ("C", [(cx - rx * k, cy + ry), (cx - rx, cy + ry * k), (cx - rx, cy)]),
        ("C", [(cx - rx, cy - ry * k), (cx - rx * k, cy - ry), (cx, cy - ry)]),
        ("C", [(cx + rx * k, cy - ry), (cx + rx, cy - ry * k), (cx + rx, cy)]),
        ("Z", []),
    ]


def back(path):
    """The same outline the other way round, to cut a hole."""
    points = [p for _, ps in path for p in ps]
    kinds = [k for k, _ in path]
    out = [("M", [points[-1]])]
    at = len(points) - 1
    for kind in reversed(kinds[1:]):
        if kind == "Z":
            continue
        n = 3 if kind == "C" else 1
        out.append((kind, [points[at - i - 1] for i in range(n)]))
        at -= n
    return out + [("Z", [])]


def box(x, y, w, h, r=0.0):
    if r <= 0:
        return poly((x, y), (x + w, y), (x + w, y + h), (x, y + h))
    r = min(r, w / 2, h / 2)
    k = r * 0.4477
    a, b = x + w, y + h
    return [
        ("M", [(x + r, y)]), ("L", [(a - r, y)]), ("C", [(a - k, y), (a, y + k), (a, y + r)]),
        ("L", [(a, b - r)]), ("C", [(a, b - k), (a - k, b), (a - r, b)]),
        ("L", [(x + r, b)]), ("C", [(x + k, b), (x, b - k), (x, b - r)]),
        ("L", [(x, y + r)]), ("C", [(x, y + k), (x + k, y), (x + r, y)]), ("Z", []),
    ]


def bar(x1, y1, x2, y2, width):
    """A line with round ends."""
    length = math.hypot(x2 - x1, y2 - y1)
    turn = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return moved(box(-width / 2, -width / 2, length + width, width, width / 2), x1, y1, turn)


def gear(cx, cy, tip, root, teeth):
    points = []
    step = 2 * math.pi / teeth
    for i in range(teeth):
        for part, r in ((-0.30, root), (-0.17, tip), (0.17, tip), (0.30, root)):
            a = (i + part) * step - math.pi / 2
            points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return poly(*points)


class Fade:
    """Colors from a point to another, or from a center outwards if [radius] is given."""

    def __init__(self, stops, x1=36, y1=0, x2=36, y2=72, radius=None):
        self.stops = [(i / (len(stops) - 1), s) if isinstance(s, str) else s for i, s in enumerate(stops)]
        self.at = (x1, y1, x2, y2)
        self.radius = radius


@functools.lru_cache
def letters(weight):
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    font = TTFont(HERE.parent / "fonts" / "Inter.ttf")
    axes = {a.axisTag: a.defaultValue for a in font["fvar"].axes}
    axes["wght"] = weight
    if "opsz" in axes:
        axes["opsz"] = max(a.maxValue for a in font["fvar"].axes if a.axisTag == "opsz")
    return instantiateVariableFont(font, axes)


def words(text, x, y, size, weight):
    """Letters with their middle at [x] and standing on [y]."""
    from fontTools.pens.basePen import BasePen

    font = letters(weight)
    glyphs, names, scale = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    out, at = [], 0

    class Pen(BasePen):
        def _moveTo(self, p):
            out.append(("M", [(p[0] + at, p[1])]))

        def _lineTo(self, p):
            out.append(("L", [(p[0] + at, p[1])]))

        def _curveToOne(self, a, b, c):
            out.append(("C", [(p[0] + at, p[1]) for p in (a, b, c)]))

        def _closePath(self):
            out.append(("Z", []))

    for letter in text:
        name = names[ord(letter)]
        glyphs[name].draw(Pen(glyphs))
        at += glyphs[name].width
    return [(k, [(x + (px - at / 2) * scale, y - py * scale) for px, py in p]) for k, p in out]


def num(v):
    return ("%.2f" % v).rstrip("0").rstrip(".") if "." in "%.2f" % v else "%.2f" % v


def text_of(path):
    return " ".join(k + " ".join(num(x) + "," + num(y) for x, y in p) for k, p in path)


def argb(color):
    color = color.lstrip("#")
    return ("FF" + color if len(color) == 6 else color).upper()


# Drawings: lists of (path, fill, alpha).
WHITE = Fade(["#FFFFFF", "#FFFFFF", "#D6F5DA"], y1=14, y2=60)


def handset():
    shape = [
        ("M", [(-27, -1)]), ("C", [(-27, -9), (-13, -13.5), (0, -13.5)]), ("C", [(13, -13.5), (27, -9), (27, -1)]),
        ("L", [(27, 3)]), ("C", [(27, 6.2), (25, 7.6), (22, 7)]), ("L", [(14.5, 5.6)]),
        ("C", [(11.8, 5), (10.8, 3.4), (10.6, 1)]), ("L", [(10.4, -1.6)]),
        ("C", [(10.3, -3.2), (9.4, -4), (7.8, -4.3)]), ("C", [(3, -5.1), (-3, -5.1), (-7.8, -4.3)]),
        ("C", [(-9.4, -4), (-10.3, -3.2), (-10.4, -1.6)]), ("L", [(-10.6, 1)]),
        ("C", [(-10.8, 3.4), (-11.8, 5), (-14.5, 5.6)]), ("L", [(-22, 7)]),
        ("C", [(-25, 7.6), (-27, 6.2), (-27, 3)]), ("Z", []),
    ]
    return [(moved(shape, 33.6, 38.4, -135, 0.98), WHITE, 1)]


def bubble():
    shape = oval(36, 34.6, 26.2, 21.4)
    tail = [("M", [(15.5, 44)]), ("C", [(17.5, 50), (15.5, 54), (12, 56.6)]), ("C", [(12, 57.4), (22, 57), (28, 52)]), ("Z", [])]
    return [(shape, WHITE, 1), (tail, WHITE, 1)]


def compass():
    dial = Fade(["#53BDF9", "#1C62F2"], y1=7, y2=65)
    out = [(oval(36, 36, 28.8), dial, 1)]
    ticks = []
    for i in range(60):
        a = math.radians(i * 6)
        inner = 23.4 if i % 5 == 0 else 24.8
        ticks += moved(poly((-0.26, -27), (0.26, -27), (0.26, -inner), (-0.26, -inner)), 36, 36, math.degrees(a))
    out.append((ticks, "#FFFFFF", 0.85))
    out.append((moved(poly((0, -26), (4, 0), (-4, 0)), 36, 36, 45), "#FF3B30", 1))
    out.append((moved(poly((0, 26), (4, 0), (-4, 0)), 36, 36, 45), "#FFFFFF", 1))
    out.append((moved(poly((0, 26), (4, 0), (0, 0)), 36, 36, 45), "#CFD8E6", 0.7))
    out += [(oval(36, 36, 2.7), "#FF3B30", 1), (oval(36, 36, 1.3), "#FFFFFF", 0.85)]
    return out


def cog():
    metal = Fade(["#FBFBFD", "#C9C9CF"], y1=8, y2=64)
    ring = gear(36, 36, 28.6, 25.6, 40) + back(oval(36, 36, 20.8))
    out = [(moved(gear(0, 0, 16.4, 14.2, 28), 36, 36), "#FFFFFF", 0.28)]
    for i in range(3):
        out.append((moved(poly((-1.9, -2), (1.9, -2), (2.8, -22), (-2.8, -22)), 36, 36, 60 + i * 120), metal, 1))
    out.append((ring, metal, 1))
    out.append((oval(36, 36, 5), metal, 1))
    out.append((oval(36, 36, 2), "#7E7E86", 1))
    return out


def lens():
    glow = Fade(["#F4F8FF", "#8FB2FF", (1, "#002A3A78")], y1=17, y2=36)
    fan = [("M", [(36, 36)]), ("L", [(24.6, 22.6)]), ("C", [(28.4, 16.6), (43.6, 16.6), (47.4, 22.6)]), ("Z", [])]
    out = [
        (oval(36, 36, 28.8), Fade(["#77777B", "#4A4A4E"], y1=7, y2=65), 1),
        (oval(36, 36, 26.8), "#101014", 1),
        (oval(36, 36, 24.6), Fade(["#3A5291", "#1B2549", "#0A0B14"], 36, 38, radius=25), 1),
        (oval(36, 36, 13.4), Fade(["#07080F", "#10172F"], 36, 36, radius=14), 0.75),
        (fan, glow, 1),
    ]
    # Lights at the bottom, each between two arcs.
    for y, half, deep, alpha in ((45.4, 11.4, 6.4, 0.95), (50.4, 10.6, 4.4, 0.6), (54, 8.4, 2.8, 0.35)):
        arc = [("M", [(36 - half, y)]), ("C", [(36 - half * 0.5, y + deep), (36 + half * 0.5, y + deep), (36 + half, y)]),
               ("C", [(36 + half * 0.5, y + deep * 0.52), (36 - half * 0.5, y + deep * 0.52), (36 - half, y)]), ("Z", [])]
        out.append((arc, "#A9C4FF", alpha))
    return out


def petals():
    colors = ["#FF9500", "#FFCC00", "#5AC431", "#1FA97A", "#2C86F2", "#8A55D9", "#F0419B", "#FF4B4B"]
    leaf = box(-7.4, -28.4, 14.8, 25.6, 7.4)
    return [(moved(leaf, 36, 36, i * 45), c, 0.84) for i, c in enumerate(colors)]


def folder():
    rear = [("M", [(9.4, 19)]), ("C", [(9.4, 16.4), (10.8, 15), (13.4, 15)]), ("L", [(24.6, 15)]), ("C", [(26.4, 15), (27.2, 15.4), (28.4, 16.6)]),
            ("L", [(29.4, 17.6)]), ("C", [(30.6, 18.8), (31.4, 19.2), (33.2, 19.2)]), ("L", [(58.4, 19.2)]), ("C", [(61, 19.2), (62.4, 20.6), (62.4, 23.2)]),
            ("L", [(62.4, 40)]), ("L", [(9.4, 40)]), ("Z", [])]
    return [(rear, Fade(["#3FA4F5", "#1C7FE6"], y1=15, y2=30), 1), (box(10.6, 21.4, 50.6, 9, 3), "#E4F2FF", 0.92),
            (box(9.4, 23, 53, 34.4, 4.6), Fade(["#57B6FB", "#1C7DF0"], y1=23, y2=57), 1)]


def person():
    grey = Fade(["#B2AA9E", "#8F877B"], y1=14, y2=60)
    return [
        (box(63, 0, 9, 24), "#59B6F2", 1), (box(63, 24, 9, 24), "#F5A03B", 1), (box(63, 48, 9, 24), "#57C764", 1),
        (box(62.2, 0, 1.2, 72), "#000000", 0.10),
        (oval(32, 36, 23.4) + back(oval(32, 36, 21.4)), grey, 1),
        (oval(32, 30, 7.8, 8.8), grey, 1),
        ([("M", [(16.6, 50.6)]), ("C", [(19, 43.6), (26, 41.4), (32, 41.4)]), ("C", [(38, 41.4), (45, 43.6), (47.4, 50.6)]),
          ("C", [(43.4, 55), (38, 57.4), (32, 57.4)]), ("C", [(26, 57.4), (20.6, 55), (16.6, 50.6)]), ("Z", [])], grey, 1),
    ]


def melody():
    pink = Fade(["#FFFFFF", "#FFE3E8", "#FFB9C5"], y1=10, y2=62)
    beam = poly((26, 17.4), (53, 11.4), (53, 21.8), (26, 27.8))
    return [
        (beam, pink, 1),
        (poly((26, 20), (30, 20), (30, 53), (26, 53)), pink, 1),
        (poly((49, 14), (53, 14), (53, 48), (49, 48)), pink, 1),
        (moved(oval(0, 0, 7.4, 6), 23, 54, -18), pink, 1),
        (moved(oval(0, 0, 7.4, 6), 46, 49, -18), pink, 1),
    ]


def wave():
    heights = [4, 9, 16, 26, 38, 30, 44, 34, 22, 30, 16, 9, 4]
    out = []
    for i, h in enumerate(heights):
        x = 36 + (i - 6) * 4.4
        out.append((box(x - 1.15, 36 - h / 2, 2.3, h, 1.15), "#FF453A" if i < 7 else "#FFFFFF", 1))
    out.append((box(35.4 + 2.2, 9, 1.3, 54, 0.6), "#3D8BFF", 1))
    return out


def sums():
    out = [(box(18.2, 9.2, 35.8, 53.6, 5), Fade(["#2A2A2C", "#141416"], y1=9, y2=63), 1),
           (box(22.6, 13.6, 27, 13.6, 1.8), Fade(["#66666A", "#8E8E92"], y1=13, y2=27), 1)]
    for row in range(3):
        for column in range(3):
            y = 34.8 + row * 9.9
            fill = Fade(["#FFA62E", "#FF8500"], y1=y - 3.7, y2=y + 3.7) if column == 2 else Fade(["#FFFFFF", "#D3D3D6"], y1=y - 3.7, y2=y + 3.7)
            out.append((oval(26 + column * 10.05, y, 3.7), fill, 1))
    return out


def faders():
    out = []
    for i, (at, color) in enumerate(((0.62, "#FF9F0A"), (0.28, "#30D158"), (0.5, "#40C8E0"), (0.36, "#BF5AF2"))):
        x = 16.5 + i * 13
        y = 14 + 44 * at
        out += [(box(x - 1.4, 14, 2.8, 44, 1.4), "#FFFFFF", 0.22), (box(x - 1.4, y, 2.8, 58 - y, 1.4), color, 1),
                (oval(x, y, 5.2), Fade(["#FFFFFF", "#DADADF"], y1=y - 5, y2=y + 5), 1)]
    return out


def card():
    shape = [("M", [(22, 12)]), ("L", [(42, 12)]), ("L", [(54, 24)]), ("L", [(54, 56)]), ("C", [(54, 58.6), (52.6, 60), (50, 60)]),
             ("L", [(22, 60)]), ("C", [(19.4, 60), (18, 58.6), (18, 56)]), ("L", [(18, 16)]), ("C", [(18, 13.4), (19.4, 12), (22, 12)]), ("Z", [])]
    gold = Fade(["#FFE08A", "#E9B44A"], y1=30, y2=52)
    lines = box(25.6, 31, 20.8, 20, 4) + back(box(26.8, 32.2, 18.4, 17.6, 3))
    return [(shape, Fade(["#FFFFFF", "#E2EDFF"], y1=12, y2=60), 1), (box(25, 30.4, 22, 21.2, 4.4), gold, 1),
            (box(35.4, 30.4, 1.2, 21.2) + box(25, 37, 22, 1.2) + box(25, 43.8, 22, 1.2), "#9A6B12", 0.55)]


def dial():
    """The face fills the icon, so that the marks end on a line that is almost square."""
    def edge(a):
        return 31.4 / (abs(math.sin(a)) ** 5 + abs(math.cos(a)) ** 5) ** 0.2

    minutes, hours = [], []
    for i in range(60):
        a = math.radians(i * 6)
        end = edge(a)
        if i % 5 == 0:
            hours += moved(box(-0.38, -end, 0.76, end - 25.3), 36, 36, i * 6)
        else:
            minutes += moved(box(-0.3, -end, 0.6, 5), 36, 36, i * 6)
    out = [(minutes, "#1C1C1E", 0.24), (hours, "#1C1C1E", 0.95)]
    for hour in (12, 3, 6, 9):
        a = math.radians(hour * 30)
        out.append((words(str(hour), 36 + 20 * math.sin(a), 36 - 19 * math.cos(a) + 3.4, 9.4, 500), "#1C1C1E", 1))
    return out


def hand(length, width, turn, color="#0C0C0E"):
    shape = box(-0.5, -6.4, 1, 6.4) + box(-width / 2, -length, width, length - 5.2, width / 2)
    return [(moved(shape, 36, 36, turn), color, 1), (oval(36, 36, 1.7), color, 1)]


def second(turn=180):
    return [(moved(box(-0.32, -28.4, 0.64, 34, 0.32), 36, 36, turn), "#FF9500", 1), (oval(36, 36, 1.35), "#FF9500", 1), (oval(36, 36, 0.6), "#FFFFFF", 1)]


def clock():
    return hand(16.6, 2.3, 305) + hand(28, 2.3, 60) + second()


def day():
    """For the places that show the icon of the package. The launcher writes the date of today."""
    return [(words("17", 36, 60, 44.6, 330), "#1C1C1E", 1), (box(25, 11.4, 22, 9.4, 3), "#EE383B", 1)]


GREEN = Fade(["#50EA68", "#21B637"])
PAPER = Fade(["#FFFFFF", "#E5E5E6"])
NIGHT = Fade(["#2D2C2D", "#131313"])

# name: (package, resource type and name, background, foreground, one color)
ICONS = {
    "Dialer": ("com.android.dialer", "mipmap/ic_launcher", GREEN, handset),
    "Messaging": ("com.android.messaging", "mipmap/ic_launcher", GREEN, bubble),
    "Jelly": ("org.lineageos.jelly", "mipmap/ic_launcher", PAPER, compass),
    "Settings": ("com.android.settings", "drawable/ic_launcher_settings", Fade(["#A2A1A8", "#525257"]), cog),
    "Aperture": ("org.lineageos.aperture", "mipmap/ic_launcher", Fade(["#CFCFCE", "#98989B"]), lens),
    "Glimpse": ("org.lineageos.glimpse", "mipmap/ic_launcher", PAPER, petals),
    "DocumentsUI": ("com.android.documentsui", "mipmap/ic_launcher", PAPER, folder),
    "Contacts": ("com.android.contacts", "mipmap/ic_launcher", Fade(["#E9E4DB", "#CBC4B8"]), person),
    "Twelve": ("org.lineageos.twelve", "mipmap/ic_launcher", Fade(["#FF4A69", "#FC0029"]), melody),
    "Recorder": ("org.lineageos.recorder", "mipmap/ic_launcher", NIGHT, wave),
    "ExactCalculator": ("com.android.calculator2", "mipmap/ic_launcher", Fade(["#DEDEE0", "#BCBCC0"]), sums),
    "AudioFX": ("org.lineageos.audiofx", "mipmap/ic_launcher", NIGHT, faders),
    "Stk": ("com.android.stk", "mipmap/ic_launcher", Fade(["#24ABF2", "#195AEB"]), card),
    "Etar": ("org.lineageos.etar", "mipmap/ic_launcher", PAPER, day),
    "DeskClock": ("com.android.deskclock", "mipmap/ic_launcher", PAPER, lambda: dial() + clock()),
}


def vector(drawing, mono=False):
    out = ['<?xml version="1.0" encoding="utf-8"?>', NOTE,
           '<vector xmlns:android="http://schemas.android.com/apk/res/android"',
           '    xmlns:aapt="http://schemas.android.com/aapt"',
           '    android:width="108dp"', '    android:height="108dp"',
           '    android:viewportWidth="108"', '    android:viewportHeight="108">',
           f'    <group android:translateX="{AIR}" android:translateY="{AIR}">']
    for path, fill, alpha in drawing:
        shade = f' android:fillAlpha="{num(alpha)}"' if alpha < 1 else ""
        data = text_of(path)
        if mono or isinstance(fill, str):
            color = "#FFFFFFFF" if mono else "#" + argb(fill)
            out.append(f'        <path android:fillColor="{color}"{shade} android:pathData="{data}" />')
            continue
        x1, y1, x2, y2 = fill.at
        where = (f'android:type="radial" android:centerX="{num(x1)}" android:centerY="{num(y1)}" android:gradientRadius="{num(fill.radius)}"'
                 if fill.radius else
                 f'android:startX="{num(x1)}" android:startY="{num(y1)}" android:endX="{num(x2)}" android:endY="{num(y2)}"')
        out.append(f'        <path{shade} android:pathData="{data}">')
        out.append('            <aapt:attr name="android:fillColor">')
        out.append(f'                <gradient {where}>')
        out += [f'                    <item android:offset="{num(o)}" android:color="#{argb(c)}" />' for o, c in fill.stops]
        out += ['                </gradient>', '            </aapt:attr>', '        </path>']
    return "\n".join(out + ["    </group>", "</vector>", ""])


def ground(fill):
    return [(box(-AIR, -AIR, 108, 108), fill, 1)]


def adaptive(back="angel_back", front="angel_front"):
    return "\n".join(['<?xml version="1.0" encoding="utf-8"?>', NOTE,
                      '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">',
                      f'    <background android:drawable="@drawable/{back}" />',
                      f'    <foreground android:drawable="@drawable/{front}" />',
                      '</adaptive-icon>', ""])


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def svg_of(drawing, ident):
    defs, body = [], []
    for i, (path, fill, alpha) in enumerate(drawing):
        color = fill
        if not isinstance(fill, str):
            name = f"g{ident}_{i}"
            x1, y1, x2, y2 = fill.at
            stops = "".join(f'<stop offset="{o}" stop-color="#{argb(c)[2:]}" stop-opacity="{int(argb(c)[:2], 16) / 255:.3f}"/>' for o, c in fill.stops)
            defs.append(f'<radialGradient id="{name}" gradientUnits="userSpaceOnUse" cx="{x1}" cy="{y1}" r="{fill.radius}">{stops}</radialGradient>' if fill.radius else
                        f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops}</linearGradient>')
            color = f"url(#{name})"
        body.append(f'<path d="{text_of(path)}" fill="{color}" fill-opacity="{alpha}"/>')
    return "<defs>" + "".join(defs) + "</defs>" + "".join(body)


def preview(file):
    cells = []
    for i, (name, (_, _, back_, front)) in enumerate(ICONS.items()):
        x, y = 12 + (i % 5) * 90, 12 + (i // 5) * 90
        cells.append(f'<svg x="{x}" y="{y}" width="72" height="72" viewBox="0 0 72 72"><clipPath id="c{i}"><path d="{text_of(box(0, 0, 72, 72, 18))}"/></clipPath>'
                     f'<g clip-path="url(#c{i})">{svg_of(ground(back_) + front(), i)}</g></svg>')
    pathlib.Path(file).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1392" height="834" viewBox="0 0 464 278"><rect width="464" height="278" fill="#6f8f9f"/>{"".join(cells)}</svg>', encoding="utf-8")


if __name__ == "__main__":
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1])
        sys.exit()

    out = HERE / "overlays"
    names = []
    for app, (package, resource, back_, front) in ICONS.items():
        folder_, name = out / app, resource.split("/")[1]
        shutil.rmtree(folder_, ignore_errors=True)
        kind = "drawable" if resource.startswith("drawable") else "mipmap-anydpi"
        write(folder_ / "res" / "drawable" / "angel_back.xml", vector(ground(back_)))
        write(folder_ / "res" / "drawable" / "angel_front.xml", vector(front()))
        write(folder_ / "res" / kind / f"{name}.xml", adaptive())
        if app == "DeskClock":
            # The hands are turned by whoever shows it. Each takes one level a minute, as the
            # ones of the app do.
            layers = {"hour": (hand(16.6, 2.3, 0), 300, 5300), "minute": (hand(28, 2.3, 0), 60, 60060), "second": (second(0), 180, 6180)}
            items = []
            for part, (drawing, start, end) in layers.items():
                write(folder_ / "res" / "drawable" / f"angel_{part}.xml", vector(drawing))
                items += ["    <item>", f'        <rotate android:drawable="@drawable/angel_{part}"', f'            android:fromDegrees="{start}" android:toDegrees="{end}"',
                          '            android:pivotX="50%" android:pivotY="50%" />', "    </item>"]
            write(folder_ / "res" / "drawable" / "angel_hands.xml", "\n".join(['<?xml version="1.0" encoding="utf-8"?>', NOTE,
                  '<layer-list xmlns:android="http://schemas.android.com/apk/res/android">'] + items + ["</layer-list>", ""]))
            write(folder_ / "res" / "drawable" / "angel_face.xml", vector(ground(back_) + dial()))
            write(folder_ / "res" / kind / "launcher_clock.xml", adaptive("angel_face", "angel_hands"))
        write(folder_ / "AndroidManifest.xml", "\n".join(['<?xml version="1.0" encoding="utf-8"?>', NOTE,
              '<manifest xmlns:android="http://schemas.android.com/apk/res/android"', f'    package="org.theangelos.icons.{app.lower()}">',
              '    <application android:hasCode="false" />', f'    <overlay android:targetPackage="{package}" />', "</manifest>", ""]))
        names.append(f"AngelIcon{app}")
    modules = ["// Copyright (C) 2026 The Angel OS Project", "// SPDX-License-Identifier: Apache-2.0", "// Written by icons/generate.py.", "",
               "package {", '    default_applicable_licenses: ["Android-Apache-2.0"],', "}", ""]
    for app, module in zip(ICONS, names):
        modules += ["runtime_resource_overlay {", f'    name: "{module}",', f'    manifest: "{app}/AndroidManifest.xml",', f'    resource_dirs: ["{app}/res"],',
                    "    // What is not in the app itself, as the layers, needs numbers of its own.",
                    '    aaptflags: ["--allow-reserved-package-id", "--package-id", "0x64"],',
                    "    product_specific: true,", '    sdk_version: "current",', "}", ""]
    write(out / "Android.bp", "\n".join(modules))
    write(HERE / "icons.mk", "\n".join(["# Written by icons/generate.py. Angel Studio turns them on with the iOS UltraTheme.", "PRODUCT_PACKAGES += \\"] + [f"    {n} \\" for n in names[:-1]] + [f"    {names[-1]}", ""]))
