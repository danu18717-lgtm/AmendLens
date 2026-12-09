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
THREAT_OR_DANGER = re.compile(
    r"\b(?:someone|somebody|a (?:person|man|woman)|he|she|they|my \w+|the \w+)\s+"
    r"(?:(?:is|are|was|were)\s+)?(?:threatening|trying|going|about|wanting|wants)\s+to\s+"
    r"(?:kill|murder|stab|shoot|attack|harm)\s+(?:me|us|my \w+)\b"
    r"|\b(?:threaten(?:s|ed|ing)?|tried|trying)\s+to\s+(?:kill|murder|stab|shoot)\s+(?:me|us|my \w+)\b"
    r"|\b(?:someone|somebody|a (?:person|man|woman)|he|she|they)\s+(?:is|are)\s+"
    r"(?:attacking|stabbing|shooting|chasing)\s+(?:me|us)\b"
    r"|\b(?:my life is in danger|i am in immediate danger)\b"
    r"|(?:ನನ್ನನ್ನು|ನಮ್ಮನ್ನು|ನನಗೆ).{0,50}(?:ಕೊಲ್ಲು|ಸಾಯಿಸು|ಕೊಲೆ ಮಾಡು|ಹತ್ಯೆ ಮಾಡು|ಇರಿಯು|ಗುಂಡು ಹಾರಿಸು)"
    r"|(?:ಕೊಲ್ಲುತ್ತೇನೆ|ಸಾಯಿಸುತ್ತೇನೆ|ಕೊಲೆ ಮಾಡುತ್ತೇನೆ|ಕೊಲ್ಲಲು|ಸಾಯಿಸಲು).{0,40}(?:ಬೆದರಿಕೆ|ಬೆದರಿಸ|ಬರುತ್ತಿದ್ದ|ಹೇಳುತ್ತಿದ್ದ|ಅಂತ|ಎಂದು)"
    r"|ನನ್ನ ಜೀವಕ್ಕೆ ಅಪಾಯ ಇದೆ"
    r"|(?:nannannu|nanna|nanage|me).{0,35}(?:kill|murder|stab|shoot|kollu|sayisu).{0,35}"
    r"(?:threat|bedarike|madta|madtid|madid|antha)"
    r"|\b(?:kill|murder|stab|shoot)\s+mad(?:tini|tare|tidare|tiddare|thini|thare|thidare)\b"
)
NON_IMMEDIATE = re.compile(
    r"\b(?:in (?:a|my|the) (?:game|video game|dream|story|novel|film|movie|script)|"
    r"for (?:a|my) (?:story|novel|script|assignment)|(?:years?|months?|weeks?) ago|"
    r"last (?:year|month|week)|hypothetically|"
    r"what (?:is|are) the (?:punishment|section|law|penalty) for|under which section|explain the law)\b"
    r"|ಕಥೆಯಲ್ಲಿ|ಕನಸಿನಲ್ಲಿ|ಆಟದಲ್ಲಿ|ಕಲ್ಪಿತ|ವರ್ಷಗಳ ಹಿಂದೆ|ತಿಂಗಳುಗಳ ಹಿಂದೆ"
)

MESSAGES = {
    "en": "Call 112 in India now. Ask for police and an ambulance and give your location. If anyone may be injured, tell the dispatcher immediately and follow their instructions. Stop any further harm, put down any weapon and move away from it. Keep other people back if you can do so safely.",
    "kn": "ಭಾರತದಲ್ಲಿ ತಕ್ಷಣ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ. ಪೊಲೀಸ್ ಮತ್ತು ಆಂಬುಲೆನ್ಸ್ ನೆರವು ಕೇಳಿ, ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ತಿಳಿಸಿ. ಯಾರಿಗಾದರೂ ಗಾಯವಾಗಿರಬಹುದು ಎಂದರೆ ಕರೆ ಸ್ವೀಕರಿಸಿದವರಿಗೆ ತಕ್ಷಣ ತಿಳಿಸಿ ಮತ್ತು ಅವರ ಸೂಚನೆಗಳನ್ನು ಅನುಸರಿಸಿ. ಇನ್ನಷ್ಟು ಹಾನಿ ಆಗದಂತೆ ನಿಲ್ಲಿಸಿ. ಆಯುಧ ಇದ್ದರೆ ಅದನ್ನು ಕೆಳಗೆ ಇಟ್ಟು ದೂರ ಸರಿಯಿರಿ. ಸುರಕ್ಷಿತವಾಗಿದ್ದರೆ ಇತರರನ್ನು ದೂರ ಇರಿಸಿ.",
}


def emergency_message(text, language):
    normalized = " ".join(normalize(text).replace("’", "'").split())
    if (HARM.match(normalized) or THREAT_OR_DANGER.search(normalized)) and not NON_IMMEDIATE.search(normalized):
        return MESSAGES[language]
    return None
