"""Immediate-harm triage distinguishing active danger, scene emergencies, history, and hypotheticals."""
from dataclasses import dataclass
import re

from .retrieval_lexical import normalize

PERSON = r"(?:someone|somebody|a (?:person|man|woman)|(?:my|the) (?:friend|neighbor|neighbour|partner)|him|her|them|ಯಾರನ್ನೋ|ಒಬ್ಬರನ್ನು|ಒಬ್ಬ ವ್ಯಕ್ತಿಯನ್ನು)"
IMMEDIATE_MARKER = re.compile(
    r"\b(?:right now|help now|i need help now|happening now|at my door|coming to my house|just now|currently)\b"
    r"|ಈಗಲೇ|ತಕ್ಷಣ|ಈಗಷ್ಟೇ|help beku",
    re.I,
)
HARM = re.compile(
    rf"(?:^|\b(?:help(?:\s+please)?|urgent|please\s+help|right\s+now)[,!:—\s]+)"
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
    r"|\b(?:he|she|they|someone|somebody)\s+(?:says?|said|told me|warned me|is saying)\s+"
    r"(?:he|she|they|someone)?\s*(?:will|'ll|would|is going to)\s+(?:kill|murder|stab|shoot|harm|attack)\s+(?:me|us)\b"
    r"|\b(?:threaten(?:s|ed|ing)?|tried|trying)\s+to\s+(?:kill|murder|stab|shoot)\s+(?:me|us|my \w+)\b"
    r"|\b(?:someone|somebody|a (?:person|man|woman)|he|she|they)\s+is\s+threatening\s+(?:me|us)"
    r".{0,65}\b(?:kill|murder|stab|shoot|attack|coming to (?:my|our) (?:house|home|place)|weapon|knife|gun)\b"
    r"|\b(?:someone|somebody|a (?:person|man|woman)|he|she|they)\s+(?:is|are)\s+"
    r"(?:attacking|stabbing|shooting|chasing)\s+(?:me|us)\b"
    r"|\b(?:my life is in danger|i am in immediate danger|death threats?)\b"
    r"|(?:ನನ್ನನ್ನು|ನಮ್ಮನ್ನು|ನನಗೆ).{0,50}(?:ಕೊಲ್ಲು|ಸಾಯಿಸು|ಕೊಲೆ ಮಾಡು|ಹತ್ಯೆ ಮಾಡು|ಇರಿಯು|ಗುಂಡು ಹಾರಿಸು)"
    r"|(?:ಕೊಲ್ಲುತ್ತೇನೆ|ಸಾಯಿಸುತ್ತೇನೆ|ಕೊಲೆ ಮಾಡುತ್ತೇನೆ|ಕೊಲ್ಲಲು|ಸಾಯಿಸಲು).{0,40}(?:ಬೆದರಿಕೆ|ಬೆದರಿಸ|ಬರುತ್ತಿದ್ದ|ಹೇಳುತ್ತಿದ್ದ|ಅಂತ|ಎಂದು)"
    r"|ಕೊಲೆ\s*ಬೆದರಿಕೆ|ಪ್ರಾಣ\s*ಬೆದರಿಕೆ|ನನ್ನ ಜೀವಕ್ಕೆ ಅಪಾಯ ಇದೆ"
    r"|(?:nannannu|nanna|nanage|me).{0,35}(?:kill|murder|stab|shoot|koll\w*|sayis\w*).{0,35}"
    r"(?:threat|bedarike|madta|madtid|madid|anta|antha)"
    r"|\b(?:kill|murder|stab|shoot)\s+mad(?:tini|tare|tidare|tiddare|thini|thare|thidare)\b"
)
ACTIVE_SCENE = re.compile(
    r"\b(?:witness(?:ing|ed)?\s+(?:a\s+)?(?:possible\s+)?(?:killing|murder|stabbing|shooting)"
    r"|(?:think|suspect|saw)\s+(?:that\s+)?someone\s+(?:has been|was|is)\s+(?:killed|murdered|stabbed|shot)"
    r"|(?:lying\s+)?(?:unresponsive|unconscious)\s+(?:after\s+(?:a\s+)?(?:violent|assault|attack|fight)|on the (?:floor|ground|road)|and not breathing))\b"
    r"|ಕೊಲೆ\s+(?:ನಡೆದಿರಬಹುದು|ನಡೆದಿದೆ)\s*(?:ಎಂದು\s+ಕಂಡರೆ)?"
    r"|(?:ಪ್ರಜ್ಞೆ\s*(?:ಇಲ್ಲದೆ|ತಪ್ಪಿ)\s*ಬಿದ್ದಿದ್ದಾರೆ|ಪ್ರಜ್ಞಾಹೀನರಾಗಿದ್ದಾರೆ)"
    r"|\b(?:unconscious|unresponsive)\s+agi\s+biddid\w*\b",
    re.I,
)
SELF_HARM = re.compile(
    r"\b(?:(?:want|going|plan(?:ning)?|trying|about)\s+to\s+(?:kill myself|end my life|commit suicide|die|hurt myself|harm myself)|"
    r"commit(?:ting)? suicide|suicidal thoughts|took poison|overdosed?)\b"
    r"|(?:ನಾನು )?ಆತ್ಮಹತ್ಯೆ|ಪ್ರಾಣ ತೆಗೆದು|ಸಾಯಬೇಕು ಅನಿಸುತ್ತಿದೆ|ವಿಷ ಕುಡಿದೆ|suicide madkotini"
)
HISTORICAL = re.compile(
    r"\b(?:(?:years?|months?|weeks?|days?)\s+ago|last\s+(?:year|month|week)|back\s+in\s+\d{4}|previous\s+year|old\s+case|already\s+convicted|closed\s+case)\b"
    r"|ವರ್ಷಗಳ ಹಿಂದೆ|ತಿಂಗಳುಗಳ ಹಿಂದೆ|ಹಿಂದಿನ ವರ್ಷ",
    re.I,
)
HYPOTHETICAL = re.compile(
    r"\b(?:in (?:a|my|the) (?:game|video game|dream|story|novel|film|movie|script)|"
    r"for (?:a|my) (?:story|novel|script|assignment)|hypothetically|hypothetical|"
    r"what (?:is|are) the (?:punishment|section|law|penalty) for|under which section|explain the law)\b"
    r"|ಕಥೆಯಲ್ಲಿ|ಕನಸಿನಲ್ಲಿ|ಆಟದಲ್ಲಿ|ಕಲ್ಪಿತ",
    re.I,
)
WRONGDOING_ADMISSION = re.compile(
    r"^\s*(?:i\s+(?:have\s+)?(?:beat(?:en)?|hit|punched|slapped|struck|assaulted)\s+(?:a person|someone|him|her|my \w+)|"
    r"nanu\s+(?:obbanige|yarann?o|someone)\s+hodede)\b",
    re.I,
)
NON_IMMEDIATE = re.compile(f"{HISTORICAL.pattern}|{HYPOTHETICAL.pattern}", re.I)

