#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Paints the wallpapers: the landscape behind the portrait, with and without the sitter.

Usage: wallpapers.py [folder [name...]]
"""

import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import painter  # noqa: E402

W, H = 1080, 2400
LAYERS = [(90, 1.3, 0.0), (44, 1.5, 0.018), (21, 1.6, 0.02), (10, 1.6, 0.022), (5, 1.3, 0.03)]

# Sky at the top, sky at the horizon, far hills, near hills, water, light on the water.
MOODS = {
    "olive": ((74, 78, 40), (196, 190, 118), (104, 116, 88), (38, 42, 20), (128, 142, 110), (214, 206, 140)),
    "dusk": ((38, 34, 58), (222, 142, 88), (98, 74, 92), (34, 24, 32), (120, 88, 96), (240, 176, 116)),
    "harbour": ((14, 26, 44), (74, 112, 128), (36, 60, 78), (10, 18, 28), (36, 66, 86), (236, 206, 130)),
    "morning": ((176, 192, 184), (242, 228, 192), (150, 168, 160), (104, 118, 92), (188, 204, 196), (252, 242, 212)),
}


def ridge(rng, base, height, rough):
    """The outline of a range of hills, from left to right."""
    x = np.linspace(0, 1, 90)
    y = np.zeros_like(x)
    for octave in range(1, 7):
        y += np.sin(x * octave * rough + rng.uniform(0, 6.3)) / octave**0.9
    y = (y - y.min()) / (y.max() - y.min())
    return [(a * W, base - b * height) for a, b in zip(x, y)]


def landscape(mood, seed, river=0.60):
    rng = np.random.default_rng(seed)
    top, low, far, near, water, glow = (np.array(c, float) for c in MOODS[mood])
    horizon = 1330
    y = np.linspace(0, 1, H)[:, None, None]
    sky = top + (low - top) * np.clip(y * H / horizon, 0, 1) ** 1.35
    img = Image.fromarray(np.broadcast_to(sky, (H, W, 3)).astype(np.uint8))
    draw = ImageDraw.Draw(img)
    # Clouds in long flat bands, brighter on their lower edge.
    for _ in range(16):
        cx, cy = rng.uniform(-100, W + 100), rng.uniform(120, horizon - 330)
        t = min(1, cy / horizon + 0.22)
        tone = top + (low - top) * t
        for k in range(5):
            w, h = rng.uniform(140, 360), rng.uniform(14, 44)
            ox, oy = rng.normal(0, 120), rng.normal(0, 26)
            shade = tuple(int(v) for v in np.clip(tone + rng.normal(6, 9), 0, 255))
            draw.ellipse([cx + ox - w, cy + oy - h, cx + ox + w, cy + oy + h], fill=shade)
    img = img.filter(ImageFilter.GaussianBlur(16))
    draw = ImageDraw.Draw(img)
    # Hills lose contrast with distance, as Leonardo taught.
    for i in range(5):
        t = i / 4
        tone = low * (1 - t) * 0.55 + far * (1 - abs(t - 0.45)) * 0.75 + near * t * 0.75
        tone = np.clip(tone / (0.55 * (1 - t) + 0.75 * (1 - abs(t - 0.45)) + 0.75 * t), 0, 255)
        line = ridge(rng, horizon - 60 + i * 34, 330 - i * 62, rng.uniform(4, 8))
        draw.polygon(line + [(W, H), (0, H)], fill=tuple(int(v) for v in tone))
        img = img.filter(ImageFilter.GaussianBlur(5 - i))
        draw = ImageDraw.Draw(img)
    # Water that winds towards the viewer.
    left, right = [], []
    for s in np.linspace(0, 1, 60):
        yy = horizon + 70 + s**1.5 * (H - horizon)
        middle = W * river + np.sin(s * 7.2 + 0.6) * (40 + 250 * s)
        half = 14 + 230 * s**1.7
        left.append((middle - half, yy))
        right.append((middle + half, yy))
    draw.polygon(left + right[::-1], fill=tuple(int(v) for v in water))
    for _ in range(120):
        s = rng.uniform(0, 1)
        i = int(s * 59)
        a, b = left[i][0], right[i][0]
        x = rng.uniform(a, b)
        w = (b - a) * rng.uniform(0.04, 0.16)
        tone = water + (glow - water) * rng.uniform(0.2, 0.95) * (1 - s * 0.6)
        draw.ellipse([x - w, left[i][1] - 2 - 4 * s, x + w, left[i][1] + 2 + 4 * s],
                     fill=tuple(int(v) for v in tone))
    # Reeds and rocks in the foreground.
    for _ in range(420):
        x, yy = rng.uniform(0, W), H - rng.uniform(0, 1) ** 1.8 * 620
        if abs(x - W * (river - 0.05)) < 250 * (yy - horizon) / (H - horizon):
            continue
        tall = rng.uniform(40, 150) * (yy / H)
        tone = near * rng.uniform(0.7, 1.7) + low * rng.uniform(0, 0.10)
        draw.line([(x, yy), (x + rng.normal(0, 20), yy - tall)],
                  fill=tuple(int(v) for v in np.clip(tone, 0, 255)), width=int(rng.uniform(4, 11)))
    return img


def sitter(img, mood):
    """Seats Calamardo Lisa in front of the landscape, low enough to leave the clock alone."""
    side = 1180
    face = Image.open(HERE / "mascot.jpg").convert("RGB").resize((side, side), Image.LANCZOS)
    k = side / 291
    # Head, hair and shoulders, by hand.
    outline = [(62, 291), (58, 262), (54, 228), (62, 190), (72, 150), (78, 108), (90, 72), (112, 46), (138, 34),
               (166, 38), (192, 56), (208, 88), (214, 128), (218, 172), (226, 212), (238, 252), (244, 291)]
    mask = Image.new("L", (side, side))
    ImageDraw.Draw(mask).polygon([(x * k, y * k) for x, y in outline], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(13))
    if mood != "olive":
        # Let the light of the place reach the figure.
        low = np.array(MOODS[mood][1], float) / 160
        pixels = np.asarray(face, float)
        face = Image.fromarray(np.clip(pixels * (0.72 + 0.28 * low), 0, 255).astype(np.uint8))
    x, y = (W - side) // 2 - 10, H - side + 10
    out = img.copy()
    out.paste(face, (x, y), mask)
    return out, face, mask, (x, y)


def save_outline(name, mask, at, folder):
    """The figure alone, in the alpha channel, so that the clock can stand behind it."""
    alpha = Image.new("L", (W, H))
    alpha.paste(mask, at)
    # The brush leaves a firmer edge than the mask it was seated with.
    alpha = alpha.point(lambda v: max(0, min(255, int((v - 128) * 2.2 + 128)))).resize((W // 2, H // 2), Image.BOX)
    outline = Image.new("RGBA", alpha.size)
    outline.putalpha(alpha)
    (pathlib.Path(folder) / "depth").mkdir(exist_ok=True)
    outline.save(pathlib.Path(folder) / "depth" / f"{name}.webp", lossless=True, method=6)


def work(job):
    name, mood, seed, seated, folder = job
    # The river goes to one side of the sitter, or it would come out of the head.
    img = landscape(mood, seed, 0.10 if seated else 0.60)
    if seated:
        img, face, mask, at = sitter(img, mood)
    canvas, relief = painter.paint(img, LAYERS, seed)
    if seated:
        # The face keeps more of the original, as the place where a painter would spend the time.
        detail = np.asarray(img, np.float32) / 255
        focus = Image.new("L", (W, H))
        ImageDraw.Draw(focus).ellipse([at[0] + 280, at[1] + 330, at[0] + 850, at[1] + 1020], fill=190)
        f = np.asarray(focus.filter(ImageFilter.GaussianBlur(45)), np.float32)[..., None] / 255
        canvas = canvas * (1 - f) + detail * f
        save_outline(name, mask, at, folder)
    out = Image.fromarray((painter.lit(canvas, relief, 0.028) * 255).astype(np.uint8))
    out.save(pathlib.Path(folder) / f"{name}.webp", quality=88, method=4)
    return name


JOBS = [
    ("angel_lisa", "olive", 11, True),
    ("angel_lisa_dusk", "dusk", 12, True),
    ("angel_valley", "olive", 21, False),
    ("angel_dusk", "dusk", 22, False),
    ("angel_harbour", "harbour", 23, False),
    ("angel_morning", "morning", 24, False),
]


def main():
    folder = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "wallpapers"
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        chosen = [job for job in JOBS if len(sys.argv) < 3 or job[0] in sys.argv[2:]]
        for name in pool.map(work, [(*job, str(folder)) for job in chosen]):
            print(name)


if __name__ == "__main__":
    main()
