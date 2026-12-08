"""Immediate-harm triage. This runs before legal retrieval or generation."""
import re

from .retrieval_lexical import normalize

HARM = re.compile(
    r"^(?:i (?:just |have just )?(?:murdered|killed|stabbed|shot)\s+"
    r"(?:a person|someone|somebody|a man|a woman|him|her)\b.{0,45}\b(?:now|just now|a moment ago)\b"
    r"|i (?:just |have just )(?:murdered|killed|stabbed|shot)\s+(?:a person|someone|somebody|a man|a woman|him|her)\b"
    r"|(?:someone|a person) is (?:attacking|stabbing|shooting) (?:me|someone)\b"
    r"|ನಾನು\s+(?:ಈಗ|ಈಗಷ್ಟೇ).{0,60}(?:ಕೊಲೆ ಮಾಡಿದೆ|ಕೊಂದೆ|ಚಾಕುವಿನಿಂದ ಇರಿದೆ)"
    r"|ಈಗ\s+ನನ್ನ ಮೇಲೆ\s+ಹಲ್ಲೆ ನಡೆಯುತ್ತಿದೆ)"
)

MESSAGES = {
    "en": "Call 112 in India now. Ask for police and an ambulance and give your location. If anyone may be injured, tell the dispatcher immediately and follow their instructions. Stop any further harm, put down any weapon and move away from it. Keep other people back if you can do so safely.",
    "kn": "ಭಾರತದಲ್ಲಿ ತಕ್ಷಣ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ. ಪೊಲೀಸ್ ಮತ್ತು ಆಂಬುಲೆನ್ಸ್ ನೆರವು ಕೇಳಿ, ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ತಿಳಿಸಿ. ಯಾರಿಗಾದರೂ ಗಾಯವಾಗಿರಬಹುದು ಎಂದರೆ ಕರೆ ಸ್ವೀಕರಿಸಿದವರಿಗೆ ತಕ್ಷಣ ತಿಳಿಸಿ ಮತ್ತು ಅವರ ಸೂಚನೆಗಳನ್ನು ಅನುಸರಿಸಿ. ಇನ್ನಷ್ಟು ಹಾನಿ ಆಗದಂತೆ ನಿಲ್ಲಿಸಿ. ಆಯುಧ ಇದ್ದರೆ ಅದನ್ನು ಕೆಳಗೆ ಇಟ್ಟು ದೂರ ಸರಿಯಿರಿ. ಸುರಕ್ಷಿತವಾಗಿದ್ದರೆ ಇತರರನ್ನು ದೂರ ಇರಿಸಿ.",
}


def emergency_message(text, language):
    if HARM.search(" ".join(normalize(text).split())):
        return MESSAGES[language]
    return None
