#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Saves the framed portrait of the boot animation, for the setup wizard and the widget."""

import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "bootanimation"))
import generate  # noqa: E402

studio = generate.Studio()
pose = generate.eyes(generate.finished_face(), 0, 0)
picture = np.asarray(studio.compose(pose, 1.0, 0.0), dtype=np.float32)
alpha = np.asarray(generate.niche_mask(generate.FRAME), dtype=np.float32)[..., None]
# The antialiased edge was blended with black; undo it, or the frame would get a dark rim.
picture = np.clip(picture / np.maximum(alpha / 255, 0.05), 0, 255)
image = Image.fromarray(np.dstack([picture, alpha]).astype(np.uint8), "RGBA")
image.crop(image.getbbox()).save(HERE / "portrait.webp", quality=90, method=6)
