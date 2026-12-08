"""Auditable query-only terminology. Labels here never become displayed source text."""
import re

# English search phrases correspond to headings or language in the verified edition.
# Kannada variants are authored search aids pending independent Kannada review.
# Neither archive is modified and no rule encodes an Article or amendment number.
RULES = (
    (r"ಶಿಕ್ಷಣದ\s+ಹಕ್ಕ(?:ು|ನ್ನು|ಿನ|ಿಗೆ)|ವಿದ್ಯಾಭ್ಯಾಸದ\s+ಹಕ್ಕ(?:ು|ನ್ನು)|\bright\s+to\s+educat(?:ion|on)\b",
     "right to education"),
    (r"ಮಹಿಳಾ\s+ಮೀಸಲಾತಿ|ಮಹಿಳೆಯರ(?:ಿಗೆ|\s+)?\s+ಮೀಸಲಾತಿ|women[’']s\s+reservation|reservation\s+for\s+women",
     "reservation of seats for women"),
    (r"ಲೋಕ\s*ಸಭೆ|\blok\s+sabha\b", "house of the people"),
    (r"ಮೂಲ\s*ಭೂತ\s+ಹಕ್ಕು", "fundamental rights"),
    (r"ವೈಯಕ್ತಿಕ\s+ಸ್ವಾತಂತ್ರ್ಯ|ವ್ಯಕ್ತಿಗತ\s+ಸ್ವಾತಂತ್ರ್ಯ", "personal liberty"),
    (r"ಆಸ್ತಿಯ\s+ಹಕ್ಕ[ುಿ]", "right to property"),
)
COMPILED = tuple((re.compile(pattern), phrase) for pattern, phrase in RULES)

# Compound anchors stop the shared reservation phrase from conflating the Lok Sabha
# with State Assemblies. The verified headings determine provision identity.
HEADING_CONCEPTS = (
    ("right to education",),
    ("reservation of seats for women", "house of the people"),
)


def terminology(text):
    return list(dict.fromkeys(phrase for pattern, phrase in COMPILED if pattern.search(text)))


def heading_anchors(expansions):
    available = set(expansions)
    return [concept for concept in HEADING_CONCEPTS if available.issuperset(concept)]


def semantic_reformulation(text, expansions):
    if expansions and re.search(r"[\u0c80-\u0cff]", text):
        return " ".join(expansions)
    return None