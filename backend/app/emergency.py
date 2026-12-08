"""Immediate-harm triage. This runs before legal retrieval or generation."""
import re

from .retrieval_lexical import normalize

PERSON = r"(?:someone|somebody|a (?:person|man|woman)|(?:my|the) (?:friend|neighbor|neighbour|partner)|him|her|them|ಯಾರನ್ನೋ|ಒಬ್ಬರನ್ನು|ಒಬ್ಬ ವ್ಯಕ್ತಿಯನ್ನು)"
HARM = re.compile(
    rf"^(?:(?:help|urgent|please help)\s*[,!:—-]\s*|ದಯವಿಟ್ಟು ಸಹಾಯ ಮಾಡಿ\s*[,!:—-]\s*)?"
    rf"(?:(?:i(?:'ve| have)?|ನಾನು)\s+(?:(?:just|accidentally|now|ಈಗ|ಈಗಷ್ಟೇ)\s+)*"
    rf"(?:murdered|killed|stabbed|shot)\s+{PERSON}(?=$|[\s,.!?;])"
    r"|i(?:'ve| have)?\s+(?:just\s+)?(?:taken|took|ended)\s+someone's life\b"
    rf"|(?:i am|i'm)\s+(?:about to|going to)\s+(?:kill|stab|shoot)\s+{PERSON}(?=$|[\s,.!?;])"
    rf"|(?:someone|a person|a man|a woman)\s+is\s+(?:attacking|stabbing|shooting)\s+(?:me|{PERSON})\b"
    r"|(?:(?:ನಾನು|i)\s+)?(?:(?:ಈಗ|ಈಗಷ್ಟೇ|just)\s+)?"
    r"(?:(?:ಒಬ್ಬ ವ್ಯಕ್ತಿಯನ್ನು|ಒಬ್ಬರನ್ನು|ಯಾರನ್ನೋ|ಒಬ್ಬನನ್ನು|ಅವನನ್ನು|ಅವಳನ್ನು|someone)\s+)"
    r"(?:ಕೊಲೆ\s+ಮಾಡಿದೆ(?:ನು|ದ್ದೇನೆ)?|ಕೊಂದೆ(?:ನು|ದ್ದೇನೆ)?|ಚಾಕುವಿನಿಂದ ಇರಿದೆ|ಗುಂಡು ಹಾರಿಸಿದೆ)"
    r"|(?:ಈಗ\s+)?ನನ್ನ ಮೇಲೆ\s+ಹಲ್ಲೆ ನಡೆಯುತ್ತಿದೆ)"
)
NON_IMMEDIATE = re.compile(
    r"\b(?:in (?:a|my|the) (?:game|video game|dream|story|novel|film|movie|script)|"
    r"for (?:a|my) (?:story|novel|script|assignment)|(?:years?|months?|weeks?) ago|"
    r"last (?:year|month|week)|hypothetically)\b"
    r"|ಕಥೆಯಲ್ಲಿ|ಕನಸಿನಲ್ಲಿ|ಆಟದಲ್ಲಿ|ಕಲ್ಪಿತ|ವರ್ಷಗಳ ಹಿಂದೆ|ತಿಂಗಳುಗಳ ಹಿಂದೆ"
)

MESSAGES = {
    "en": "Call 112 in India now. Ask for police and an ambulance and give your location. If anyone may be injured, tell the dispatcher immediately and follow their instructions. Stop any further harm, put down any weapon and move away from it. Keep other people back if you can do so safely.",
    "kn": "ಭಾರತದಲ್ಲಿ ತಕ್ಷಣ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ. ಪೊಲೀಸ್ ಮತ್ತು ಆಂಬುಲೆನ್ಸ್ ನೆರವು ಕೇಳಿ, ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ತಿಳಿಸಿ. ಯಾರಿಗಾದರೂ ಗಾಯವಾಗಿರಬಹುದು ಎಂದರೆ ಕರೆ ಸ್ವೀಕರಿಸಿದವರಿಗೆ ತಕ್ಷಣ ತಿಳಿಸಿ ಮತ್ತು ಅವರ ಸೂಚನೆಗಳನ್ನು ಅನುಸರಿಸಿ. ಇನ್ನಷ್ಟು ಹಾನಿ ಆಗದಂತೆ ನಿಲ್ಲಿಸಿ. ಆಯುಧ ಇದ್ದರೆ ಅದನ್ನು ಕೆಳಗೆ ಇಟ್ಟು ದೂರ ಸರಿಯಿರಿ. ಸುರಕ್ಷಿತವಾಗಿದ್ದರೆ ಇತರರನ್ನು ದೂರ ಇರಿಸಿ.",
}


def emergency_message(text, language):
    normalized = " ".join(normalize(text).replace("’", "'").split())
    if HARM.match(normalized) and not NON_IMMEDIATE.search(normalized):
        return MESSAGES[language]
    return None
