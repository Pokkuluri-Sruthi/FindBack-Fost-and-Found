import re
from difflib import SequenceMatcher

def words(text: str):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))

def similarity(a: str, b: str) -> float:
    wa, wb = words(a), words(b)
    jaccard = len(wa & wb) / max(1, len(wa | wb))
    sequence = SequenceMatcher(None, (a or "").lower(), (b or "").lower()).ratio()
    return 0.65 * jaccard + 0.35 * sequence

def score(lost, found):
    text_score = similarity(lost.title + " " + lost.description, found.title + " " + found.description)
    category_score = 1.0 if lost.category.lower() == found.category.lower() else 0.0
    location_score = similarity(lost.location, found.location)
    return round(100 * (0.55 * text_score + 0.25 * category_score + 0.20 * location_score), 1)
