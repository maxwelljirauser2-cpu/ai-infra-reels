"""Builds a self-contained HTML editor for all prepared lessons.

    python tools/make_editor.py            # writes _review/lessons.html

Open the file in a browser, edit, then press "Export changes". That downloads lesson_edits.json,
which tools/apply_edits.py writes back into storyboards/ (and validates).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from reels.config import CATALOG_FILE, QUEUE_FILE, load_json  # noqa: E402

TEMPLATE = (ROOT / "tools" / "editor_template.html").read_text(encoding="utf-8")


def main():
    queue = {e["id"]: e for e in load_json(QUEUE_FILE)["queue"]}
    lessons = []
    for p in sorted((ROOT / "storyboards").glob("AI*.json")):
        sb = load_json(p)
        sb["_status"] = queue.get(sb["queue_id"], {}).get("status", "?")
        sb["_approved"] = bool(queue.get(sb["queue_id"], {}).get("content_approved_at"))
        lessons.append(sb)
    cat = load_json(CATALOG_FILE)
    data = {"lessons": lessons, "components": cat["components"], "icons": cat["icons"]}
    html = TEMPLATE.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    out = ROOT / "_review" / "lessons.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(lessons)} lessons)")


if __name__ == "__main__":
    main()
