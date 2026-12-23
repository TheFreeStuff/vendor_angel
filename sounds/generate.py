#!/usr/bin/env python3
#
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
#
"""Synthesises every sound of The Angel OS. No samples: a clarinet, a bell, wood and a till.

A clarinet is a pipe closed at one end, so odd harmonics dominate its low register; breath noise,
a slow attack and an unsteady player do the rest.
"""

import pathlib
import subprocess
import wave

import numpy as np

RATE = 48000
HERE = pathlib.Path(__file__).parent
rng = np.random.default_rng(1503)
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def pitch(note):
    """Frequency of a note such as A4 or Bb3."""
    shift = note.count("#") - note.count("b")
    return 440 * 2 ** ((NAMES[note[0]] + shift + 12 * (int(note[-1]) - 4) - 9) / 12)


def smooth(noise, width):
    return np.convolve(noise, np.hanning(width) / np.hanning(width).sum(), "same")


def clarinet(note, seconds, volume=1.0, drift=0.0):
    """One blown note. With drift (in semitones) the player starts off key and slides into it."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    vibrato = 0.09 * np.sin(2 * np.pi * 5.1 * t) * np.clip((t - 0.25) * 3, 0, 1)
    wobble = smooth(rng.standard_normal(n + 9000), 9000)[4500 : 4500 + n]
    wobble *= 0.05 / (np.abs(wobble).max() + 1e-9)
    bend = drift * np.exp(-t * 11)
    freq = pitch(note) * 2 ** ((vibrato + wobble + bend) / 12)
    phase = 2 * np.pi * np.cumsum(freq) / RATE
    breath = np.clip(t / 0.045, 0, 1) ** 1.5 * np.clip((seconds - t) / 0.07, 0, 1)
    sound = np.zeros(n)
    for k in range(1, 20):
        if pitch(note) * k > 11000:
            break
        level = 1 / k**1.15 if k % 2 else 0.10 / k**0.7
        # Upper harmonics arrive later and fade sooner than the fundamental.
        sound += level * np.sin(k * phase + k * 0.7) * breath ** (1 + k * 0.12)
    air = rng.standard_normal(n)
    air = smooth(air, 9) - smooth(air, 61)
    return volume * (sound * 0.55 + air * 0.05 * breath)


def struck(freq, seconds, partials, decay, volume=1.0):
    """Metal or wood: partials that are not harmonics, each dying at its own speed."""
    t = np.arange(int(seconds * RATE)) / RATE
    sound = sum(
        a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * decay * (0.6 + 0.4 * r))
        for r, a in partials
    )
    return volume * sound * np.clip(t / 0.0015, 0, 1)


BELL = [(0.5, 0.35), (1, 1), (1.19, 0.5), (1.56, 0.3), (2, 0.45), (2.74, 0.2), (4.07, 0.1)]
WOOD = [(1, 1), (2.76, 0.35), (5.4, 0.12)]


def bell(note, seconds=1.8, volume=0.5):
    return struck(pitch(note), seconds, BELL, 3.2, volume)


def wood(freq, volume=0.8):
    return struck(freq, 0.16, WOOD, 42, volume)


def mix(parts, seconds):
    """Lays (start, sound) pairs on one track."""
    track = np.zeros(int(seconds * RATE))
    for start, sound in parts:
        i = int(start * RATE)
        sound = sound[: len(track) - i]
        track[i : i + len(sound)] += sound
    return track


def tune(notes, beat, drift=0.0):
    """Plays (note or None, beats[, drift]) one after another."""
    parts, at = [], 0.0
    for note, beats, *slip in notes:
        if note:
            off = slip[0] if slip else drift
            parts.append((at, clarinet(note, beats * beat * 0.94, drift=off)))
        at += beats * beat
    return parts, at


def room(dry, size=0.9, wet=0.22):
    """A stone workshop with a high ceiling."""
    n = int(size * RATE)
    tail = smooth(rng.standard_normal(n), 7) * np.exp(-np.linspace(0, 6.5, n))
    tail /= np.sqrt((tail**2).sum())
    size_fft = len(dry) + n
    echo = np.fft.irfft(np.fft.rfft(dry, size_fft) * np.fft.rfft(tail, size_fft), size_fft)
    return np.pad(dry, (0, n)) + wet * echo


def ringtone():
    """A pompous little sarabande whose player loses his place in the last bar."""
    theme = [
        ("D4", 1), ("F4", 1.5), ("E4", 0.5), ("D4", 1), ("A4", 2),
        ("Bb4", 1), ("A4", 1.5), ("G4", 0.5), ("F4", 1), ("E4", 2),
        ("F4", 1), ("G4", 1.5), ("F4", 0.5), ("E4", 1), ("D4", 1), ("C#4", 1),
        ("D4", 1.6, -1.2), (None, 0.4), ("G#4", 0.5, 2.5), (None, 0.5),
        ("D4", 2, -0.5), (None, 1),
    ]  # fmt: skip
    beat = 0.44
    parts, length = tune(theme, beat)
    bass = ["D3", "A3", "D3", "G3", "A3", "D3", "A3", "D3"]
    parts += [(i * 3 * beat, bell(b, 2.4, 0.16)) for i, b in enumerate(bass) if i * 3 * beat < length]
    return room(mix(parts, length))


def alarm():
    """Bells first; the clarinet only comes in if you ignore them."""
    beat = 0.42
    call = ["D5", "A4", "F4", "A4"]
    parts = [(i * beat, bell(call[i % 4], 1.6, 0.4)) for i in range(16)]
    solo, _ = tune([("D4", 2), ("F4", 1), ("A4", 1), ("G4", 2), ("E4", 2)], beat, -0.6)
    parts += [(start + 8 * beat, sound) for start, sound in solo]
    return room(mix(parts, 16 * beat))


def till():
    """The cash register of a famous restaurant job."""
    parts = [(0, wood(420)), (0.07, wood(310)), (0.14, bell("E6", 1.2, 0.5))]
    return room(mix(parts, 1.3), 0.4, 0.12)


def sigh():
    return room(mix(tune([("A4", 0.8), ("F4", 1.4, 2.0)], 0.26)[0], 0.65), 0.7)


def question():
    return room(mix(tune([("D4", 0.6), ("A4", 1.3, -1.5)], 0.24)[0], 0.55), 0.7)


def bells():
    return room(mix([(0, bell("A5", 1.4)), (0.13, bell("D6", 1.4))], 1.6), 0.7)


def squeak():
    """The reed betrays him."""
    return room(mix(tune([("D4", 0.7), ("B5", 0.35, 5.0), ("D4", 0.9, -0.8)], 0.26)[0], 0.6), 0.6)


def lock():
    return room(mix([(0, wood(330)), (0.055, wood(220))], 0.25), 0.25, 0.1) * 0.6


def unlock():
    return room(mix([(0, wood(240)), (0.055, wood(380))], 0.25), 0.25, 0.1) * 0.6


def charging():
    return room(mix([(0, bell("D5", 1.0, 0.4)), (0.11, bell("A5", 1.2, 0.4))], 1.3), 0.5)


def battery():
    return room(mix(tune([("F4", 0.7), ("E4", 0.7), ("D4", 1.6, 1.0)], 0.28)[0], 0.95), 0.8)


SOUNDS = {
    "ringtones/Sarabanda_del_taller": ringtone,
    "alarms/Campanas_y_clarinete": alarm,
    "notifications/Caja_registradora": till,
    "notifications/Suspiro": sigh,
    "notifications/Pregunta": question,
    "notifications/Campanillas": bells,
    "notifications/Gallo": squeak,
    "ui/Angel_Lock": lock,
    "ui/Angel_Unlock": unlock,
    "ui/Angel_Charging": charging,
    "ui/Angel_LowBattery": battery,
}


def save(name, sound):
    quiet = name.startswith("ui/")
    peak = 0.35 if quiet else 0.85
    sound = sound * (peak / np.abs(sound).max())
    fade = int(0.02 * RATE)
    sound[-fade:] *= np.linspace(1, 0, fade)
    path = HERE / f"{name}.ogg"
    path.parent.mkdir(exist_ok=True)
    draft = path.with_suffix(".wav")
    with wave.open(str(draft), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((sound * 32767).astype("<i2").tobytes())
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", draft, "-c:a", "libvorbis", "-q:a", "5"]
    if name.startswith("ringtones/") or name.startswith("alarms/"):
        command += ["-metadata", "ANDROID_LOOP=true"]
    title = path.stem.replace("_", " ")
    subprocess.run([*command, "-metadata", f"TITLE={title}", path], check=True)
    draft.unlink()
    print(f"{name}: {len(sound) / RATE:.1f} s, {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    for name, make in SOUNDS.items():
        save(name, make())
