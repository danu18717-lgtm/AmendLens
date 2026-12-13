"""Explicit language-preference parsing, Kanglish detection, and Kannada-to-Roman transliteration."""
import re
import unicodedata

ROMANIZED_KANNADA_REQUEST = re.compile(
    r"\b(?:in\s+)?(?:roman(?:ized)?\s+kannada|kanglish|latin\s+script\s+kannada|kannada\s+in\s+(?:english|roman|latin)(?:\s+script)?)\b"
    r"|\b(?:roman\s+kannada|kanglish)\s+(?:please|alli)\b"
    r"|ಕಂಗ್ಲಿಷ್(?:‌| )?ನಲ್ಲಿ|ರೋಮನ್\s+ಲಿಪಿಯಲ್ಲಿ\s+ಕನ್ನಡ",
    re.I,
)
LANGUAGE_PREFERENCE = re.compile(
    r"\b(?:in|use|switch to|reply in|answer in|respond in|explain in)\s+(english|kannada)\b"
    r"|\b(english|kannada)\s+(?:please|version|alli)\b"
    r"|(?P<kn>ಕನ್ನಡದಲ್ಲಿ|kannada\s+alli)"
    r"|(?P<en>ಇಂಗ್ಲಿಷ್(?:‌| )?ನಲ್ಲಿ|english\s+alli)",
    re.I,
)

# High-confidence Kannada lexemes, inflected verbs, pronouns, and postpositions in Latin script.
# Ambiguous short strings overlapping common English tokens ('en', 'aa', 'ge') are handled separately.
STRONG_KANGLISH_WORDS = frozenset({
    "nanna", "nanage", "nannannu", "nanu", "namm", "nimma", "avaru", "avanu", "avalu",
    "obba", "obbanige", "yaru", "yaro", "yava", "yavuvu", "hege", "yaake", "yaavaga", "elli", "yelli",
    "mahileyarige", "magalige", "magu", "hudugi", "anna", "mane", "kasa", "dari", "sullu", "mosa",
    "vanchane", "jagala", "lancha", "duddu", "sambala", "kelsa", "kelasa", "saala", "maduve",
    "hakku", "hakkugalu", "niyama", "niyamagalu", "anuchheda", "anuchcheda", "tiddupadi",
    "samvidhana", "kanoonu", "samasye", "vivarisi", "vivarane", "helutte", "artha", "bedarike",
    "kolltini", "kollu", "sayistini", "sayisu", "pragna", "ayitu",
    "andre", "anta", "antha", "antare", "agide", "agilla", "agidya", "agi", "agtide", "agthilla",
    "agalla", "ideya", "ide", "idru", "ilde", "ildhe", "beku", "beda", "bekagide",
    "kottilla", "kottila", "kottidini", "kodtilla", "kodthilla", "kodalla", "kodtini",
    "bandilla", "barthilla", "hogbeku", "hogide", "hogthide",
    "kelthidare", "keltidare", "kelthare", "kelidare", "hakidare", "hakthare", "hakide",
    "tegithare", "tegdru", "togondru", "tagonde", "tagolthilla", "padeyodu", "maridare",
    "sigutta", "sikkilla", "biddidane", "hodidare", "hodeda", "hodede", "kaddidare",
    "helidare", "helade", "helilla", "helolla", "nodi", "hatra", "ginta", "kadime",
    "jaasti", "jasthi", "jasti", "bandide", "banditu", "bandiddare", "baralilla",
    "kodabeku", "kodabekaa", "kodalilla", "maadabahuda", "maadbeku",
    "jeevanansha", "jeevanaamsha", "bharanaposhane",
    "madi", "madu", "madli", "madbeku", "madbahuda", "madidare", "madidru", "madilla",
    "madtini", "madtidare", "madthidare", "madtare", "madthare", "madtilla", "madthilla", "madodu",
    "alli", "inda", "mele",
})
CONTEXTUAL_KANGLISH_TOKENS = frozenset({"ge", "en", "enu", "aa"})
ENGLISH_FUNCTION_CUE = frozenset({
    "the", "is", "are", "was", "were", "what", "which", "who", "whom", "when", "where", "why", "how",
    "can", "could", "should", "would", "will", "do", "does", "did", "have", "has", "had",
    "my", "your", "our", "their", "his", "her", "someone", "somebody", "they", "them",
    "if", "for", "from", "with", "without", "about", "under", "between", "against",
    "explain", "tell", "list", "show", "kill", "threat", "threatens", "threatening", "murdered", "killed",
})

