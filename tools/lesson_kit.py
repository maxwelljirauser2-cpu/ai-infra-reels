"""Small helpers to write lessons as data. Each helper returns one storyboard scene (without an id)."""
import hashlib
import unicodedata

# Short sign-offs (about 2 seconds): viewers swipe away during long brand cards, which hurts retention.
OUTRO = [
    "Follow PowerShell Academy for more.",
    "Follow PowerShell Academy for the next lesson.",
    "More tomorrow. Follow PowerShell Academy.",
    "Follow PowerShell Academy to keep learning.",
]
TAGS = {
    "ai_basics": "#AIBasics", "machine_learning": "#MachineLearning", "generative_ai": "#GenerativeAI",
    "prompt_engineering": "#PromptEngineering", "rag": "#RAG", "agents_tools": "#AIAgents",
    "ai_for_infra": "#AIOps", "ai_ops_security": "#AISecurity",
}
SERIES = {
    "ai_basics": "AI basics", "machine_learning": "Machine learning", "generative_ai": "Generative AI",
    "prompt_engineering": "Prompt engineering", "rag": "RAG", "agents_tools": "Agents and tools",
    "ai_for_infra": "AI for infrastructure", "ai_ops_security": "AI operations and security",
}


def H(title, subtitle, icon, narration):
    return {"type": "hook", "title": title, "subtitle": subtitle, "icon": icon, "narration": narration}


def C(term, definition, narration, example=None, icon=None):
    s = {"type": "concept", "term": term, "definition": definition, "narration": narration}
    if example:
        s["example"] = example
    if icon:
        s["icon"] = icon
    return s


def N(value, label, narration, icon=None):
    s = {"type": "big_number", "value": value, "label": label, "narration": narration}
    if icon:
        s["icon"] = icon
    return s


def A(like, is_, narration):
    """like / is_: (title, text, icon)"""
    return {"type": "analogy", "like": {"title": like[0], "text": like[1], "icon": like[2]},
            "is": {"title": is_[0], "text": is_[1], "icon": is_[2]}, "narration": narration}


def D(nodes, narration, sync=None, title=None):
    """nodes: [(label, icon, note)]"""
    out = []
    for label, icon, note in nodes:
        nd = {"label": label, "icon": icon}
        if note:
            nd["note"] = note
        out.append(nd)
    s = {"type": "diagram_flow", "nodes": out, "narration": narration}
    if sync:
        s["sync"] = sync
    if title:
        s["title"] = title
    return s


def CMP(top, bottom, narration, title=None):
    """top / bottom: (title, [points])"""
    s = {"type": "compare", "top": {"title": top[0], "points": top[1]}, "bottom": {"title": bottom[0], "points": bottom[1]},
         "narration": narration}
    if title:
        s["title"] = title
    return s


def S(steps, narration, sync=None, title=None):
    s = {"type": "steps", "steps": steps, "narration": narration}
    if sync:
        s["sync"] = sync
    if title:
        s["title"] = title
    return s


def CH(prompt, reply, narration, prompt_label=None, reply_label=None):
    s = {"type": "chat_example", "prompt": prompt, "reply": reply, "narration": narration}
    if prompt_label:
        s["prompt_label"] = prompt_label
    if reply_label:
        s["reply_label"] = reply_label
    return s


def CODE(lines, narration, output=None, title=None, sync=None):
    s = {"type": "code_snippet", "lines": lines, "narration": narration}
    if output:
        s["output"] = output
    if title:
        s["title"] = title
    if sync:
        s["sync"] = sync
    return s


def Q(question, options, answer, narration, sync=("answer",)):
    s = {"type": "quiz", "question": question, "options": options, "answer": answer, "narration": narration}
    if sync:
        s["sync"] = list(sync)
    return s


def K(text, narration, icon="bulb"):
    return {"type": "takeaway", "text": text, "icon": icon, "narration": narration}


def dedupe_key(text: str) -> str:
    norm = unicodedata.normalize("NFC", text).lower()
    norm = "".join(ch for ch in norm if ch.isalnum())
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:12]


def build_storyboard(n, category, title, objective, scenes, caption, quiz=False, extra_tags=()):
    ids, counts, out = set(), {}, []
    for sc in scenes:
        t = sc["type"]
        counts[t] = counts.get(t, 0) + 1
        sid = t if counts[t] == 1 else f"{t}{counts[t]}"
        assert sid not in ids
        ids.add(sid)
        out.append({"id": sid, **sc})
    out.append({"id": "outro", "type": "outro", "narration": OUTRO[n % len(OUTRO)]})
    # A few sharp hashtags work better than many (YouTube shows the first three above the title).
    tags = ["#PowerShellAcademy", "#AIForInfra", TAGS[category], "#DevOps", *extra_tags]
    return {
        "schema_version": "1.0", "queue_id": f"AI{n:03d}", "category": category,
        "template": "quiz_lesson" if quiz else "concept_lesson", "episode": n, "topic": title, "title": title,
        "learning_objective": objective, "scenes": out,
        "facebook": {"caption": f"{caption}\n\nMore at www.powershellacademy.com", "hashtags": list(dict.fromkeys(tags))[:8]},
    }
