#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Draws the boot animation: a halo is traced once, then light keeps circling it."""

import io
import math
import pathlib
import zipfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE, FPS, SCALE = 640, 30, 2
INTRO, LOOP = 36, 60
BOX = (110, 215, 530, 425)  # A tilted ring reads as a halo.
WIDTH = 13
BASE, LIGHT = (76, 147, 255), (255, 255, 255)


def ring(start, sweep, color, alpha, width=WIDTH):
    """An elliptical arc that fades towards its tail."""
    n = SIZE * SCALE
    img = Image.new("RGB", (n, n))
    draw = ImageDraw.Draw(img)
    cx, cy = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    rx, ry = (BOX[2] - BOX[0]) / 2, (BOX[3] - BOX[1]) / 2
    steps = max(2, int(sweep * 2))
    for i in range(steps):
        a = math.radians(start + sweep * i / steps)
        k = alpha(i / steps)
        # Thicker in front than behind gives the ring depth.
        w = width * (0.72 + 0.28 * math.sin(a)) * SCALE / 2
        x, y = (cx + rx * math.cos(a)) * SCALE, (cy + ry * math.sin(a)) * SCALE
        draw.ellipse((x - w, y - w, x + w, y + w), fill=tuple(int(c * k) for c in color))
    return img.resize((SIZE, SIZE), Image.LANCZOS)


def glow(img, strength):
    halo = img.filter(ImageFilter.GaussianBlur(22)).point(lambda v: min(255, int(v * strength)))
    return ImageChops.add(img, halo)


def ease(t):
    return 1 - (1 - t) ** 3


def comet(angle, k):
    return ring(angle - 110, 110, LIGHT, lambda t: k * t * t)


def frames():
    for i in range(INTRO):
        t = (i + 1) / INTRO
        sweep = 360 * ease(t)
        body = ring(-90, sweep, BASE, lambda _: 0.35 + 0.45 * t)
        yield "part0", i, glow(ImageChops.lighter(body, comet(-90 + sweep, t)), 1.6)
    body = ring(-90, 360, BASE, lambda _: 0.8)
    for i in range(LOOP):
        yield "part1", i, glow(ImageChops.lighter(body, comet(-90 + 360 * i / LOOP, 1)), 1.6)


def main():
    out = pathlib.Path(__file__).with_name("bootanimation.zip")
    # The boot player maps frames straight from the archive, so nothing may be compressed.
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        z.writestr("desc.txt", f"{SIZE} {SIZE} {FPS}\nc 1 0 part0\nc 0 0 part1\n")
        for part, i, img in frames():
            data = io.BytesIO()
            img.quantize(128).save(data, "PNG", optimize=True)
            z.writestr(f"{part}/{i:03d}.png", data.getvalue())


if __name__ == "__main__":
    main()