_VOWELS = {
    "ಅ": "a", "ಆ": "aa", "ಇ": "i", "ಈ": "ee", "ಉ": "u", "ಊ": "oo", "ಋ": "ru",
    "ಎ": "e", "ಏ": "e", "ಐ": "ai", "ಒ": "o", "ಓ": "o", "ಔ": "au",
}
_MATRAS = {
    "ಾ": "aa", "ಿ": "i", "ೀ": "ee", "ು": "u", "ೂ": "oo", "ೃ": "ru",
    "ೆ": "e", "ೇ": "e", "ೈ": "ai", "ೊ": "o", "ೋ": "o", "ೌ": "au",
}
_CONSONANTS = {
    "ಕ": "k", "ಖ": "kh", "ಗ": "g", "ಘ": "gh", "ಙ": "ng",
    "ಚ": "ch", "ಛ": "chh", "ಜ": "j", "ಝ": "jh", "ಞ": "ny",
    "ಟ": "t", "ಠ": "th", "ಡ": "d", "ಢ": "dh", "ಣ": "n",
    "ತ": "t", "ಥ": "th", "ದ": "d", "ಧ": "dh", "ನ": "n",
    "ಪ": "p", "ಫ": "ph", "ಬ": "b", "ಭ": "bh", "ಮ": "m",
    "ಯ": "y", "ರ": "r", "ಱ": "r", "ಲ": "l", "ವ": "v",
    "ಶ": "sh", "ಷ": "sh", "ಸ": "s", "ಹ": "h", "ಳ": "l", "ೞ": "zh",
}
_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")
_LEGAL_GLOSS = (
    ("ಅನುಚ್ಛೇದ", "Anuchcheda"),
    ("ತಿದ್ದುಪಡಿ", "Tiddupadi"),
    ("ಸಂವಿಧಾನ", "Samvidhana"),
    ("ಮೂಲಭೂತ", "Moolabhoota"),
    ("ಹಕ್ಕುಗಳು", "hakkugalu"),
    ("ಹಕ್ಕು", "hakku"),
    ("ಕರ್ತವ್ಯಗಳು", "kartavyagalu"),
    ("ಶಾಸನ", "shasana"),
    ("ಕಾಯ್ದೆ", "kayde"),
    ("ಸೆಕ್ಷನ್", "Section"),
    ("ಕಲಂ", "Kalam"),
)


def language_preference(text: str) -> tuple[str | None, str | None]:
    """Return (backend_language, response_script) from an explicit user instruction."""
    normalized = unicodedata.normalize("NFKC", text)
    if ROMANIZED_KANNADA_REQUEST.search(normalized):
        return "kn", "kn-Latn"
    match = LANGUAGE_PREFERENCE.search(normalized)
    if not match:
        return None, None
    lang = "kn" if match.group("kn") or "kannada" in match.group(0).casefold() else "en"
    return lang, lang


def strip_language_preference(text: str) -> str:
    cleaned = ROMANIZED_KANNADA_REQUEST.sub("", text)
    return LANGUAGE_PREFERENCE.sub("", cleaned).strip(" ,.!?")


def is_kanglish(text: str, fallback: str = "en") -> bool:
    """Detect Romanized Kannada (Kanglish) while avoiding false flips on English or EN-dominant code-mix."""
    words = [w.casefold() for w in re.findall(r"[A-Za-z]+", unicodedata.normalize("NFKC", text))]
    if not words:
        return False
    strong = sum(1 for w in words if w in STRONG_KANGLISH_WORDS)
    contextual = sum(1 for w in words if w in CONTEXTUAL_KANGLISH_TOKENS)
    if re.search(r"(?:^|\s)[a-z]+\s+aa[?.!\s]*$", text):
        strong += 1
    en_cues = sum(1 for w in words if w in ENGLISH_FUNCTION_CUE)
    kn_score = strong + contextual
    if not strong and not (fallback == "kn" and contextual and en_cues == 0):
        return False
    # If the user sent English-dominant mixed phrasing under EN mode (e.g. "Someone ... kill ... threat"), stay EN.
    if fallback == "en" and en_cues >= 2 and strong <= 4 and kn_score < len(words) * 0.65:
        return False
    if strong >= 2:
        return True
    if strong == 1:
        return len(words) <= 6 or contextual >= 1 or fallback == "kn" or en_cues == 0
    return False


def kannada_to_roman(text: str) -> str:
    """Deterministically transliterate Kannada script text into readable Romanized Kannada."""
    if not text or not re.search(r"[\u0C80-\u0CFF]", text):
        return text
    working = text.translate(_DIGITS)
    for src, dst in _LEGAL_GLOSS:
        working = working.replace(src, dst)
    out: list[str] = []
    i = 0
    n = len(working)
    while i < n:
        ch = working[i]
        if ch in _VOWELS:
            out.append(_VOWELS[ch])
            i += 1
            continue
        if ch in _CONSONANTS:
            base = _CONSONANTS[ch]
            nxt = working[i + 1] if i + 1 < n else ""
            if nxt == "್":  # Virama suppresses inherent 'a'
                out.append(base)
                i += 2
                # Skip ZWJ/ZWNJ joiners immediately after virama
                while i < n and working[i] in "\u200c\u200d":
                    i += 1
            elif nxt in _MATRAS:
                out.append(base + _MATRAS[nxt])
                i += 2
            else:
                out.append(base + "a")
                i += 1
            continue
        if ch == "ಂ":
            out.append("m")
        elif ch == "ಃ":
            out.append("h")
        elif ch in "\u200c\u200d":
            pass
        else:
            out.append(ch)
        i += 1
    result = "".join(out)
    # Smooth final trailing inherent 'a' only after clean whitespace boundaries is kept readable as-is; clean spacing.
    return re.sub(r" +", " ", result)
