"""Versioned labels and bounded, awareness-only query normalization."""
import json
import re

from .database import DATA
from .retrieval_lexical import normalize

TERMINOLOGY = json.loads((DATA / "metadata" / "bilingual-terminology-v1.json").read_text(encoding="utf-8"))
ALIASES = TERMINOLOGY["aliases"]
WORD = r"\w\u0c80-\u0cff"
ALIAS = re.compile(rf"(?<![{WORD}])(?:{'|'.join(map(re.escape, sorted(ALIASES, key=len, reverse=True)))})(?![{WORD}])")
ROMAN_ANCHOR = re.compile(r"\b(?:articles?|amendment|anuchh?cheda|anuchheda|tiddupadi|samvidhana)\b")
ROMAN_FILLER = re.compile(r"\b(?:vivarisi|vivarane kodi|enu helutte|artha enu)\b")
AMENDMENT_VARIANT = re.compile(r"(?<!\d)(\d+)\s*(?:(?:ನೇ|ne)\s*)?(?:ಸಂವಿಧಾನ\s+)?ತಿದ್ದುಪಡಿ")


def label(key, language):
    return TERMINOLOGY["labels"][key][language]


def normalized_request(request):
    """Keep response language explicit and preserve every unrecognized word."""
    text = " ".join(normalize(request.text).split())
    anchored = bool(ROMAN_ANCHOR.search(text) or re.search(r"[\u0c80-\u0cff]", text))

    def replace(match):
        spelling = match[0]
        if request.language == "en" and not anchored and ROMAN_FILLER.fullmatch(spelling):
            return spelling
        return ALIASES[spelling]

    rewritten = AMENDMENT_VARIANT.sub(r"\1ನೇ ತಿದ್ದುಪಡಿ", ALIAS.sub(replace, text))
    if rewritten == text or len(rewritten) > 4000:
        return request
    return request.model_copy(update={"text": rewritten})
