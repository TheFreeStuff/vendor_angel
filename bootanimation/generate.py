#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Renders the boot animation: a glass halo is traced, wings unfold below it, light circles.

Needs numpy and Pillow. Use --still FILE to render a contact sheet instead of the archive.
"""

import io
import math
import pathlib
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = pathlib.Path(__file__).parent
SIZE, FPS = 800, 40  # 40 divides 120 Hz evenly.
INTRO, LOOP, OUTRO = 92, 120, 18

AZURE = np.array([0.20, 0.52, 1.00])
CYAN = np.array([0.45, 0.93, 1.00])
VIOLET = np.array([0.62, 0.46, 1.00])
WHITE = np.array([1.0, 1.0, 1.0])

HALO = (400.0, 190.0, 118.0, 33.0)
# Root, control and tip of each right-hand feather, then its half width.
FEATHERS = [
    ((424, 470), (560, 470), (716, 262), 25),
    ((424, 488), (560, 512), (704, 366), 23),
    ((424, 504), (545, 546), (668, 450), 20),
    ((424, 518), (515, 570), (610, 514), 17),
]

yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64) + 0.5


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def ease_out(t):
    return 1 - (1 - np.clip(t, 0, 1)) ** 3


def coverage(d):
    return np.clip(0.5 - d, 0, 1)


def halo_fields():
    cx, cy, rx, ry = HALO
    px, py = (xx - cx) / rx, (yy - cy) / ry
    k = np.hypot(px, py) + 1e-9
    dist = (k - 1) * k / (np.hypot(px / rx, py / ry) + 1e-9)
    angle = np.arctan2(py, px)
    # Nearer at the bottom, so thicker there.
    width = 7.0 + 3.0 * np.sin(angle)
    return dist, angle, width


def feather_fields(feather, mirror):
    p0, p1, p2, half = feather
    x = SIZE - xx if mirror else xx
    best = np.full(xx.shape, 1e9)
    along = np.zeros(xx.shape)
    side = np.zeros(xx.shape)
    for s in np.linspace(0, 1, 160):
        bx = (1 - s) ** 2 * p0[0] + 2 * s * (1 - s) * p1[0] + s * s * p2[0]
        by = (1 - s) ** 2 * p0[1] + 2 * s * (1 - s) * p1[1] + s * s * p2[1]
        tx = 2 * (1 - s) * (p1[0] - p0[0]) + 2 * s * (p2[0] - p1[0])
        ty = 2 * (1 - s) * (p1[1] - p0[1]) + 2 * s * (p2[1] - p1[1])
        w = half * (0.30 + 0.70 * math.sin(math.pi * min(1, s * 0.9 + 0.08))) * (1 - s**6)
        dx, dy = x - bx, yy - by
        d = np.hypot(dx, dy) - w
        near = d < best
        best = np.where(near, d, best)
        along = np.where(near, s, along)
        cross = (tx * dy - ty * dx) / (math.hypot(tx, ty) * max(w, 1))
        side = np.where(near, cross, side)
    return best, along, np.clip(side, -1, 1)


HALO_F = FEATHER_F = TEXT_F = None


def prepare():
    global HALO_F, FEATHER_F, TEXT_F
    if HALO_F is not None:
        return
    HALO_F = halo_fields()
    FEATHER_F = [feather_fields(f, m) for f in FEATHERS for m in (False, True)]
    font = ImageFont.truetype(str(HERE / "Outfit.ttf"), 50)
    font.set_variation_by_axes([400])
    text, tracking = "The Angel OS", 5
    total = sum(font.getlength(c) + tracking for c in text) - tracking
    img = Image.new("L", (SIZE, SIZE))
    draw, x = ImageDraw.Draw(img), (SIZE - total) / 2
    for c in text:
        draw.text((x, 676), c, font=font, fill=255)
        x += font.getlength(c) + tracking
    TEXT_F = np.asarray(img) / 255.0


def mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


def add(canvas, color, amount):
    canvas += color * amount[..., None]


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def render(intro, phase, fade):
    """intro: seconds since the start; phase: 0..1 around the loop; fade: 1 is fully visible."""
    prepare()
    canvas = np.zeros((SIZE, SIZE, 3))
    turn = 2 * math.pi * phase

    # Wings, back to front.
    for i in reversed(range(len(FEATHER_F))):
        dist, along, side = FEATHER_F[i]
        order = i // 2
        grow = float(ease_out((intro - 0.75 - 0.13 * order) / 0.85))
        if grow <= 0:
            continue
        reveal = np.clip((grow * 1.08 - along) / 0.08, 0, 1)
        # While it grows, the feather narrows to a point instead of ending in a cut.
        taper = smooth((along - grow + 0.34) / 0.34) * 30 * (1 - grow) ** 0.35
        cover = coverage(dist + taper) * reveal
        tint = mix(AZURE, VIOLET, smooth(along * 0.9 + 0.12 * math.sin(turn + order)))
        tint = mix(tint, CYAN, 0.55 * smooth((along - 0.55) / 0.45))
        # A glass body: dark and see-through inside, bright where the surface turns away.
        body = 0.13 + 0.30 * along
        rim = np.abs(side) ** 5 * 0.75
        gloss = np.exp(-(((side + 0.52) / 0.13) ** 2)) * (0.22 + 0.40 * along)
        # Once per loop a sheen travels from the root to the tips, feather by feather.
        sweep = (phase * 1.9 - 0.35 - 0.07 * order) if intro >= INTRO / FPS else -1
        sheen = np.exp(-(((along - sweep) / 0.13) ** 2)) * 0.75
        canvas *= (1 - 0.55 * cover)[..., None]
        add(canvas, tint, cover * (body + rim + sheen * 0.6))
        add(canvas, WHITE, cover * (gloss + sheen * 0.35 + rim * 0.15))
        # The growing tip glows.
        if grow < 0.995:
            tip = np.exp(-(((along - grow) / 0.05) ** 2)) * cover
            add(canvas, WHITE, tip * (1 - grow) * 1.6)

    # Halo.
    dist, angle, width = HALO_F
    start = -math.pi / 2
    drawn = 2 * math.pi * float(ease_out((intro - 0.15) / 1.0))
    if drawn > 0:
        travelled = (angle - start) % (2 * math.pi)
        reveal = np.clip((drawn - travelled) / 0.10 + (drawn >= 2 * math.pi - 1e-3), 0, 1)
        cover = coverage(np.abs(dist) - width) * reveal
        u = np.clip(dist / width, -1, 1)
        tint = mix(AZURE, VIOLET, 0.5 + 0.5 * np.sin(angle + turn))
        tint = mix(tint, CYAN, 0.35 + 0.35 * np.cos(angle * 2 - turn))
        head = start + (drawn if intro < INTRO / FPS else turn)
        behind = (head - angle) % (2 * math.pi)
        comet = np.exp(-behind / 0.55) * np.clip(behind / 0.05, 0, 1)
        lead = np.exp(-((wrap(angle - head) / 0.07) ** 2))
        light = comet + lead * 0.6
        rim = np.abs(u) ** 4 * 0.55
        gloss = np.exp(-(((u + 0.42) / 0.20) ** 2)) * 0.75
        add(canvas, tint, cover * (0.42 + rim + light * 0.6))
        add(canvas, WHITE, cover * (gloss + light * 0.9))

    # Wordmark, lit from left to right, then crossed by the same sheen.
    appear = np.clip((intro - 1.35) * 1.7 - (xx - 230) / 340 * 0.5, 0, 1)
    glint = np.exp(-(((xx - (phase * 1500 - 350)) / 46) ** 2)) * (intro >= INTRO / FPS)
    add(canvas, np.array([0.84, 0.90, 1.0]), TEXT_F * smooth(appear) * (0.86 + 0.5 * glint))

    # Bloom: a tight one for the edges and a wide one for the atmosphere.
    base = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8))
    tight = np.asarray(base.filter(ImageFilter.GaussianBlur(6)), dtype=np.float64) / 255
    wide = np.asarray(base.filter(ImageFilter.GaussianBlur(34)), dtype=np.float64) / 255
    breath = 1 + 0.12 * math.sin(turn)
    canvas = canvas + tight * 0.42 + wide * 0.75 * breath

    # Fade the frame out before its edge, so it never shows on the black screen around it.
    edge = np.minimum(np.minimum(xx, SIZE - xx), np.minimum(yy, SIZE - yy))
    canvas *= (smooth(edge / 60) * fade)[..., None]
    # Fixed noise hides banding in the dark gradients.
    noise = np.random.default_rng(7).uniform(-0.5, 0.5, (SIZE, SIZE, 1)) * (canvas > 0.004)
    canvas = 1 - np.exp(-canvas * 1.55)
    return Image.fromarray(np.clip(canvas * 255 + noise + 0.5, 0, 255).astype(np.uint8))


def encode(job):
    name, args = job
    data = io.BytesIO()
    render(*args).save(data, "JPEG", quality=91, subsampling=0)
    return name, data.getvalue()


def jobs():
    end = INTRO / FPS
    for i in range(INTRO):
        yield f"part0/{i:03d}.jpg", (i / FPS, 0.0, 1.0)
    for i in range(LOOP):
        yield f"part1/{i:03d}.jpg", (end, i / LOOP, 1.0)
    for i in range(OUTRO):
        yield f"part2/{i:03d}.jpg", (end, 0.0, 1 - float(smooth((i + 1) / OUTRO)))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--still":
        end = INTRO / FPS
        shots = [(0.5, 0), (0.95, 0), (1.35, 0), (1.8, 0), (end, 0.0), (end, 0.3), (end, 0.5), (end, 0.7)]
        sheet = Image.new("RGB", (4 * 480, 2 * 480))
        for i, (t, p) in enumerate(shots):
            sheet.paste(render(t, p, 1.0).resize((480, 480), Image.LANCZOS), (i % 4 * 480, i // 4 * 480))
        sheet.save(sys.argv[2])
        return
    with ProcessPoolExecutor(max_workers=6) as pool:
        frames = list(pool.map(encode, jobs(), chunksize=4))
    # The boot player maps frames straight from the archive, so nothing may be compressed.
    # Only the intro and the outro must finish; the loop stops as soon as the system is ready.
    with zipfile.ZipFile(HERE / "bootanimation.zip", "w", zipfile.ZIP_STORED) as z:
        z.writestr("desc.txt", f"{SIZE} {SIZE} {FPS}\nc 1 0 part0\np 0 0 part1\nc 1 0 part2\n")
        for name, data in frames:
            z.writestr(name, data)


if __name__ == "__main__":
    main()
