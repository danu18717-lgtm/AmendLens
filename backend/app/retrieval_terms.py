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
    (r"\b(?:fundamental|constitutional)\s+duties\b|\bduties\s+(?:of|as)\s+(?:an?\s+)?(?:indian|citizens?)\b|\bduties\s+the\s+constitution\b|\bresponsibilit(?:y|ies)\b.{0,30}\b(?:constitution|citizens?)\b|ಮೂಲ\s*ಭೂತ\s+ಕರ್ತವ್ಯ\w*", "fundamental duties"),
    (r"ವೈಯಕ್ತಿಕ\s+ಸ್ವಾತಂತ್ರ್ಯ|ವ್ಯಕ್ತಿಗತ\s+ಸ್ವಾತಂತ್ರ್ಯ", "personal liberty"),
    (r"ಆಸ್ತಿಯ\s+ಹಕ್ಕ[ುಿ]", "right to property"),
    (r"ವಾಕ್\s*ಸ್ವಾತಂತ್ರ್ಯ|ಅಭಿವ್ಯಕ್ತಿ\s+ಸ್ವಾತಂತ್ರ್ಯ", "freedom of speech and expression"),
    (r"ಗೌಪ್ಯತೆಯ\s+ಹಕ್ಕ[ುಿ]|ಖಾಸಗಿತನ", "right to privacy life personal liberty"),
    (r"ರಿಟ್\s*(?:ಅರ್ಜಿ)?|\bwrit\s+petition\b", "constitutional remedies supreme court high court"),
    (r"ಬಂಧನ|ಅರೆಸ್ಟ್|\b(?:arrest(?:ed)?\s+without\s+(?:warrant|reason|grounds))\b", "arrest grounds custody magistrate"),
    (r"ಸಮಾನತೆ|ತಾರತಮ್ಯ|\bdiscriminat(?:ion|ed)\b", "equality discrimination religion race caste sex"),
    (r"ಮೀಸಲಾತಿ|\breservation\b", "backward class scheduled castes employment education"),
    (r"ಕಾನೂನು\s*(?:ನೆರವು|ಸೇವೆ|ಸಹಾಯ)|\blegal\s+aid\b", "equal justice free legal aid"),
    (r"ಗ್ರಾಹಕ\s*(?:ದೂರು|ಆಯೋಗ|ನ್ಯಾಯಾಲಯ)|ಹಣ\s*ವಾಪಸ್|ಮರುಪಾವತಿ", "consumer complaint district commission refund defect"),
    (r"ಸಂಬಳ|ವೇತನ", "payment of wages salary employer"),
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