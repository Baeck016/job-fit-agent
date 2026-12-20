"""Turn job ad text into structured requirements, using the skills dictionary in data/skills.json.

No LLM needed: it matches skill names and aliases, and treats a skill as nice-to-have when the
sentence it appears in says "nice to have", "a plus", "advantage", "preferred" or "bonus".
"""
import html
import json
import os
import re
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent.parent / "data"))

NICE_MARKERS = re.compile(r"nice[- ]to[- ]have|\ba plus\b|\bplus\b|advantage|preferred|bonus|desirable|ideally", re.I)
LANGUAGES = ["English", "Cantonese", "Mandarin", "Putonghua", "Chinese", "Korean", "Japanese"]
LANGUAGE_ALIASES = {"Putonghua": "Mandarin"}
FRESH_GRAD = re.compile(r"fresh grad|new grad|recent grad|graduates? (are |is )?(welcome|considered)|no experience required", re.I)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:-|–|to)?\s*(?:\d{1,2}\s*)?\+?\s*years?", re.I)


def load_skills(path: Path = DATA_DIR / "skills.json") -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def clean(text: str) -> str:
    """Strip HTML tags and entities, keep line breaks so sentences stay separate."""
    text = re.sub(r"<\s*(br|/p|/li|/div|/h\d)\s*/?>", "\n", text or "", flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(text)


def sentences(text: str) -> list[str]:
    parts = re.split(r"[\n\r]+|(?<=[.;!?])\s+|•", clean(text))
    return [p.strip() for p in parts if p.strip()]


def _pattern(term: str) -> re.Pattern:
    # Word boundaries that also work for terms like "CI/CD", "C++" and "Node.js".
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", re.I)


def extract(text: str, skills: list[dict]) -> dict:
    """Return mustHave, niceToHave, languagesRequired and minYears found in the ad text."""
    patterns = [(s["_id"], [_pattern(t) for t in {s["_id"], *s.get("aliases", [])}]) for s in skills]
    must, nice, languages = [], [], []
    min_years = None

    for line in sentences(text):
        is_nice = bool(NICE_MARKERS.search(line))
        for name, pats in patterns:
            if any(p.search(line) for p in pats):
                if is_nice:
                    if name not in must and name not in nice:
                        nice.append(name)
                elif name not in must:
                    must.append(name)
                    if name in nice:
                        nice.remove(name)
        if not is_nice:
            for lang in LANGUAGES:
                if _pattern(lang).search(line) and re.search(r"fluen|proficien|native|required|must|command", line, re.I):
                    lang = LANGUAGE_ALIASES.get(lang, lang)
                    if lang not in languages:
                        languages.append(lang)
        if re.search(r"experience", line, re.I):
            for m in YEARS.finditer(line):
                years = int(m.group(1))
                min_years = years if min_years is None else min(min_years, years)

    if FRESH_GRAD.search(clean(text)):
        min_years = 0
    return {"mustHave": must, "niceToHave": nice, "languagesRequired": languages,
            "minYears": min_years or 0}