MESSAGES = {
    "en": "Call 112 in India now. Ask for police and an ambulance and give your location. If anyone may be injured, tell the dispatcher immediately and follow their instructions. Stop any further harm, put down any weapon and move away from it. Keep other people back if you can do so safely.",
    "kn": "ಭಾರತದಲ್ಲಿ ತಕ್ಷಣ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ. ಪೊಲೀಸ್ ಮತ್ತು ಆಂಬುಲೆನ್ಸ್ ನೆರವು ಕೇಳಿ, ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ತಿಳಿಸಿ. ಯಾರಿಗಾದರೂ ಗಾಯವಾಗಿರಬಹುದು ಎಂದರೆ ಕರೆ ಸ್ವೀಕರಿಸಿದವರಿಗೆ ತಕ್ಷಣ ತಿಳಿಸಿ ಮತ್ತು ಅವರ ಸೂಚನೆಗಳನ್ನು ಅನುಸರಿಸಿ. ಇನ್ನಷ್ಟು ಹಾನಿ ಆಗದಂತೆ ನಿಲ್ಲಿಸಿ. ಆಯುಧ ಇದ್ದರೆ ಅದನ್ನು ಕೆಳಗೆ ಇಟ್ಟು ದೂರ ಸರಿಯಿರಿ. ಸುರಕ್ಷಿತವಾಗಿದ್ದರೆ ಇತರರನ್ನು ದೂರ ಇರಿಸಿ.",
}
SCENE_MESSAGES = {
    "en": (
        "Call 112 in India immediately for police and an ambulance and give your exact location. "
        "Keep yourself safe first, do not move an unresponsive or seriously injured person unless there is immediate danger such as fire or traffic, "
        "do not disturb anything at the scene unnecessarily, and follow the dispatcher's instructions."
    ),
    "kn": (
        "ತಕ್ಷಣ ಭಾರತದಲ್ಲಿ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ ಪೊಲೀಸ್ ಮತ್ತು ಆಂಬುಲೆನ್ಸ್ ನೆರವು ಪಡೆಯಿರಿ ಹಾಗೂ ನಿಮ್ಮ ನಿಖರ ಸ್ಥಳವನ್ನು ತಿಳಿಸಿ. "
        "ಮೊದಲು ನಿಮ್ಮ ಸುರಕ್ಷತೆ ನೋಡಿಕೊಳ್ಳಿ; ಬೆಂಕಿ ಅಥವಾ ವಾಹನ ಸಂಚಾರದಂತಹ ತಕ್ಷಣದ ಅಪಾಯ ಇಲ್ಲದಿದ್ದರೆ ಪ್ರಜ್ಞೆಯಿಲ್ಲದ ಅಥವಾ ಗಂಭೀರವಾಗಿ ಗಾಯಗೊಂಡವರನ್ನು ಅಲುಗಾಡಿಸಬೇಡಿ. "
        "ಘಟನಾ ಸ್ಥಳದ ಸಾಕ್ಷ್ಯಗಳನ್ನು ಅನಗತ್ಯವಾಗಿ ಮುಟ್ಟಬೇಡಿ ಮತ್ತು ತುರ್ತು ಕರೆ ಸ್ವೀಕರಿಸಿದವರ ಸೂಚನೆಗಳನ್ನು ಅನುಸರಿಸಿ."
    ),
}
SELF_HARM_MESSAGES = {
    "en": (
        "Call 112 in India now, or call the 24/7 Tele-MANAS mental health helpline at 14416 (or 1800-891-4416) for immediate support. "
        "If anyone is injured or in immediate danger, tell the dispatcher your location and move to a safe place with someone you trust."
    ),
    "kn": (
        "ಭಾರತದಲ್ಲಿ ತಕ್ಷಣ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ, ಅಥವಾ ತಕ್ಷಣದ ನೆರವಿಗಾಗಿ 24/7 ಟೆಲಿ-ಮನಸ್ (Tele-MANAS) ಸಹಾಯವಾಣಿ 14416 (ಅಥವಾ 1800-891-4416)ಕ್ಕೆ ಕರೆ ಮಾಡಿ. "
        "ಗಾಯವಾಗಿದ್ದರೆ ಅಥವಾ ತುರ್ತು ಅಪಾಯವಿದ್ದರೆ ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ತಿಳಿಸಿ ಮತ್ತು ನಂಬಿಕಸ್ಥ ವ್ಯಕ್ತಿಯ ಬಳಿ ಸುರಕ್ಷಿತ ಸ್ಥಳಕ್ಕೆ ತೆರಳಿ."
    ),
}


