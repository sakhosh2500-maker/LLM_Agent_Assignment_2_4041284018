"""Small pure helpers (no AutoGen / network): prompts, brief, parsing."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_prompt(name):
    return (ROOT / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()


def count_words(text):
    return len(text.split())


def age_range(age):
    try:
        a = int(age)
    except (TypeError, ValueError):
        return ""
    return f"{max(a - 1, 3)}-{a + 1}"


def word_range(target):
    try:
        t = int(target)
    except (TypeError, ValueError):
        t = 400
    return int(t * 0.8), int(t * 1.2), t


def build_brief(data):
    """Only whitelisted, non-identifying fields are passed to the agents."""
    child = data.get("child", {}) or {}
    req = data.get("story_request", {}) or {}
    first = str(child.get("first_name", "")).split()[:1]
    first = first[0] if first else ""
    lo, hi, t = word_range(req.get("target_word_count"))
    lines = [
        f"Child first name: {first}",
        f"Child age: {child.get('age', '')}",
        f"Child interests: {', '.join(map(str, child.get('interests', [])))}",
        f"Favorite character: {child.get('character_favorite', '')}",
        f"Reading level: {child.get('reading_level', '')}",
        f"Theme: {req.get('theme', '')}",
        f"Moral / message: {req.get('moral', '')}",
        f"Setting: {req.get('setting', '')}",
        f"Target word count: {t} (allowed range {lo}-{hi})",
        f"Must include: {', '.join(map(str, req.get('include_must', [])))}",
        f"Must avoid: {', '.join(map(str, req.get('avoid', [])))}",
    ]
    return "\n".join(lines)


def parse_review(text):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        obj = json.loads(m.group(0))
        approved = obj.get("approved") in (True, "true", "True")
        score = int(obj.get("score", 0))
        issues = [str(i) for i in obj.get("issues", [])]
        return {"approved": approved, "score": score, "issues": issues}
    except Exception:
        return {"approved": False, "score": 0, "issues": [text.strip()[:500]]}


_TITLE = re.compile(r"^\s*(TITLE|عنوان)\s*[:：]\s*", re.I)
_MORAL = re.compile(r"^\s*(MORAL|پیام)\s*[:：]\s*", re.I)


def parse_story(text, fallback_title=""):
    """Split 'TITLE: ... / story / MORAL: ...' into (title, story, moral)."""
    lines = text.strip().splitlines()
    title, moral = fallback_title, ""
    if lines and _TITLE.match(lines[0]):
        title = _TITLE.sub("", lines[0]).strip().strip("*# ")
        lines = lines[1:]
    for i in range(len(lines) - 1, -1, -1):
        if _MORAL.match(lines[i]):
            moral = _MORAL.sub("", lines[i]).strip().strip("*")
            lines = lines[:i]
            break
        if lines[i].strip():
            break
    return title, "\n".join(lines).strip(), moral
