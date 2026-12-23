# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Paints a picture the way a person would: big strokes first, then ever smaller ones."""

import numpy as np
from PIL import Image, ImageFilter


def blurred(image, radius):
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255


def directions(image):
    """Angle that follows the edges of the picture, smoothed so neighbours agree."""
    grey = np.asarray(image.convert("L").filter(ImageFilter.GaussianBlur(4)), dtype=np.float32)
    gy, gx = np.gradient(grey)

    def soft(field):
        lo, hi = field.min(), field.max()
        img = Image.fromarray(((field - lo) / (hi - lo + 1e-6) * 255).astype(np.uint8))
        out = np.asarray(img.filter(ImageFilter.GaussianBlur(9)), dtype=np.float32)
        return out / 255 * (hi - lo) + lo

    xx, yy, xy = soft(gx * gx), soft(gy * gy), soft(gx * gy)
    return 0.5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2


def stroke(canvas, relief, cx, cy, angle, length, width, color, rng):
    """One loaded brush stroke. Also leaves a ridge in [relief], which is lit at the end."""
    h, w = canvas.shape[:2]
    reach = int(length + width) + 2
    x0, x1 = max(0, int(cx) - reach), min(w, int(cx) + reach)
    y0, y1 = max(0, int(cy) - reach), min(h, int(cy) + reach)
    if x0 >= x1 or y0 >= y1:
        return
    y, x = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = x - cx, y - cy
    u = dx * np.cos(angle) + dy * np.sin(angle)
    v = -dx * np.sin(angle) + dy * np.cos(angle)
    v = v + rng.normal(0, 0.12) * u * u / length  # Nobody paints in straight lines.
    pitch = 5.2 / max(width, 2)
    bristle = 0.5 * np.sin(v * pitch * rng.uniform(1.4, 2.4) + rng.uniform(0, 6))
    bristle += 0.35 * np.sin(v * pitch * rng.uniform(3.1, 4.7) + rng.uniform(0, 6))
    bristle += 0.25 * np.sin(v * pitch * rng.uniform(6.0, 8.0) + rng.uniform(0, 6))
    # The far end runs dry and breaks into bristles.
    dry = np.clip((u / length - 0.35) / 0.65, 0, 1)
    body = 1.2 - np.abs(u / length) ** 5 - np.abs(v / width) ** 4 - dry * (0.55 + 0.55 * bristle)
    alpha = np.clip(body * min(width, 5), 0, 1) * 0.94
    shade = (1 + 0.035 * bristle)[..., None] * color
    a = alpha[..., None]
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - a) + shade * a
    height = min(width, 14) * (0.5 + 0.22 * bristle + 0.2 * v / width)
    relief[y0:y1, x0:x1] = relief[y0:y1, x0:x1] * (1 - alpha) + height * alpha


def strokes(image, layers, rng):
    """Yields (layer, stroke arguments). Layers are (brush width, strokes per area, error)."""
    w, h = image.size
    angle = directions(image)
    for index, (width, density, _) in enumerate(layers):
        target = blurred(image, width * 0.45)
        count = int(density * w * h / (width * width))
        points = np.column_stack([rng.uniform(0, w, count), rng.uniform(0, h, count)])
        # Work across the canvas instead of at random, as an arm would.
        order = np.argsort(points[:, 0] * 0.35 + points[:, 1] + rng.normal(0, h * 0.10, count))
        for cx, cy in points[order]:
            px, py = int(cx), int(cy)
            color = target[py, px] * rng.normal(1, 0.025) + rng.normal(0, 0.008, 3)
            turn = angle[py, px] + rng.normal(0, 0.22)
            yield index, (cx, cy, turn, width * rng.uniform(1.7, 3.4), width, color)


def lit(canvas, relief, strength=0.035):
    """Raking light from the top left over the thickness of the paint."""
    gy, gx = np.gradient(relief)
    light = np.tanh(-(gx * 0.7 + gy) * 0.55) * strength * 2.4
    return np.clip(canvas * (1 + light[..., None] * 1.6) + light[..., None] * 0.35, 0, 1)


def paint(image, layers, seed=1503, base=(0.115, 0.12, 0.07)):
    """The finished picture, as floats."""
    rng = np.random.default_rng(seed)
    w, h = image.size
    canvas = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    relief = np.zeros((h, w), np.float32)
    target = np.asarray(image, dtype=np.float32) / 255
    for layer, args in strokes(image, layers, rng):
        cx, cy = int(args[0]), int(args[1])
        # Small strokes only go where the picture still needs them.
        if np.abs(canvas[cy, cx] - target[cy, cx]).mean() < layers[layer][2]:
            continue
        stroke(canvas, relief, *args, rng)
    return canvas, relief
