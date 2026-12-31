"""Unit tests that run without Manim, network, ElevenLabs or Facebook."""
import copy

import pytest

from reels import queue as q
from reels.config import ROOT, load_json
from reels.validate import validate_storyboard

BOARDS = sorted((ROOT / "storyboards").glob("*.json"))


@pytest.mark.parametrize("path", BOARDS, ids=[p.stem for p in BOARDS])
def test_prepared_storyboards_valid(path):
    assert validate_storyboard(load_json(path)).errors == []


def test_queue_integrity():
    assert q.check_integrity(q.load_queue()) == []


def test_every_storyboard_has_one_queue_entry():
    ids = [i["id"] for i in q.load_queue()["queue"]]
    for p in BOARDS:
        assert ids.count(p.stem) == 1


def board():
    return copy.deepcopy(load_json(ROOT / "storyboards" / "AI001.json"))


def errors_for(mutator):
    sb = board()
    mutator(sb)
    return validate_storyboard(sb).errors


def test_rejects_unknown_component():
    assert any("unsupported type" in e for e in errors_for(lambda sb: sb["scenes"][1].update(type="python_code")))


def test_rejects_non_english_text():
    assert any("non-English" in e for e in errors_for(lambda sb: sb["scenes"][1].update(term="\u0d05\u0d2e\u0d4d\u0d2e")))


def test_rejects_long_on_screen_text():
    assert any("on-screen limit" in e for e in errors_for(lambda sb: sb["scenes"][1].update(term="x" * 40)))


def test_rejects_url_on_screen():
    assert any("URL" in e for e in errors_for(lambda sb: sb["scenes"][1].update(example="see www.example.com")))


def test_rejects_unknown_icon():
    assert any("unknown icon" in e for e in errors_for(lambda sb: sb["scenes"][0].update(icon="rocket")))


def test_rejects_unspoken_sync_token():
    def mutate(sb):
        d = next(s for s in sb["scenes"] if s["type"] == "diagram_flow")
        d["sync"] = ["data", "model", "banana"]
    assert any("sync token" in e for e in errors_for(mutate))


def test_rejects_hype_word():
    assert any("hype" in e for e in errors_for(lambda sb: sb["scenes"][1].update(narration=sb["scenes"][1]["narration"] + " It is revolutionary.")))


def test_requires_brand_hashtag():
    def mutate(sb):
        sb["facebook"]["hashtags"] = ["#AI", "#DevOps", "#Cloud", "#Learning"]
    assert any("PowerShellAcademy" in e for e in errors_for(mutate))


def test_requires_outro_last():
    assert any("outro" in e for e in errors_for(lambda sb: sb["scenes"].pop()))


def test_queue_mismatch_detected():
    assert any("differs from queue" in e for e in errors_for(lambda sb: sb.update(topic="Something else")))


RESULT = {"queue_id": "AI900", "status": "published", "video_id": "123"}


def fresh_queue():
    return {"queue": [{"id": "AI900", "status": "pending", "dedupe_key": "aaa", "topic": "T", "history": []}]}


def test_queue_happy_path():
    qq = fresh_queue()
    for status in ("processing", "rendered", "verification_pending", "published"):
        assert q.transition(qq, "AI900", status, RESULT if status == "published" else None) is not False
    assert qq["queue"][0]["status"] == "published"


def test_published_is_final():
    qq = fresh_queue()
    for status in ("processing", "rendered", "verification_pending", "published"):
        q.transition(qq, "AI900", status, RESULT if status == "published" else None)
    with pytest.raises(Exception):
        q.transition(qq, "AI900", "pending")


def test_cannot_skip_to_rendered():
    with pytest.raises(Exception):
        q.transition(fresh_queue(), "AI900", "rendered")
