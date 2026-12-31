"""Apply lesson_edits.json (exported from _review/lessons.html) to storyboards/ and the queue.

    python tools/apply_edits.py [path/to/lesson_edits.json]     # default: ~/Downloads/lesson_edits.json

Only lessons that are still `pending` can change. Every changed lesson is validated; lessons with
errors are reported and NOT written. Notes and approvals are printed and kept in _review/.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from lesson_kit import dedupe_key  # noqa: E402
from reels.config import QUEUE_FILE, load_json, write_json  # noqa: E402
from reels.validate import validate_storyboard  # noqa: E402

ALLOWED_TOP = {"schema_version", "queue_id", "category", "template", "episode", "topic", "title",
               "learning_objective", "scenes", "facebook"}


def main(argv):
    src = Path(argv[0]) if argv else Path.home() / "Downloads" / "lesson_edits.json"
    data = json.loads(src.read_text(encoding="utf-8"))
    if data.get("format") != "ai-reels-edits/1":
        raise SystemExit(f"{src} is not an export from the lesson editor")
    queue = load_json(QUEUE_FILE)
    items = {e["id"]: e for e in queue["queue"]}
    written, rejected = [], {}
    for sb in data.get("lessons", []):
        qid = sb.get("queue_id", "?")
        path = ROOT / "storyboards" / f"{qid}.json"
        if qid not in items or not path.is_file():
            rejected[qid] = ["unknown lesson"]
            continue
        if items[qid]["status"] != "pending":
            rejected[qid] = [f"already {items[qid]['status']}; it cannot change any more"]
            continue
        old = load_json(path)
        sb = {k: v for k, v in sb.items() if k in ALLOWED_TOP}
        # identity fields never come from the browser
        for k in ("schema_version", "queue_id", "category", "template", "episode"):
            sb[k] = old[k]
        sb["topic"] = sb["title"] = str(sb.get("title", "")).strip()
        rep = validate_storyboard(sb, check_queue=False)
        if rep.errors:
            rejected[qid] = rep.errors
            continue
        if sb == old:
            continue
        write_json(path, sb)
        if items[qid]["topic"] != sb["topic"]:
            items[qid].update(topic=sb["topic"], topic_en=sb["topic"], dedupe_key=dedupe_key(sb["topic"]))
        written.append(qid)
    # approvals: only lessons that were applied cleanly (or not edited) and are still pending
    from datetime import datetime, timezone
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for qid in data.get("approved", []):
        if qid in items and qid not in rejected and items[qid]["status"] == "pending":
            items[qid].setdefault("content_approved_at", stamp)
    write_json(QUEUE_FILE, queue)
    keep = ROOT / "_review" / "last_edits.json"
    write_json(keep, {"source": str(src), "written": written, "rejected": rejected,
                      "notes": data.get("notes", {}), "approved": data.get("approved", [])})
    print(f"Updated: {', '.join(written) or 'none'}")
    for qid, errs in rejected.items():
        print(f"NOT applied {qid}:")
        for e in errs:
            print("   -", e)
    for qid, note in sorted(data.get("notes", {}).items()):
        print(f"NOTE {qid}: {note}")
    print(f"Approved: {', '.join(data.get('approved', [])) or 'none'}")
    return 1 if rejected else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
