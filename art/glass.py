#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Draws the wallpapers of the iOS UltraTheme: folds of colored light, all of our own making.

usage: glass.py <vendor/angel/wallpapers>
"""

import pathlib
import sys

import numpy as np
from PIL import Image

WIDTH, HEIGHT = 1080, 2400

# Background at the top and at the bottom, then the folds from the back to the front.
LOOKS = {
    "blue": ((4, 14, 48), (2, 6, 22), [(16, 62, 190), (30, 124, 246), (104, 190, 255), (24, 70, 214), (150, 128, 255)]),
    "dawn": ((255, 206, 170), (120, 60, 120), [(255, 150, 110), (244, 92, 120), (255, 190, 130), (176, 74, 170), (90, 52, 150)]),
    "night": ((8, 8, 14), (2, 2, 6), [(38, 34, 70), (76, 50, 130), (30, 60, 110), (120, 60, 140), (24, 24, 52)]),
}


def draw(top, bottom, folds, seed):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    x /= WIDTH
    y /= HEIGHT
    t = y[..., None]
    image = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    for i, color in enumerate(folds):
        phase, tilt = rng.uniform(0, 6.28), rng.uniform(-0.35, 0.35)
        edge = 0.18 + 0.15 * i + tilt * (x - 0.5)
        edge = edge + 0.09 * np.sin(x * 3.4 + phase) + 0.035 * np.sin(x * 7.1 + phase * 2)
        depth = y - edge
        body = np.clip(depth / 0.004, 0, 1)
        # Lit along the edge and darker inside, like a sheet that curls away.
        light = 0.5 + 0.75 * np.exp(-np.clip(depth, 0, None) / 0.07)
        fade = np.exp(-np.clip(depth, 0, None) / 0.42)
        glint = np.exp(-np.abs(depth) / 0.0018) * 0.5
        sheet = np.array(color, np.float32) * light[..., None] + 255 * glint[..., None]
        alpha = (body * fade * 0.92)[..., None]
        image = image * (1 - alpha) + sheet * alpha
    # Without this the soft gradients show steps on the screen.
    image += rng.normal(0, 1.4, (HEIGHT, WIDTH, 1))
    return Image.fromarray(np.clip(image, 0, 255).astype(np.uint8))


def main():
    folder = pathlib.Path(sys.argv[1])
    for seed, (name, look) in enumerate(LOOKS.items(), 5):
        draw(*look, seed).save(folder / f"angel_glass_{name}.webp", quality=90, method=6)


if __name__ == "__main__":
    main()
