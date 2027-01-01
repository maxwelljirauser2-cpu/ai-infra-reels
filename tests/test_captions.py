"""Subtitle timing: written words mapped onto spoken (respelled) words, and grouping into short lines."""
import pytest

from reels.narration import caption_words


def spoken(*words):
    return [{"text": w, "start": i * 1.0, "end": i * 1.0 + 0.8} for i, w in enumerate(words)]


def test_respelled_words_keep_written_form_and_span_their_spoken_parts():
    lex = {"PowerShell": "Power Shell", "GPU": "G P U"}
    import reels.narration as n
    orig = n._lexicon
    n._lexicon = lambda: lex
    try:
        out = caption_words("PowerShell uses a GPU.", spoken("Power", "Shell", "uses", "a", "G", "P", "U."), 0, 7)
    finally:
        n._lexicon = orig
    assert [w["text"] for w in out] == ["PowerShell", "uses", "a", "GPU."]
    assert out[0]["start"] == 0.0 and out[0]["end"] == 1.8      # Power .. Shell
    assert out[3]["start"] == 4.0 and out[3]["end"] == 6.8      # G .. U


def test_count_mismatch_falls_back_to_proportional_timing():
    out = caption_words("one two three", spoken("one", "two"), 0.0, 3.0)
    assert [w["text"] for w in out] == ["one", "two", "three"]
    assert out[0]["start"] == 0.0 and abs(out[-1]["end"] - 3.0) < 1e-9
    assert all(a["end"] <= b["start"] + 1e-9 for a, b in zip(out, out[1:]))


def test_chunks_are_short_and_break_after_punctuation():
    pytest.importorskip("manim")
    from reels.scene import SUB_MAX_CHARS, ReelVideo
    words = spoken("Artificial", "intelligence", "is", "software,", "and", "it", "predicts", "the", "next", "token.")
    chunks = ReelVideo.caption_chunks(words, scene_end=20.0)
    lines = [" ".join(w["text"] for w in c["words"]) for c in chunks]
    assert all(len(l) <= SUB_MAX_CHARS or len(c["words"]) == 1 for l, c in zip(lines, chunks))
    assert any(l.endswith("software,") for l in lines)
    assert all(a["end"] <= b["start"] + 1e-9 for a, b in zip(chunks, chunks[1:]))
    assert chunks[-1]["end"] <= 20.0
