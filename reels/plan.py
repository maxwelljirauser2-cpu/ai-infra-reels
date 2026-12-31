"""Pick the next lesson to produce.

    python -m reels.plan            # prints and sets GitHub output 'storyboard' (path or empty)

Prepared-storyboard mode only: the next `pending` queue entry that you approved (content_approved_at,
set by tools/apply_edits.py from the lesson editor) and that has a valid storyboard is chosen.
Entries without a storyboard are left alone (never invented at run time). Entries whose storyboard is
invalid are marked failed with the reason, so the daily run moves on to the next lesson.
"""
from __future__ import annotations

import os
import sys

from .config import QUEUE_FILE, ROOT, load_json, write_json
from .validate import validate_storyboard


def storyboard_path(qid: str):
    found = sorted((ROOT / "storyboards").glob(f"{qid}*.json"))
    return found[0] if found else None


def pick(push: bool = True):
    from .queue import commit_and_push, git, load_queue, transition
    queue = load_queue()
    for item in queue["queue"]:
        if item["status"] != "pending":
            continue
        qid = item["id"]
        if not item.get("content_approved_at"):
            print(f"{qid}: content not approved yet, skipping")
            continue
        path = storyboard_path(qid)
        if path is None:
            print(f"{qid}: no storyboard yet, skipping")
            continue
        rep = validate_storyboard(load_json(path))
        if not rep.errors:
            print(f"{qid}: using {path.relative_to(ROOT).as_posix()}")
            return path.relative_to(ROOT).as_posix()
        reason = "invalid storyboard: " + "; ".join(rep.errors[:3])
        print(f"{qid}: {reason}")
        if push:
            git("fetch", "origin", "main")
            git("checkout", "-q", "--detach", "origin/main")
        q = load_queue()
        transition(q, qid, "processing")
        transition(q, qid, "failed")
        next(i for i in q["queue"] if i["id"] == qid)["recovery_reason"] = reason[:300]
        write_json(QUEUE_FILE, q)
        if push:
            commit_and_push([QUEUE_FILE], f"Skip {qid}: invalid storyboard")
    return None


def main(argv=None):
    path = pick(push="--no-push" not in (argv or sys.argv[1:]))
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"storyboard={path or ''}\n")
    print(f"STORYBOARD={path or ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
