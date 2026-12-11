"""Choose the answer language independently of the interface language."""
import re
import unicodedata

from .kanglish import is_kanglish, language_preference


def input_language(text, fallback):
    preferred_lang, _ = language_preference(text)
    if preferred_lang is not None:
        return preferred_lang
    text = unicodedata.normalize("NFKC", text)
    kannada = len(re.findall(r"[\u0C80-\u0CFF]+", text))
    english = len(re.findall(r"[A-Za-z]+", text))
    if kannada and (not english or (kannada >= 2 and 2 * kannada >= english)):
        return "kn"
    if is_kanglish(text, fallback):
        return "kn"
    return "en" if english else fallback


def response_script_for(text, language, history=()):
    """Resolve display script ('en', 'kn', or 'kn-Latn') honoring explicit preferences."""
    _, explicit_script = language_preference(text)
    if explicit_script is not None:
        return explicit_script
    if language == "kn" and history:
        for entry in reversed(history):
            content = entry["content"] if isinstance(entry, dict) else entry
            _, prior_script = language_preference(content)
            if prior_script == "kn-Latn":
                return "kn-Latn"
            if prior_script is not None:
                break
    return "kn" if language == "kn" else "en"
