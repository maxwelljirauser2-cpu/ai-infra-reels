"""Original background music, synthesized in code (no samples, no licences, no Content ID claims).

    python -m reels.music AI003 40 out.wav       # 40 seconds for lesson AI003

A slow ambient pad (detuned sine chords), a soft sub bass, sparse low plucks and a synthetic reverb.
Key, chord progression, tempo and whether plucks play are chosen from the lesson number, so lessons
sound different while each lesson always renders the same. Energy is kept mostly below ~1.5 kHz so it
does not mask speech; the merge step also ducks it under the voice.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]
# (mode, scale degrees of the 4 chords)
PROGRESSIONS = [
    ("major", [0, 4, 5, 3]),   # I  V  vi IV
    ("major", [0, 5, 3, 4]),   # I  vi IV V
    ("minor", [0, 5, 2, 6]),   # i  VI III VII
    ("major", [3, 4, 0, 5]),   # IV V  I  vi
    ("minor", [0, 3, 5, 4]),   # i  iv VI v
]
ROOTS = [57, 60, 62, 55, 53, 58]       # A3 C4 D4 G3 F3 Bb3 (MIDI)


def _hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def _chord(root: int, mode: str, degree: int) -> list:
    scale = MAJOR if mode == "major" else MINOR
    out = []
    for k in (0, 2, 4, 6):            # 7th chords sound softer and more "ambient"
        d = degree + k
        out.append(root + scale[d % 7] + 12 * (d // 7))
    return out


def _lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    """Gentle FFT low-pass (smooth roll-off over one octave above the cutoff)."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = np.fft.rfft(x, axis=0)
    gain = np.clip(1 - np.log2(np.maximum(f, 1) / cutoff), 0, 1)
    gain[f <= cutoff] = 1.0
    return np.fft.irfft(spec * (gain[:, None] if x.ndim == 2 else gain), n=n, axis=0)


def _reverb(x: np.ndarray, rng: np.random.Generator, seconds=2.2, wet=0.32) -> np.ndarray:
    n_ir = int(seconds * SR)
    t = np.arange(n_ir) / SR
    out = np.empty_like(x)
    for ch in range(x.shape[1]):
        ir = rng.standard_normal(n_ir) * np.exp(-t / 0.55)
        ir[: int(0.012 * SR)] = 0                      # short pre-delay
        ir /= np.sqrt(np.sum(ir ** 2))
        n = len(x) + n_ir
        y = np.fft.irfft(np.fft.rfft(x[:, ch], n) * np.fft.rfft(ir, n), n)[: len(x)]
        out[:, ch] = (1 - wet) * x[:, ch] + wet * y
    return out


def make_music(seconds: float, lesson_number: int) -> np.ndarray:
    """Stereo float32 array, peak about 0.5."""
    n = lesson_number
    mode, prog = PROGRESSIONS[n % len(PROGRESSIONS)]
    root = ROOTS[(n * 5) % len(ROOTS)]
    chord_len = [4.0, 4.5, 3.6][n % 3]
    plucks = True
    rng = np.random.default_rng(1000 + n)
    total = int((seconds + 0.5) * SR)
    t = np.arange(total) / SR
    out = np.zeros((total, 2), np.float64)

    # pad: overlapping chords with raised-cosine envelopes
    fade = 1.2
    i, start = 0, 0.0
    while start < seconds + 0.5:
        notes = _chord(root, mode, prog[i % len(prog)])
        a, b = max(0.0, start - fade / 2), min(seconds + 0.5, start + chord_len + fade / 2)
        ia, ib = int(a * SR), int(b * SR)
        seg_t = t[ia:ib] - a
        dur = b - a
        env = np.minimum(1.0, np.minimum(seg_t / fade, (dur - seg_t) / fade))
        env = 0.5 - 0.5 * np.cos(np.pi * np.clip(env, 0, 1))
        for j, m in enumerate(notes):
            f = _hz(m)                                  # mid register: audible on phone / laptop speakers
            for side, cents in ((0, -6.0), (1, 6.0)):   # detune left/right for width
                ff = f * 2 ** (cents / 1200)
                ph = rng.uniform(0, 2 * np.pi)
                w = np.sin(2 * np.pi * ff * seg_t + ph) + 0.18 * np.sin(4 * np.pi * ff * seg_t + ph)
                out[ia:ib, side] += 0.16 * env * w
        # sub bass on the chord root
        fb = _hz(notes[0] - 12)
        out[ia:ib, :] += (0.08 * env * np.sin(2 * np.pi * fb * seg_t))[:, None]
        start += chord_len
        i += 1

    # slow breathing of the pad
    out *= (0.85 + 0.15 * np.sin(2 * np.pi * 0.11 * t + n))[:, None]

    # sparse soft plucks on chord tones (every other lesson)
    if plucks:
        step = chord_len / 4
        k, tt = 0, 0.8
        while tt < seconds - 0.5:
            notes = _chord(root, mode, prog[int(tt // chord_len) % len(prog)])
            m = notes[[0, 1, 2, 1, 3, 2][k % 6]] + 12
            ia = int(tt * SR)
            ln = min(int(1.6 * SR), total - ia)
            pt = np.arange(ln) / SR
            w = (np.sin(2 * np.pi * _hz(m) * pt) + 0.3 * np.sin(2 * np.pi * 2 * _hz(m) * pt)) * np.exp(-pt * 3.2)
            pan = 0.5 + 0.3 * np.sin(k)
            out[ia:ia + ln, 0] += 0.12 * (1 - pan) * w
            out[ia:ia + ln, 1] += 0.12 * pan * w
            k += 1
            tt += step * (2 if k % 3 == 0 else 1)

    out = _lowpass(out, 2200.0)
    out = _reverb(out, rng)
    # trim to length, then fade in / out (so the very end is silent)
    out = out[: int(seconds * SR)]
    fi, fo = min(int(1.5 * SR), len(out) // 3), min(int(2.0 * SR), len(out) // 3)
    out[:fi] *= np.linspace(0, 1, fi)[:, None]
    out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    peak = np.max(np.abs(out)) or 1.0
    return (0.5 * out / peak).astype(np.float32)


def lesson_number(queue_id: str) -> int:
    digits = "".join(ch for ch in queue_id if ch.isdigit())
    return int(digits) if digits else 0


def write_music(path: Path, seconds: float, queue_id: str) -> Path:
    sf.write(path, make_music(seconds, lesson_number(queue_id)), SR, subtype="PCM_16")
    return path


if __name__ == "__main__":
    qid, secs, out = sys.argv[1], float(sys.argv[2]), Path(sys.argv[3])
    write_music(out, secs, qid)
    print(f"wrote {out} ({secs:.1f}s, lesson {qid})")
