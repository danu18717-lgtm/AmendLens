"""Auditable query-only terminology. Labels here never become displayed source text."""
import re

from .kanglish import is_kanglish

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
    (r"ಗ್ರಾಹಕ\s*(?:ದೂರು|ಆಯೋಗ|ನ್ಯಾಯಾಲಯ)|ಹಣ\s*ವಾಪಸ್|ಮರುಪಾವತಿ|ಇ-?ಕಾಮರ್ಸ್|ಆನ್‌?ಲೈನ್\s*(?:ಆರ್ಡರ್|ಶಾಪಿಂಗ್|ಮಾರಾಟಗಾರ)",
     "consumer complaint district commission refund defect e-commerce marketplace seller grievance"),
    (r"ಸಂಬಳ|ವೇತನ", "payment of wages salary employer"),
    (r"\b(?:sambala|vetana|payslips?|wage slips?)\b|ವೇತನ\s*ಚೀಟಿ",
     "payment of wages salary employer wage slips"),
    (r"ಜೀವನಾಂಶ|ಭರಣಪೋಷಣೆ|\b(?:jeevanansha|jeevanaamsha|bharana\s?poshane)\b",
     "maintenance wives children parents"),
    (r"ಚಿಟ್\s*ಫಂಡ್|ಚೀಟಿ ಹಣ", "chit business disputes registrar foreman subscriber"),
    (r"ಶಬ್ದ\s*ಮಾಲಿನ್ಯ|ಧ್ವನಿ\s*ಮಾಲಿನ್ಯ|ಧ್ವನಿವರ್ಧಕ|\bsound\s+(?:jasthi|jaasti|jasti)\b",
     "noise pollution loudspeaker ambient standards complaints authority"),
    (r"(?:ಟ್ರಾಫಿಕ್|ಸಂಚಾರ).{0,20}(?:ಚಲನ್|ಚಲಾನ್|ದಂಡ)|\btraffic\s+danda\b",
     "traffic challan issuance contest payment"),
    (r"ಕನಿಷ್ಠ\s*ವೇತನ|ಓವರ್‌?ಟೈಮ್|ಹೆಚ್ಚುವರಿ\s*ಕೆಲಸ|ಮ್ಯಾಟರ್ನಿಟಿ|ಹೆರಿಗೆ\s*ರಜೆ|ಪಿಎಫ್|ಇಪಿಎಫ್|ಪ್ರಾವಿಡೆಂಟ್",
     "minimum wages overtime maternity benefit social security contributions"),
    (r"ಕೆಲಸದ\s*ಸ್ಥಳ.{0,30}ಕಿರುಕುಳ|ಲೈಂಗಿಕ\s*ಕಿರುಕುಳ|\bposh\b",
     "sexual harassment workplace internal complaints committee"),
    (r"ಕೌಟುಂಬಿಕ\s*ಹಿಂಸೆ|ಗಂಡನ?\s*ಮನೆ|ವರದಕ್ಷಿಣೆ|ಬಾಲ್ಯ\s*ವಿವಾಹ|ಬಲವಂತದ\s*ಮದುವೆ|ವಿಚ್ಛೇದನ",
     "domestic violence dowry prohibition child marriage divorce mutual consent"),
    (r"ಬಾಡಿಗೆ|ಮನೆ\s*ಮಾಲೀಕ|ತೆರವು|ಮ್ಯುಟೇಶನ್|ಪಹಣಿ|ಆಸ್ತಿ\s*ಹಂಚಿಕೆ|ವಾರಸುದಾರಿಕೆ|ಮಗಳು.{0,20}ಆಸ್ತಿ|ನಕಲಿ\s*ದಾಖಲೆ",
     "lease rent eviction coparcenary succession registration mutation land revenue boundaries"),
    (r"ನಕಲಿ\s*(?:ಖಾತೆ|ಪ್ರೊಫೈಲ್)|ಖಾಸಗಿ\s*ಫೋಟೋ|ಬ್ಲ್ಯಾಕ್‌?ಮೇಲ್|ಸುಲಿಗೆ|ಕಳ್ಳತನ",
     "identity theft privacy extortion theft criminal intimidation"),
    (r"(?:ಖಾತೆ|ಇಮೇಲ್|ಮಿಂಚಂಚೆ|ಪ್ರೊಫೈಲ್).{0,35}(?:ಹ್ಯಾಕ್|ಅನಧಿಕೃತ ಪ್ರವೇಶ)"
     r"|\b(?:account|email|khate|khaate)\b.{0,25}\b(?:hack|hyak)\s+(?:agide|madidare|madtiddare)\b",
     "unauthorised access computer related offences"),
    (r"ರ‍್ಯಾಗಿಂಗ್|ರ್ಯಾಗಿಂಗ್|ಮೂಲ\s*(?:ಪ್ರಮಾಣಪತ್ರ|ದಾಖಲೆ)|ಶಾಲೆ\s*ಪ್ರವೇಶ",
     "ragging free compulsory education capitation certificate retention refund"),
    (r"ತ್ಯಾಜ್ಯ|ಮಾಲಿನ್ಯ|ಕಾರ್ಖಾನೆ\s*ಹೊಗೆ|ನದಿ|ಹಳ್ಳ",
     "environmental pollutants stream water air pollution nuisance green tribunal"),
    (r"ಸಿಬಿಲ್|ಕ್ರೆಡಿಟ್\s*ವರದಿ|ಯುಪಿಐ|ಚೆಕ್\s*ಬೌನ್ಸ್|ಬ್ಯಾಂಕ್\s*(?:ಶುಲ್ಕ|ವಂಚನೆ|ಹಣ|ದೂರು)|ಅನಧಿಕೃತ\s*ವಹಿವಾಟು|ಓಂಬುಡ್ಸ್‌?ಮನ್",
     "credit information dispute electronic funds dishonour cheque banking reserve bank ombudsman compensation zero liability auto-reversal"),
    (r"ವಿಮೆ|ಅಪಘಾತ\s*ಪರಿಹಾರ|ಮೋಟಾರು\s*ವಾಹನ",
     "motor vehicles insurance compensation claims tribunal"),
    (r"ಮಾಹಿತಿ\s*ಹಕ್ಕು|ಪಡಿತರ|ಪಿಂಚಣಿ|ಲೋಕಾಯುಕ್ತ|ಲಂಚ",
     "right to information disposal appeal lokayukta lokpal public servant"),
    (r"ಲೋಕ\s*ಅದಾಲತ್|ರಾಜಿ\s*ಸಂಧಾನ",
     "lok adalat award settlement disputes outside court"),
    (r"ದಾರಿ\s*ತಡೆ|ಗಡಿ\s*ವಿವಾದ|ನೆರೆಹೊರೆ",
     "easement prescription perpetual injunction boundary civil suit"),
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
    if expansions and (re.search(r"[\u0c80-\u0cff]", text) or is_kanglish(text)):
        return " ".join(expansions)
    return None
