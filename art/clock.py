#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Draws the dial of the clock widget. usage: clock.py output.webp"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SIDE, SMOOTH = 396, 4
here = os.path.dirname(os.path.abspath(__file__))
n = SIDE * SMOOTH
c = n / 2
image = Image.new("RGBA", (n, n))
draw = ImageDraw.Draw(image)
draw.ellipse((0, 0, n - 1, n - 1), fill="white")
for i in range(60):
    turn = i * math.pi / 30
    out, start = 0.94 * c, (0.87 if i % 5 == 0 else 0.90) * c
    ends = [(c + r * math.sin(turn), c - r * math.cos(turn)) for r in (start, out)]
    draw.line(ends, fill="black" if i % 5 == 0 else "#A0A0A5", width=round(n * (0.010 if i % 5 == 0 else 0.006)))
font = ImageFont.truetype(os.path.join(here, "../fonts/Inter.ttf"), round(n * 0.108))
font.set_variation_by_axes([32, 600][: len(font.get_variation_axes())])
for hour in range(1, 13):
    turn = hour * math.pi / 6
    draw.text((c + 0.71 * c * math.sin(turn), c - 0.71 * c * math.cos(turn)), str(hour), "black", font, "mm")
image.resize((SIDE, SIDE), Image.LANCZOS).save(sys.argv[1], lossless=True)
