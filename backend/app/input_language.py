"""Choose the answer language independently of the interface language."""
import re
import unicodedata


KANGLISH_HINTS = re.compile(
    r"\b(?:nanna|nanage|namm|nannannu|avaru|madidare|madli|madbeku|kottilla|bandilla|"
    r"hogide|kodthilla|agthilla|kelthidare|anuchheda|tiddupadi|vivarisi|samasye|"
    r"bedarike|kollu|sayisu|sambala|lancha|duddu|kelsa)\b",
    re.I,
)


def input_language(text, fallback):
    text = unicodedata.normalize("NFKC", text)
    kannada = len(re.findall(r"[\u0C80-\u0CFF]+", text))
    english = len(re.findall(r"[A-Za-z]+", text))
    if kannada and (not english or (kannada >= 2 and 2 * kannada >= english)):
        return "kn"
    if fallback == "kn" and KANGLISH_HINTS.search(text):
        return "kn"
    return "en" if english else fallback
