#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Takes the pupils out of the paintings of La Lisa, for the wallpaper that moves its eyes.

usage: living.py <res/drawable-nodpi of Angel Studio>

Writes living_<name>.webp: only the box around both eyes, EYES in LivingPainting.kt.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).parent
PAINTINGS = HERE.parent / "wallpapers"
EYES = (270, 1770, 650, 1980)
# Each pupil with the halo around it, and how far to the left the eye is bare.
PUPILS = [((359, 1782, 420, 1884), 60), ((519, 1782, 595, 1909), 74)]
# The whites, without the outlines, and as tall as they are to the left and right of the pupil.
WHITES = [
    [(299, 1796), (416, 1793), (414, 1874), (385, 1882), (345, 1889), (318, 1896)],
    [(437, 1796), (520, 1791), (597, 1799), (622, 1810), (615, 1868), (590, 1915), (555, 1940), (515, 1945), (470, 1912), (445, 1860)],
]

# Wide enough to reach the middle of a pupil from both sides.
SPREAD = 24


def soft(field, radius):
    """Gaussian blur of a plane of floats, which Pillow does not do."""
    reach = int(radius * 3)
    kernel = np.exp(-(np.arange(-reach, reach + 1) ** 2) / (2 * radius**2))
    kernel /= kernel.sum()
    for axis in (0, 1):
        field = np.apply_along_axis(np.convolve, axis, field, kernel, mode="same")
    return field


def bare(painting):
    """The painting with the color of the whites spread over the pupils, and strokes on top."""
    pixels = np.asarray(painting, np.float64)
    out = pixels.copy()
    for (box, away), outline in zip(PUPILS, WHITES):
        pupil = Image.new("L", painting.size)
        ImageDraw.Draw(pupil).rectangle(box, fill=255)
        white = Image.new("L", painting.size)
        ImageDraw.Draw(white).polygon(outline, fill=255)
        known = ((np.asarray(white) > 0) & (np.asarray(pupil) == 0)).astype(np.float64)
        weight = soft(known, SPREAD) + 1e-4
        blend = np.asarray(pupil.filter(ImageFilter.GaussianBlur(2.5)), np.float64) / 255
        # Only between the eyelid and the lower edge of the eye.
        whole = np.asarray(white.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5)))
        blend = blend * whole / 255
        for channel in range(3):
            plane = out[..., channel].copy()
            spread = soft(plane * known, SPREAD) / weight
            strokes = np.roll(plane - soft(plane, 4), away, axis=1)
            fill = spread + np.clip(strokes, -14, 14)
            out[..., channel] = plane * (1 - blend) + fill * blend
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for name in ("angel_lisa", "angel_lisa_dusk"):
        eyes = bare(Image.open(PAINTINGS / f"{name}.webp").convert("RGB")).crop(EYES)
        eyes.save(pathlib.Path(sys.argv[1]) / f"living_{name}.webp", quality=93, method=6)


if __name__ == "__main__":
    main()