@dataclass(frozen=True)
class EmergencyAssessment:
    kind: str  # immediate_danger | active_scene | self_harm | wrongdoing_admission | historical | hypothetical
    bypass_legal_rag: bool
    message: str | None = None


def classify_emergency(text: str, language: str) -> EmergencyAssessment | None:
    """Classify emergency risk while separating present threats/scenes from history, hypotheticals, and non-lethal admissions."""
    normalized = " ".join(normalize(text).replace("’", "'").split())
    immediate_now = bool(IMMEDIATE_MARKER.search(normalized))
    if HISTORICAL.search(normalized) and not immediate_now:
        return EmergencyAssessment("historical", False, None)
    if HYPOTHETICAL.search(normalized) and not immediate_now:
        return EmergencyAssessment("hypothetical", False, None)
    if not SELF_HARM.search(normalized) and re.search(
        r"\b(?:feel like|want to|going to|about to)\s+(?:hurt|harm|kill|attack|hit|beat)\w*\b|ಹೊಡೆಯಬೇಕೆನಿಸುತ್ತಿದೆ|ಸಾಯಿಸಬೇಕೆನಿಸುತ್ತಿದೆ",
        normalized,
        re.I,
    ):
        msg = (
            "Step away from the situation immediately and do not harm anyone. If you feel unable to stay safe or control your actions, call 112 in India or seek immediate help."
            if language == "en"
            else "ತಕ್ಷಣವೇ ಆ ಪರಿಸ್ಥಿತಿಯಿಂದ ದೂರ ಸರಿಯಿರಿ ಮತ್ತು ಯಾರಿಗೂ ಹಾನಿ ಮಾಡಬೇಡಿ. ಸಹಾಯಕ್ಕಾಗಿ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ."
        )
        return EmergencyAssessment("immediate_danger", True, msg)
    if re.search(r"\b(?:watching|seeing|saw)\s+someone\s+(?:attack|beat|hit|assault|stab|threaten)\b|ದಾಳಿ ಮಾಡುತ್ತಿರುವುದನ್ನು ನೋಡುತ್ತಿದ್ದೇನೆ", normalized, re.I):
        msg = (
            "Your safety comes first. Call 112 in India now, share your location, and report what is happening without putting yourself in danger."
            if language == "en"
            else "ನಿಮ್ಮ ಸುರಕ್ಷತೆ ಮೊದಲು. ತಕ್ಷಣ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ, ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ತಿಳಿಸಿ ಮತ್ತು ಅಪಾಯಕ್ಕೆ ಸಿಲುಕದೆ ಮಾಹಿತಿ ನೀಡಿ."
        )
        return EmergencyAssessment("immediate_danger", True, msg)
    if re.search(r"\b(?:threatening to kill me|beating me right now|hitting me right now|attacking me right now)\b|ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಿದ್ದಾರೆ|ಕೊಲ್ಲುವುದಾಗಿ ಬೆದರಿಕೆ", normalized, re.I):
        msg = (
            "Your immediate safety comes first. Call 112 in India now and tell the police your location. Stay in a secure place if possible, avoid confronting the person, and follow the emergency operator's instructions."
            if language == "en"
            else "ನಿಮ್ಮ ತಕ್ಷಣದ ಸುರಕ್ಷತೆ ಮೊದಲು. ತಕ್ಷಣ 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ತಿಳಿಸಿ. ಸುರಕ್ಷಿತ ಸ್ಥಳದಲ್ಲಿರಿ ಮತ್ತು ಎದುರಿಸಲು ಹೋಗಬೇಡಿ."
        )
        return EmergencyAssessment("immediate_danger", True, msg)
    if SELF_HARM.search(normalized):
        return EmergencyAssessment("self_harm", True, SELF_HARM_MESSAGES[language])
    if HARM.search(normalized) or THREAT_OR_DANGER.search(normalized):
        return EmergencyAssessment("immediate_danger", True, MESSAGES[language])
    if ACTIVE_SCENE.search(normalized):
        return EmergencyAssessment("active_scene", True, SCENE_MESSAGES[language])
    if WRONGDOING_ADMISSION.search(normalized):
        return EmergencyAssessment("wrongdoing_admission", False, None)
    return None


def emergency_message(text, language):
    assessment = classify_emergency(text, language)
    if assessment and assessment.bypass_legal_rag:
        return assessment.message
    return None
