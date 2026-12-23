#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Renders the boot animation: Calamardo Lisa is painted stroke by stroke inside a gilded niche.

While the system finishes starting, the portrait looks around, waiting to be left in peace.
Needs numpy and Pillow. Use --still FILE to render a contact sheet instead of the archive.
"""

import io
import math
import pathlib
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "art"))
import painter  # noqa: E402

SIZE, FPS = 800, 40  # 40 divides 120 Hz evenly.
INTRO, LOOP, OUTRO = 112, 160, 18
SS = 3  # Supersampling of the vector parts.

# The niche: left, top, right, bottom of the opening, whose top is a half circle.
NICHE = (214, 66, 586, 566)
FRAME = 17
PICTURE = 500  # Side of the square portrait behind the opening.
AT = ((NICHE[0] + NICHE[2]) // 2 - 236, NICHE[1] - 3)
LAYERS = [(46, 1.3, 0.0), (22, 1.5, 0.02), (10, 1.7, 0.022), (5, 1.9, 0.022), (2.6, 2.0, 0.022)]
# How long each layer takes. The first strokes are the ones worth watching.
SHARE = [0.27, 0.27, 0.21, 0.15, 0.10]

EYES = [
    # Outline, pupil, how far it travels left and right.
    (
        [(87, 139.5), (118.5, 139.5), (118, 156), (108, 158), (100, 161), (93, 165), (89, 153)],
        (106, 128, 117.5, 158),
        (16, 1.5),
    ),
    (
        [(121.5, 139.5), (150, 139.5), (169, 143), (167, 157), (161, 170), (152, 177), (143, 178.5),
         (134, 175), (126, 164), (122.5, 152)],
        (145.5, 128, 159, 164),
        (21, 7),
    ),
]


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def niche_mask(grow, size=SIZE):
    """The opening enlarged by [grow] pixels, antialiased."""
    img = Image.new("L", (size * SS, size * SS))
    draw = ImageDraw.Draw(img)
    x0, y0, x1, y1 = (NICHE[0] - grow, NICHE[1] - grow, NICHE[2] + grow, NICHE[3] + grow)
    r = (x1 - x0) / 2
    draw.ellipse([x0 * SS, y0 * SS, x1 * SS, (y0 + 2 * r) * SS], fill=255)
    draw.rectangle([x0 * SS, (y0 + r) * SS, x1 * SS, y1 * SS], fill=255)
    return img.resize((size, size), Image.LANCZOS)


def portrait_frames(count):
    """The canvas after each frame of work, and the finished one without pupils."""
    face = Image.open(HERE.parent / "art/mascot.jpg").convert("RGB")
    face = face.resize((PICTURE, PICTURE), Image.LANCZOS)
    rng = np.random.default_rng(1503)
    work = [[] for _ in LAYERS]
    for layer, args in painter.strokes(face, LAYERS, rng):
        work[layer].append(args)
    canvas = np.zeros((PICTURE, PICTURE, 3), np.float32)
    relief = np.zeros((PICTURE, PICTURE), np.float32)
    target = np.asarray(face, dtype=np.float32) / 255
    frames = []
    for layer, jobs in enumerate(work):
        steps = max(1, round(count * SHARE[layer]))
        for part in np.array_split(np.arange(len(jobs)), steps):
            for i in part:
                args = jobs[i]
                cx, cy = int(args[0]), int(args[1])
                if np.abs(canvas[cy, cx] - target[cy, cx]).mean() < LAYERS[layer][2]:
                    continue
                painter.stroke(canvas, relief, *args, rng)
            frames.append(painter.lit(canvas, relief))
    while len(frames) < count:
        frames.append(frames[-1])
    return frames[:count]


def finished_face():
    """The end of the painting with the eyes empty, for the code to fill."""
    face = Image.open(HERE.parent / "art/mascot-face.webp").convert("RGB")
    face = face.resize((PICTURE, PICTURE), Image.LANCZOS)
    canvas, relief = painter.paint(face, LAYERS)
    # The finest touches come from the picture itself, or the mouth would be lost.
    detail = np.asarray(face, dtype=np.float32) / 255
    return painter.lit(canvas * 0.35 + detail * 0.65, relief, 0.022)


def eyes(picture, gaze, lid):
    """Draws pupils and eyelids over a picture with empty eyes."""
    scale = PICTURE / 291 * SS
    side = PICTURE * SS
    base = Image.fromarray((picture * 255).astype(np.uint8))
    for outline, (l, t, r, b), (left, right) in EYES:
        mask = Image.new("L", (side, side))
        ImageDraw.Draw(mask).polygon([(x * scale, y * scale) for x, y in outline], fill=255)
        layer = Image.new("RGBA", (side, side))
        draw = ImageDraw.Draw(layer)
        shift = gaze * (left if gaze < 0 else right)
        box = [(l + shift) * scale, t * scale, (r + shift) * scale, b * scale]
        draw.rectangle(box, fill=(124, 60, 66, 255), outline=(67, 25, 29, 255), width=int(1.3 * scale))
        if lid > 0:
            ys = [p[1] for p in outline]
            edge = min(ys) + (max(ys) - min(ys) + 2) * lid
            draw.rectangle([0, 0, side, edge * scale], fill=(172, 186, 162, 255))
            draw.line([0, edge * scale, side, edge * scale], fill=(43, 51, 31, 255), width=int(1.8 * scale))
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
        small = layer.resize((PICTURE, PICTURE), Image.LANCZOS)
        base.paste(small, (0, 0), small)
    return np.asarray(base, dtype=np.float32) / 255


def gold():
    """The frame: moulded gilding, brushed and a little worn."""
    inside = np.asarray(niche_mask(0), dtype=np.float32) / 255
    outside = np.asarray(niche_mask(FRAME), dtype=np.float32) / 255
    # Distance across the moulding, from 0 at the opening to 1 at the edge.
    across = np.zeros((SIZE, SIZE), np.float32)
    for step in range(FRAME):
        across += 1 - np.asarray(niche_mask(step + 0.5), dtype=np.float32) / 255
    across /= FRAME
    profile = np.sin(across * math.pi * 1.0) * 5 + np.sin(across * math.pi * 3) * 2.2
    gy, gx = np.gradient(profile)
    light = np.clip(0.52 - (gx * 0.6 + gy) * 0.55, 0, 1.25)
    rng = np.random.default_rng(4)
    noise = Image.fromarray(rng.integers(0, 255, (SIZE, SIZE), dtype=np.uint8))
    worn = np.asarray(noise.filter(ImageFilter.GaussianBlur(5)), dtype=np.float32)
    worn = (worn - worn.mean()) / worn.std() * 0.055
    tone = np.clip(light + worn, 0, 1.2)[..., None]
    dark, mid, bright = (np.array(c) for c in ([0.17, 0.09, 0.03], [0.70, 0.47, 0.16], [1.0, 0.88, 0.56]))
    color = np.where(tone < 0.5, dark + (mid - dark) * tone * 2, mid + (bright - mid) * (tone - 0.5) * 2)
    return np.clip(color, 0, 1), outside * (1 - inside)


def wordmark():
    img = Image.new("L", (SIZE * 2, SIZE * 2))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(HERE.parent / "fonts/Alegreya.ttf"), 118)
    font.set_variation_by_axes([500])
    text = "The Angel OS"
    draw.text(((SIZE * 2 - font.getlength(text)) / 2, 1270), text, font=font, fill=255)
    return np.asarray(img.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float32) / 255


class Studio:
    def __init__(self):
        self.inside = np.asarray(niche_mask(0), dtype=np.float32)[..., None] / 255
        self.gold, cover = gold()
        self.cover = cover[..., None]
        self.text = wordmark()[..., None]
        yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
        cx, cy = (NICHE[0] + NICHE[2]) / 2, NICHE[1] + (NICHE[2] - NICHE[0]) / 2
        # The gilding grows from both feet of the niche and meets at the top.
        height = np.clip((NICHE[3] + FRAME - yy) / (NICHE[3] - NICHE[1] + 2 * FRAME), 0, 1)
        self.climb = height
        self.xx = xx
        # Depth: the frame throws a soft shadow over the canvas.
        shadow = niche_mask(0).filter(ImageFilter.GaussianBlur(11))
        shifted = np.roll(np.asarray(shadow, dtype=np.float32) / 255, (7, 4), (0, 1))
        self.shadow = (0.35 + 0.65 * np.clip(shifted * 1.5 - 0.35, 0, 1))[..., None]
        self.warm = np.exp(-(((xx - cx) / 330) ** 2 + ((yy - cy - 60) / 330) ** 2))[..., None]

    def compose(self, picture, frame, text, fade=1.0, glint=None):
        out = np.zeros((SIZE, SIZE, 3), np.float32)
        x, y = AT
        out[y:y + PICTURE, x:x + PICTURE] = picture
        # Until there is a frame there is nothing to throw a shadow.
        out *= self.inside * (1 - frame + frame * self.shadow)
        grown = np.clip((frame * 1.12 - self.climb) / 0.12, 0, 1)[..., None]
        metal = self.gold
        if glint is not None:
            band = np.exp(-(((self.xx + self.climb * 260 - glint) / 42) ** 2))[..., None]
            metal = np.clip(metal * (1 + 0.55 * band) + 0.10 * band, 0, 1)
        cover = self.cover * grown
        out = out * (1 - cover) + metal * cover
        lit = np.clip((text * 1.5 - (self.xx - 230) / 340 * 0.5), 0, 1)[..., None]
        out += np.array([0.93, 0.87, 0.72], np.float32) * self.text * lit
        out *= fade
        noise = np.random.default_rng(7).uniform(-0.5, 0.5, (SIZE, SIZE, 1)) * (out > 0.004)
        return Image.fromarray(np.clip(out * 255 + noise + 0.5, 0, 255).astype(np.uint8))


def attitude(t):
    """Gaze and eyelids at [t] seconds into the loop: left, a sigh, right, back to the pose."""
    keys = [(0.0, 0), (0.45, 0), (0.65, -1), (1.55, -1), (1.85, 1), (2.75, 1), (2.95, 0), (4.0, 0)]
    gaze = 0.0
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            gaze = a + (b - a) * smooth((t - t0) / (t1 - t0))
    lid = 0.0
    for start in (1.62, 3.35):
        d = t - start
        if 0 <= d < 0.13:
            lid = smooth(d / 0.13)
        elif 0.13 <= d < 0.42:
            lid = 1 - smooth((d - 0.13) / 0.29)
    return gaze, lid


def render_all(only=None):
    """Yields (name, image). [only] limits the work to some names."""
    studio = Studio()
    work = portrait_frames(INTRO - 22)
    empty = finished_face()
    pose = eyes(empty, 0, 0)

    def frame(job):
        part, i = job
        if part == 0:
            t = i / INTRO
            last = work[min(i, len(work) - 1)]
            # The last strokes give way to the version whose eyes can move.
            blend = smooth((i - len(work) + 4) / 14)
            picture = last * (1 - blend) + pose * blend
            return studio.compose(picture, smooth((t - 0.34) / 0.46), smooth((t - 0.68) / 0.30) * 1.0)
        if part == 1:
            picture = eyes(empty, *attitude(i / FPS))
            return studio.compose(picture, 1.0, 1.0, glint=-500 + i / LOOP * 2000)
        return studio.compose(pose, 1.0, 1.0, fade=1 - smooth((i + 1) / OUTRO))

    jobs = [(0, i) for i in range(INTRO)] + [(1, i) for i in range(LOOP)] + [(2, i) for i in range(OUTRO)]
    if only is not None:
        jobs = only

    def encode(job):
        image = frame(job)
        data = io.BytesIO()
        image.save(data, "JPEG", quality=90, subsampling=0)
        return f"part{job[0]}/{job[1]:03d}.jpg", image, data.getvalue()

    with ThreadPoolExecutor(6) as pool:
        yield from pool.map(encode, jobs)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--still":
        shots = [(0, 8), (0, 24), (0, 45), (0, 70), (0, 90), (0, 111), (1, 40), (1, 90)]
        sheet = Image.new("RGB", (4 * 480, 2 * 480))
        for i, (_, image, _) in enumerate(render_all(shots)):
            sheet.paste(image.resize((480, 480), Image.LANCZOS), (i % 4 * 480, i // 4 * 480))
        sheet.save(sys.argv[2])
        return
    # The boot player maps frames straight from the archive, so nothing may be compressed.
    # Only the intro and the outro must finish; the loop stops as soon as the system is ready.
    with zipfile.ZipFile(HERE / "bootanimation.zip", "w", zipfile.ZIP_STORED) as z:
        z.writestr("desc.txt", f"{SIZE} {SIZE} {FPS}\nc 1 0 part0\np 0 0 part1\nc 1 0 part2\n")
        for name, _, data in render_all():
            z.writestr(name, data)


if __name__ == "__main__":
    main()
