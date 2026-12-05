import json
from pathlib import Path

from rapidfuzz import fuzz, process

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "first_aid.jsonl"

FALLBACK_QUESTIONS = [
    "Nifanye nini mtu anapozimia?",
    "Nifanye nini mara moja baada ya kuungua na maji moto?",
    "Damu inapotoka sana nifanye nini?",
    "Mtoto amekunywa dawa ya kuua wadudu, nifanye nini?",
    "Nifanye nini ikiwa moto unawaka jikoni?",
    "Nifanye nini ikiwa mkono umevunjika?",
]

_CACHE = None


def _normalise(text):
    return " ".join((text or "").casefold().split())


def load_questions():
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    questions = []
    try:
        with DATA_PATH.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                question = str(row.get("instruction", "")).strip()
                if question:
                    questions.append(question)
    except (OSError, ValueError):
        questions = list(FALLBACK_QUESTIONS)
    _CACHE = questions or list(FALLBACK_QUESTIONS)
    return _CACHE


def find_best_match(question, threshold=80):
    if not question or not str(question).strip():
        return None
    question = str(question).strip()
    questions = load_questions()
    result = process.extractOne(question, questions, scorer=fuzz.WRatio)
    if not result:
        return None
    matched, score, _ = result
    if score < threshold:
        return None
    if _normalise(matched) == _normalise(question):
        return None
    return matched, score
