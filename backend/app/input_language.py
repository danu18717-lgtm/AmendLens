"""Choose the answer language independently of the interface language."""
import re
import unicodedata


def input_language(text, fallback):
    text = unicodedata.normalize("NFKC", text)
    kannada = len(re.findall(r"[\u0C80-\u0CFF]+", text))
    english = len(re.findall(r"[A-Za-z]+", text))
    if kannada and (not english or (kannada >= 2 and 2 * kannada >= english)):
        return "kn"
    return "en" if english else fallback
