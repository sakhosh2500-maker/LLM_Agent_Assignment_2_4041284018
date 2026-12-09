"""Author -> Editor -> (Author revisions, max 2) -> Storyteller -> Editor final check.

The coordination logic (order of calls, passing texts, round limit, stop rule)
is explicit Python code; each role is an independent AutoGen AgentChat
AssistantAgent with its own name and system message.
"""
import asyncio
import sys
from pathlib import Path

from agent_roles import create_author, create_editor, create_storyteller
from llm import make_model_client
from utils import (age_range, build_brief, count_words, parse_review,
                   parse_story, word_range)

MAX_REVISIONS = 2  # at most two rewrite rounds for the Author
LOG_DIR = Path("logs")


class RunLog:
    def __init__(self, story_id):
        LOG_DIR.mkdir(exist_ok=True)
        self.path = LOG_DIR / f"{story_id}.log"
        self.path.write_text("", encoding="utf-8")

    def write(self, title, text=""):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(f"\n===== {title} =====\n{text}\n")
        print(f"[{title}]", file=sys.stderr)


async def ask(agent, text, log, label, retries=3):
    log.write(f"{label}: INPUT TO {agent.name}", text)
    for attempt in range(retries):
        try:
            result = await agent.run(task=text)
            reply = str(result.messages[-1].content).strip()
            break
        except Exception:
            if attempt == retries - 1:
                raise
            await asyncio.sleep(2 * (attempt + 1))
    log.write(f"{label}: OUTPUT OF {agent.name}", reply)
    return reply


def review_prompt(brief, story_text, lo, hi, target):
    n = count_words(parse_story(story_text)[1])
    return (f"BRIEF:\n{brief}\n\nALLOWED WORD COUNT: {lo}-{hi} (target {target}). "
            f"ACTUAL WORD COUNT: {n}\n\nSTORY DRAFT:\n{story_text}\n\n"
            "Review it and answer with the JSON only.")


def revise_prompt(issues, n, lo, hi):
    items = "\n".join(f"- {i}" for i in issues) or "- improve overall quality"
    return (f"The editor reviewed your draft and asks for changes.\n"
            f"EDITOR FEEDBACK:\n{items}\n\n"
            f"Current word count: {n}. Allowed: {lo}-{hi}.\n"
            "Rewrite the COMPLETE story, fixing every issue. "
            "Use the required output format only.")


def tell_prompt(brief, approved_text, lo, hi):
    return (f"BRIEF:\n{brief}\n\nAPPROVED STORY:\n{approved_text}\n\n"
            f"Rewrite it as a warm read-aloud narration. Keep every event, character, "
            f"the message and the ending. Allowed length: {lo}-{hi} words. "
            "Use the required output format only.")


def final_check_prompt(brief, approved_text, told_text, lo, hi):
    n = count_words(parse_story(told_text)[1])
    return (f"FINAL CHECK.\nBRIEF:\n{brief}\n\nALLOWED WORD COUNT: {lo}-{hi}. "
            f"ACTUAL WORD COUNT OF READ-ALOUD VERSION: {n}\n\n"
            f"APPROVED STORY:\n{approved_text}\n\nREAD-ALOUD VERSION:\n{told_text}\n\n"
            "Answer with the JSON only.")


async def generate_story(data):
    story_id = str(data.get("story_id", "story"))
    child = data.get("child", {}) or {}
    req = data.get("story_request", {}) or {}
    brief = build_brief(data)
    lo, hi, target = word_range(req.get("target_word_count"))
    log = RunLog(story_id)
    log.write("BRIEF", brief)

    creative = make_model_client(temperature=0.9, max_tokens=3500)
    strict = make_model_client(temperature=0.2, max_tokens=900)
    try:
        author = create_author(creative)
        editor = create_editor(strict)
        storyteller = create_storyteller(creative)

        # 1) Author writes the first draft
        draft = await ask(author, f"Write the story for this brief.\n\n{brief}", log, "DRAFT 1")

        # 2) Editor reviews; Author revises (at most MAX_REVISIONS times)
        versions = []
        for attempt in range(MAX_REVISIONS + 1):
            raw = await ask(editor, review_prompt(brief, draft, lo, hi, target),
                            log, f"REVIEW {attempt + 1}")
            review = parse_review(raw)
            versions.append((draft, review))
            log.write(f"REVIEW {attempt + 1} PARSED", str(review))
            if review["approved"]:
                break
            if attempt < MAX_REVISIONS:
                n = count_words(parse_story(draft)[1])
                draft = await ask(author, revise_prompt(review["issues"], n, lo, hi),
                                  log, f"REVISION {attempt + 1}")

        # 3) Pick the approved version, otherwise the best-scored one
        approved = [v for v in versions if v[1]["approved"]]
        best = approved[-1] if approved else max(versions, key=lambda v: v[1]["score"])
        best_text = best[0]
        log.write("SELECTED VERSION", f"approved={best[1]['approved']} score={best[1]['score']}")

        # 4) Storyteller makes the read-aloud version
        told = await ask(storyteller, tell_prompt(brief, best_text, lo, hi), log, "TELLING")

        # 5) Editor checks the Storyteller version once more (one fix attempt)
        final_text = told
        raw = await ask(editor, final_check_prompt(brief, best_text, told, lo, hi),
                        log, "FINAL CHECK 1")
        check = parse_review(raw)
        if not check["approved"]:
            fix = (f"The editor found problems in your read-aloud version:\n"
                   + "\n".join(f"- {i}" for i in check["issues"])
                   + "\nFix them without changing the approved plot. "
                     "Use the required output format only.")
            told2 = await ask(storyteller, fix, log, "TELLING FIX")
            raw = await ask(editor, final_check_prompt(brief, best_text, told2, lo, hi),
                            log, "FINAL CHECK 2")
            check = parse_review(raw)
            final_text = told2 if check["approved"] else best_text
            log.write("FINAL DECISION", "storyteller version " +
                      ("accepted" if check["approved"] else "rejected -> using approved author version"))
    finally:
        await creative.close()
        await strict.close()

    name = str(child.get("first_name", "")).split()
    fallback_title = f"داستان {name[0]}" if name else "یک داستان زیبا"
    title, story, moral = parse_story(final_text, fallback_title)
    if not moral:
        moral = str(req.get("moral", ""))
    return {
        "story_id": story_id,
        "title": title,
        "story": story,
        "moral": moral,
        "age_range": age_range(child.get("age")),
    }
