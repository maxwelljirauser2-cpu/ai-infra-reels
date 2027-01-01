"""Per-scene narration, exact durations and the audio-driven timeline.

Outputs (in the build dir):
  audio/scene_001.wav ...   lead-in silence + speech + pause, mono 44.1 kHz PCM
  narration.wav             all scenes concatenated
  timeline.json             per-scene start / speech_start / speech_end / end, word times, beats
Durations are measured from the actual samples, never estimated.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf

from .config import ROOT, load_config, write_json
from .tts import get_provider

SR = 44100                  # keep ElevenLabs' full quality (it delivers 44.1 kHz)
# Final voice mastering, used by the merge step and the voice samples: loudness only, to -14 LUFS
# (typical for Reels). No compression, so the voice keeps its natural dynamics.
MASTER_FILTER = "loudnorm=I=-14:TP=-1.0:LRA=11"
SILENCE_THRESHOLD = 0.006   # amplitude below which edges are trimmed
KEEP_EDGE = 0.04            # seconds of natural silence kept after trimming
PRONUNCIATION_FILE = ROOT / "config" / "pronunciation.json"


def _to_wav(src: Path, dst: Path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(SR),
                    "-sample_fmt", "s16", str(dst)], check=True)


def _trim(x: np.ndarray):
    """Trim silent edges. Returns (samples, seconds trimmed at the start)."""
    idx = np.where(np.abs(x) > SILENCE_THRESHOLD)[0]
    if idx.size == 0:
        return x, 0.0
    keep = int(KEEP_EDGE * SR)
    a, b = max(0, idx[0] - keep), min(len(x), idx[-1] + keep)
    return x[a:b], a / SR


def _lexicon() -> dict:
    if not PRONUNCIATION_FILE.is_file():
        return {}
    words = json.loads(PRONUNCIATION_FILE.read_text(encoding="utf-8")).get("words", {})
    return {unicodedata.normalize("NFC", k): unicodedata.normalize("NFC", v) for k, v in words.items()}


def _is_letter(ch: str) -> bool:
    return ch.isalnum() or ch in "_-/"


def apply_lexicon(text: str, lexicon: dict | None = None) -> str:
    """Replace whole words with their spoken form (longest first, case-sensitive). A match must not be
    glued to other letters, so 'RAG' is replaced but 'DRAG' is not."""
    lex = _lexicon() if lexicon is None else lexicon
    if not lex:
        return text
    keys = sorted(lex, key=len, reverse=True)
    out, i = [], 0
    while i < len(text):
        for k in keys:
            if text.startswith(k, i) and (i == 0 or not _is_letter(text[i - 1])) and \
                    (i + len(k) == len(text) or not _is_letter(text[i + len(k)])):
                out.append(lex[k])
                i += len(k)
                break
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def speakable(text: str) -> str:
    """Text as sent to TTS: pronunciation respellings applied, spacing and repeated punctuation tidied."""
    t = apply_lexicon(unicodedata.normalize("NFC", text))
    t = re.sub(r"([!?])\1+", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).strip()
    return t


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s).lower()
    return "".join(ch for ch in s if ch.isalnum())


def resolve_beats(scene: dict, words: list, speech_start: float, speech_end: float) -> list:
    """Absolute times for scene['sync'] tokens, matched in order against the spoken words.
    A token may be several words ('vector database'); it is matched on its first word.
    Falls back to even spacing across the speech when a token cannot be found."""
    sync = scene.get("sync") or []
    if not sync:
        return []
    beats, cursor = [], 0
    for token in sync:
        first = _norm(apply_lexicon(token).split()[0]) if token.split() else ""
        hit = None
        for i in range(cursor, len(words)):
            if first and (first == _norm(words[i]["text"]) or (len(first) > 3 and first in _norm(words[i]["text"]))):
                hit = i
                break
        if hit is None:
            beats = []
            break
        beats.append(words[hit]["start"])
        cursor = hit + 1
    if len(beats) == len(sync):
        return beats
    span = max(0.1, speech_end - speech_start)
    return [speech_start + span * i / len(sync) for i in range(len(sync))]


def caption_words(original: str, spoken: list, speech_start: float, speech_end: float) -> list:
    """Words as written in the storyboard (for on-screen subtitles), timed from the spoken words.
    The voice may be given respellings ('PowerShell' -> 'Power Shell', 'GPU' -> 'G P U'), so each written
    word takes as many spoken words as its spoken form has. If the counts do not line up (another TTS
    tokenization), times are spread over the speech in proportion to word length."""
    written = unicodedata.normalize("NFC", original).split()
    if not written:
        return []
    counts = [max(1, len(apply_lexicon(w).split())) for w in written]
    if spoken and sum(counts) == len(spoken):
        out, i = [], 0
        for w, c in zip(written, counts):
            seg = spoken[i:i + c]
            i += c
            out.append({"text": w, "start": seg[0]["start"], "end": seg[-1]["end"]})
        return out
    total = sum(len(w) for w in written)
    out, t = [], speech_start
    for w in written:
        d = (speech_end - speech_start) * len(w) / total
        out.append({"text": w, "start": t, "end": t + d})
        t += d
    return out


def build_narration(storyboard: dict, out_dir: Path, log=print) -> list:
    cfg = load_config()
    out_dir = Path(out_dir)
    adir = out_dir / "audio"
    adir.mkdir(parents=True, exist_ok=True)
    cache = ROOT / "assets" / "cache" / "tts"
    cache.mkdir(parents=True, exist_ok=True)

    provider = get_provider(cfg)
    # One house voice: the config decides the speed for every reel.
    speed = float(cfg["tts"].get("speed") or 1.0)
    lead = float(cfg["tts"]["lead_in_seconds"])
    default_pause = float(cfg["tts"]["default_pause_seconds"])
    log(f"TTS provider: {provider.name} | speed {speed}")

    texts = [speakable(s["narration"]) for s in storyboard["scenes"]]

    def synth(text: str, tag: str, prev: str = "", nxt: str = ""):
        """Cached synthesis -> (trimmed mono samples, words relative to the trimmed start)."""
        key = hashlib.sha256((provider.fingerprint(speed) + "|" + prev + "|" + text + "|" + nxt).encode("utf-8")).hexdigest()[:16]
        raw = cache / f"{key}.{provider.extension}"
        words_file = cache / f"{key}.words.json"
        if raw.is_file() and words_file.is_file():
            words = json.loads(words_file.read_text(encoding="utf-8"))
            log(f"  {tag:<26} cached")
        else:
            words = provider.synthesize(text, raw, speed, previous_text=prev, next_text=nxt).words
            write_json(words_file, words)
            log(f"  {tag:<26} synthesized")
        tmp = adir / f"_{key}.wav"
        _to_wav(raw, tmp)
        speech, trimmed = _trim(sf.read(tmp, dtype="float32")[0])
        tmp.unlink()
        return speech, [{"text": w["text"], "start": max(0.0, w["start"] - trimmed),
                         "end": max(0.0, w["end"] - trimmed)} for w in words]

    timeline, parts, cursor = [], [], 0.0
    for n, scene in enumerate(storyboard["scenes"], 1):
        text = texts[n - 1]
        speech, words = synth(text, f"scene {n:02d} {scene['id']}",
                              prev=" ".join(texts[:n - 1]), nxt=" ".join(texts[n:]))
        words_abs = [{"text": w["text"], "start": cursor + lead + w["start"], "end": cursor + lead + w["end"]}
                     for w in words]
        pause = float(scene.get("pause_after", default_pause))
        audio = np.concatenate([np.zeros(int(lead * SR), np.float32), speech, np.zeros(int(pause * SR), np.float32)])
        sf.write(adir / f"scene_{n:03d}.wav", audio, SR, subtype="PCM_16")
        dur = len(audio) / SR
        speech_start = cursor + lead
        speech_end = speech_start + len(speech) / SR
        timeline.append({
            "id": scene["id"], "type": scene["type"], "narration": text,
            "start": round(cursor, 4), "speech_start": round(speech_start, 4),
            "speech_end": round(speech_end, 4), "end": round(cursor + dur, 4), "duration": round(dur, 4),
            "words": [{"text": w["text"], "start": round(w["start"], 4), "end": round(w["end"], 4)} for w in words_abs],
            "captions": [{"text": w["text"], "start": round(w["start"], 4), "end": round(w["end"], 4)}
                         for w in caption_words(scene["narration"], words_abs, speech_start,
                                                speech_start + len(speech) / SR)],
            "beats": [round(b, 4) for b in resolve_beats(scene, words_abs, speech_start, speech_end)],
            "audio_file": f"audio/scene_{n:03d}.wav",
        })
        parts.append(audio)
        cursor += dur
        log(f"    {dur:5.2f}s total (speech {len(speech) / SR:4.2f}s)")
    full = np.concatenate(parts)
    sf.write(out_dir / "narration.wav", full, SR, subtype="PCM_16")
    write_json(out_dir / "timeline.json", timeline)
    log(f"Narration total: {len(full) / SR:.2f}s")
    return timeline
