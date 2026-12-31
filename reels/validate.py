"""Storyboard validator. Runs before any audio or render work.

    python -m reels.validate storyboards/AI001.json [--no-queue]

Checks: required fields, catalog field types and text limits, template sequence, icon names, sync tokens,
English-only text, narration length, caption and hashtags, queue consistency. Exit code 1 on any error.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

from .config import CATALOG_FILE, QUEUE_FILE, TEMPLATES_FILE, load_json

CATEGORIES = {"ai_basics", "machine_learning", "generative_ai", "prompt_engineering", "rag", "agents_tools",
              "ai_for_infra", "ai_ops_security"}
URL = re.compile(r"https?://|www\.", re.I)
# Words that make a technical reel sound like marketing instead of engineering.
HYPE = ["revolutionary", "game-changer", "game changer", "magic", "mind-blowing", "unbelievable", "skyrocket"]


@lru_cache(maxsize=1)
def _catalog():
    return load_json(CATALOG_FILE)


@lru_cache(maxsize=1)
def _templates():
    return load_json(TEMPLATES_FILE)


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def error(self, m):
        self.errors.append(m)

    def warn(self, m):
        self.warnings.append(m)


def non_latin(text: str):
    """First letter that is not Latin (e.g. Malayalam, Cyrillic), else None. Digits, symbols, arrows are fine."""
    for ch in text:
        if ch.isalpha() and "LATIN" not in unicodedata.name(ch, ""):
            return ch
    return None


def check_value(spec, value, label, ctx, rep: Report):
    if isinstance(spec, dict):
        if "list" in spec:
            if not isinstance(value, list):
                return rep.error(f"{label}: expected a list")
            if not spec.get("min", 0) <= len(value) <= spec.get("max", 99):
                rep.error(f"{label}: needs {spec.get('min', 0)}-{spec.get('max', 99)} items, got {len(value)}")
            for i, item in enumerate(value):
                check_value(spec["list"], item, f"{label}[{i}]", ctx, rep)
            return
        if "object" in spec:
            if not isinstance(value, dict):
                return rep.error(f"{label}: expected an object")
            for k, sub in spec["object"].items():
                optional = isinstance(sub, str) and sub.endswith("?")
                if isinstance(sub, str):
                    sub = sub.rstrip("?")
                if k not in value:
                    if not optional:
                        rep.error(f"{label}: missing '{k}'")
                    continue
                check_value(sub, value[k], f"{label}.{k}", ctx, rep)
            for k in value:
                if k not in spec["object"]:
                    rep.error(f"{label}: unknown field '{k}'")
            return
    kind, _, arg = spec.partition(":")
    if kind == "str":
        if not isinstance(value, str) or not value.strip():
            rep.error(f"{label}: must be a non-empty string")
    elif kind == "text":
        n = int(arg)
        if not isinstance(value, str) or not value.strip():
            rep.error(f"{label}: must be non-empty text")
        else:
            if len(value) > n:
                rep.error(f"{label}: {len(value)} characters exceeds the on-screen limit {n}")
            if URL.search(value):
                rep.error(f"{label}: URLs are not allowed on screen (the outro shows the website)")
            ctx["screen_text"].append((label, value))
    elif kind == "int":
        lo, hi = (int(x) for x in arg.split("-"))
        if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
            rep.error(f"{label}: must be an integer {lo}-{hi}")
    elif kind == "float":
        m = re.match(r"(-?[\d.]+)-(-?[\d.]+)$", arg)
        lo, hi = float(m.group(1)), float(m.group(2))
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
            rep.error(f"{label}: must be a number {lo}..{hi}")
    elif kind == "enum":
        if value not in arg.split("|"):
            rep.error(f"{label}: '{value}' not in {arg}")
    elif kind == "icon":
        if value not in _catalog()["icons"]:
            rep.error(f"{label}: unknown icon '{value}' (available: {', '.join(_catalog()['icons'])})")
    else:
        rep.error(f"{label}: unknown field type '{spec}' in catalog")


def _words(s: str) -> list:
    return re.findall(r"[a-z0-9']+", s.lower())


def validate_scene(scene, idx, ctx, rep):
    cat = _catalog()
    stype = scene.get("type")
    label = f"scene[{idx}] ({scene.get('id')}/{stype})"
    comp = cat["components"].get(stype)
    if comp is None:
        rep.error(f"{label}: unsupported type '{stype}'")
        return
    for f in cat["common_required_fields"]:
        if f not in scene:
            rep.error(f"{label}: missing '{f}'")
    allowed = set(cat["common_required_fields"]) | set(cat["common_optional_fields"]) | set(comp["required"]) | set(comp["optional"])
    for k in scene:
        if k not in allowed:
            rep.error(f"{label}: unknown field '{k}' for {stype}")
    for k, spec in comp["required"].items():
        if k not in scene:
            rep.error(f"{label}: missing required '{k}'")
        else:
            check_value(spec, scene[k], f"{label}.{k}", ctx, rep)
    for k, spec in {**comp["optional"], **cat["common_optional_fields"]}.items():
        if k in scene:
            check_value(spec, scene[k], f"{label}.{k}", ctx, rep)

    narr = scene.get("narration")
    if not isinstance(narr, str) or not narr.strip():
        rep.error(f"{label}: empty narration")
        return
    n = len(narr.split())
    ctx["words"] += n
    if n > 55:
        rep.error(f"{label}: narration has {n} words; keep a scene under 55 so the reel stays quick")
    if re.search(r"[<>{}\[\]]|\bSSML\b", narr):
        rep.error(f"{label}: narration contains markup or directions")
    if URL.search(narr):
        rep.error(f"{label}: no URLs in narration (say 'PowerShell Academy dot com')")
    ctx["narration"].append((f"scene '{scene.get('id')}' narration", narr))

    # sync tokens must really be spoken, in order
    sync = scene.get("sync") or []
    if sync:
        spoken = _words(narr)
        cursor = 0
        for tok in sync:
            first = _words(str(tok))[:1]
            if not first or first[0] not in spoken[cursor:]:
                rep.error(f"{label}: sync token '{tok}' is not spoken (in order) in the narration")
                break
            cursor += spoken[cursor:].index(first[0]) + 1
    if stype == "diagram_flow" and sync and len(sync) != len(scene.get("nodes", [])):
        rep.error(f"{label}: sync needs one token per node ({len(scene.get('nodes', []))})")
    if stype == "steps" and sync and len(sync) != len(scene.get("steps", [])):
        rep.error(f"{label}: sync needs one token per step ({len(scene.get('steps', []))})")
    if stype == "code_snippet" and sync and len(sync) != len(scene.get("lines", [])):
        rep.error(f"{label}: sync needs one token per code line ({len(scene.get('lines', []))})")


def validate_sequence(scenes, template, rep):
    seq = template["sequence"]
    types = tuple(s.get("type") for s in scenes)

    @lru_cache(maxsize=None)
    def match(ri, si):
        if ri == len(seq):
            return si == len(types)
        role = seq[ri]
        lo = 1 if role.get("required") else 0
        for n in range(lo, role.get("max_repeats", 1) + 1):
            end = si + n
            if end <= len(types) and all(t in role["allowed_types"] for t in types[si:end]) and match(ri + 1, end):
                return True
        return False

    if not match(0, 0):
        rep.error("scene sequence does not match template '%s': %s" % (template["name"], " -> ".join(map(str, types))))


def validate_storyboard(sb: dict, check_queue: bool = True, queue_file: Path = QUEUE_FILE) -> Report:
    rep = Report()
    ctx = {"screen_text": [], "narration": [], "words": 0}
    for f in ("queue_id", "category", "episode", "title", "topic", "learning_objective", "template", "scenes", "facebook"):
        if f not in sb:
            rep.error(f"missing top-level field '{f}'")
    if rep.errors:
        return rep
    if sb["category"] not in CATEGORIES:
        rep.error(f"unknown category '{sb['category']}'")
    tpl = _templates()["templates"].get(sb["template"])
    if tpl is None:
        rep.error(f"unknown template '{sb['template']}'")
    elif sb["category"] not in tpl["categories"]:
        rep.error(f"category '{sb['category']}' not supported by template '{sb['template']}'")
    if not isinstance(sb["episode"], int) or sb["episode"] < 1:
        rep.error("episode must be a positive integer")
    if not str(sb["learning_objective"]).strip():
        rep.error("learning_objective is empty")

    scenes = sb["scenes"]
    ids = [s.get("id") for s in scenes]
    if len(ids) != len(set(ids)):
        rep.error("duplicate scene ids")
    for i, s in enumerate(scenes):
        validate_scene(s, i, ctx, rep)
    if tpl:
        validate_sequence(scenes, tpl, rep)
        if not tpl["min_scenes"] <= len(scenes) <= tpl["max_scenes"]:
            rep.error(f"{len(scenes)} scenes; template allows {tpl['min_scenes']}-{tpl['max_scenes']}")
    if scenes and scenes[0].get("type") != "hook":
        rep.error("first scene must be a hook")
    if scenes and scenes[-1].get("type") != "outro":
        rep.error("last scene must be the outro")

    # English only
    for label, text in ctx["narration"] + ctx["screen_text"] + [("facebook.caption", str(sb["facebook"].get("caption", "")))]:
        bad = non_latin(text)
        if bad:
            rep.error(f"{label}: contains a non-English letter '{bad}'")
    blob = " ".join(t for _, t in ctx["narration"] + ctx["screen_text"]).lower()
    for w in HYPE:
        if w in blob:
            rep.error(f"hype word '{w}': say it plainly like an engineer")

    # length
    if tpl:
        target = tpl["target_narration_words"]
        if not 0.6 * target <= ctx["words"] <= 1.45 * target:
            rep.warn(f"{ctx['words']} narration words (template target {target})")
    est = ctx["words"] / 2.55 + len(scenes) * 0.8
    rep.warn(f"estimated duration ~{est:.0f}s (real duration is measured after TTS)")
    if est < 22 or est > 62:
        rep.error(f"estimated duration ~{est:.0f}s is outside the 22-62 s range")

    # facebook text
    fb = sb["facebook"]
    cap = str(fb.get("caption", "")).strip()
    if not cap:
        rep.error("facebook.caption is empty")
    elif len(cap) > 600:
        rep.error("facebook.caption is longer than 600 characters")
    tags = fb.get("hashtags")
    if not isinstance(tags, list) or not 4 <= len(tags) <= 10 or not all(isinstance(t, str) and re.fullmatch(r"#\w+", t) for t in tags):
        rep.error("facebook.hashtags must be 4-10 strings like '#AI'")
    elif "#PowerShellAcademy" not in tags:
        rep.error("facebook.hashtags must include #PowerShellAcademy")

    if check_queue:
        if not Path(queue_file).is_file():
            rep.error("publishing queue not found")
        else:
            q = [i for i in load_json(queue_file)["queue"] if i["id"] == sb["queue_id"]]
            if len(q) != 1:
                rep.error(f"queue_id '{sb['queue_id']}' must match exactly one queue entry")
            else:
                for k in ("topic", "template", "category"):
                    if sb[k] != q[0].get(k):
                        rep.error(f"{k} '{sb[k]}' differs from queue '{q[0].get(k)}'")
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard")
    ap.add_argument("--no-queue", action="store_true")
    args = ap.parse_args(argv)
    sb = load_json(Path(args.storyboard))
    rep = validate_storyboard(sb, check_queue=not args.no_queue)
    for w in rep.warnings:
        print("WARNING:", w)
    for e in rep.errors:
        print("ERROR:", e)
    if rep.errors:
        print(f"INVALID: {len(rep.errors)} error(s)")
        return 1
    print(f"VALID: {sb['queue_id']} | {sb['title']} | {len(sb['scenes'])} scenes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
