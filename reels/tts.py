"""Pluggable English TTS providers.

  elevenlabs  your cloned voice (production). Needs ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID.
  edge        free Microsoft neural voice. Only for visual previews, it is NOT your voice.

Each provider turns text into an audio file and returns word timings (used to sync animations
to the spoken words). Selection: config["tts"]["provider"], overridable with REELS_TTS_PROVIDER.
"""
from __future__ import annotations

import asyncio
import base64
import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Synth:
    path: Path
    words: list = field(default_factory=list)  # [{"text", "start", "end"}] seconds from audio start


class TTSProvider(ABC):
    name = "base"
    extension = "mp3"
    word_timing = True      # provider returns word boundaries

    def __init__(self, cfg: dict):
        self.cfg = cfg

    def fingerprint(self, speed: float) -> str:
        """String folded into the cache key (voice / model / settings / speed). Never a secret."""
        return f"{self.name}|{speed}|" + "|".join(f"{k}={v}" for k, v in sorted(self.cfg.items()) if k != "cost")

    @abstractmethod
    def synthesize(self, text: str, out_path: Path, speed: float, previous_text: str = "",
                   next_text: str = "") -> Synth:
        """previous_text / next_text: the narration around this part, so providers that support it
        keep one continuous intonation across scenes (not spoken, only used as context)."""


class EdgeTTS(TTSProvider):
    name = "edge"

    def synthesize(self, text, out_path, speed, previous_text="", next_text=""):
        import edge_tts
        rate = f"{round((speed - 1) * 100):+d}%"
        words: list = []

        async def run():
            comm = edge_tts.Communicate(text, self.cfg["voice"], rate=rate, pitch=self.cfg.get("pitch", "+0Hz"),
                                        boundary="WordBoundary")
            with open(out_path, "wb") as fh:
                async for chunk in comm.stream():
                    if chunk["type"] == "audio":
                        fh.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        s = chunk["offset"] / 1e7
                        words.append({"text": chunk["text"], "start": s, "end": s + chunk["duration"] / 1e7})

        for attempt in range(3):
            try:
                words.clear()
                asyncio.run(run())
                break
            except Exception:
                if attempt == 2:
                    raise
        return Synth(Path(out_path), words)


class ElevenLabsTTS(TTSProvider):
    """ElevenLabs text-to-speech with character timestamps (converted to word timings)."""
    name = "elevenlabs"

    def _voice_id(self):
        v = os.environ.get(self.cfg["voice_id_env"], "").strip()
        if not v:
            raise RuntimeError(f"Set {self.cfg['voice_id_env']} (the Voice ID of your cloned voice).")
        return v

    def _settings(self, speed):
        """Voice settings from config; REELS_ELEVEN_STABILITY / _STYLE / _SIMILARITY override them (for samples)."""
        def num(env, key, default):
            v = os.environ.get(env, "").strip()
            return float(v) if v else float(self.cfg.get(key, default))
        return {"stability": num("REELS_ELEVEN_STABILITY", "stability", 0.5),
                "similarity_boost": num("REELS_ELEVEN_SIMILARITY", "similarity_boost", 0.8),
                "style": num("REELS_ELEVEN_STYLE", "style", 0.0), "use_speaker_boost": True,
                "speed": max(0.7, min(1.2, speed))}

    def _stitch(self):
        v = os.environ.get("REELS_ELEVEN_STITCH", "").strip().lower()
        return v in ("1", "true") if v else bool(self.cfg.get("stitch", False))

    def fingerprint(self, speed):
        # voice id, model and the effective settings are all in the cache key, so a change never reuses old audio
        vid = os.environ.get(self.cfg["voice_id_env"], "").strip()
        s = self._settings(speed)
        return (f"elevenlabs|voice={vid}|model={os.environ.get('REELS_ELEVEN_MODEL') or self.cfg['model_id']}|"
                + "|".join(f"{k}={v}" for k, v in sorted(s.items())) + f"|stitch={int(self._stitch())}")

    def synthesize(self, text, out_path, speed, previous_text="", next_text=""):
        import requests
        key = os.environ.get(self.cfg["api_key_env"], "").strip()
        if not key:
            raise RuntimeError(f"Set {self.cfg['api_key_env']}.")
        voice = self._voice_id()
        model = os.environ.get("REELS_ELEVEN_MODEL") or self.cfg["model_id"]
        body = {"text": text, "model_id": model, "voice_settings": self._settings(speed)}
        # Optional request stitching (config tts.providers.elevenlabs.stitch): the surrounding narration
        # is sent as context for one continuous intonation. Off by default; the plain delivery was preferred.
        if previous_text and self._stitch():
            body["previous_text"] = previous_text[-1000:]
        if next_text and self._stitch():
            body["next_text"] = next_text[:1000]
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps"
        r = None
        for attempt in range(4):
            r = requests.post(url, headers={"xi-api-key": key}, params={"output_format": "mp3_44100_128"},
                              json=body, timeout=180)
            if r.status_code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(4 * (attempt + 1))
                continue
            break
        if r.status_code >= 400:
            # never echo the key; the body explains quota / voice problems
            raise RuntimeError(f"ElevenLabs HTTP {r.status_code}: {r.text[:300]}")
        data = r.json()
        Path(out_path).write_bytes(base64.b64decode(data["audio_base64"]))
        return Synth(Path(out_path), words_from_chars(data.get("alignment")))


def words_from_chars(al):
    """ElevenLabs character alignment -> word list [{"text","start","end"}]."""
    if not al:
        return []
    chars, starts, ends = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, s, e = [], "", None, None
    for ch, a, b in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append({"text": cur, "start": s, "end": e})
                cur, s = "", None
            continue
        if s is None:
            s = a
        cur += ch
        e = b
    if cur:
        words.append({"text": cur, "start": s, "end": e})
    return words


PROVIDERS = {"edge": EdgeTTS, "elevenlabs": ElevenLabsTTS}


def get_provider(config: dict) -> TTSProvider:
    name = os.environ.get("REELS_TTS_PROVIDER") or config["tts"]["provider"]
    if name not in PROVIDERS:
        raise ValueError(f"Unknown TTS provider '{name}'. Available: {sorted(PROVIDERS)}")
    return PROVIDERS[name](config["tts"]["providers"][name])
