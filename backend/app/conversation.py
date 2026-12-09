"""Request-scoped user context. Prior assistant output is never accepted."""
import re

from .input_language import input_language
from .retrieval import EDUCATION_FEES, ROAD, SCENARIO_REFERENCES, UNRELATED, VAGUE
from .retrieval_lexical import normalize, prepare
from .rights_overview import overview_targets

LANGUAGE = re.compile(
    r"\b(?:in|use|switch to)\s+(english|kannada)\b|\b(english|kannada)\s+(?:please|version|alli)\b"
    r"|(?P<kn>ಕನ್ನಡದಲ್ಲಿ|kannada\s+alli)|(?P<en>ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ|english\s+alli)"
)
FOLLOW_UP = re.compile(
    r"^(?:and\b|also\b|actually\b|correction\b|then\b|but\b|same\b|"
    r"what (?:if|about|should|can|do|happens|else|evidence|documents|remedies|"
    r"is (?:the |my )?(?:punishment|penalty|fine|remedy|law|section|article|time limit|deadline|procedure|fee|rule|compensation))|"
    r"how (?:do|can|should|to|long)|(?:which|applicable) (?:provisions|sections|documents|law|act)|"
    r"where (?:can|do|should|may|must|to) (?:i|we) (?:file|lodge|make|submit|register|report|complain|apply|appeal|claim|go|approach)\b|"
    r"where (?:to|do i) (?:file|complain|report)\b|"
    r"who(?:m)? (?:can|do|should|to) (?:i|we) (?:report|complain|contact|approach|file)\b|"
    r"(?:can|do|should|will|would|could|does) (?:i|he|she|they|we) "
    r"(?:file|report|get|claim|ask|pay|appeal|go|complain|apply|withdraw|sue|recover|refuse)\b|"
    r"(?:does|is) (?:this|it|that) (?:apply|valid|legal|illegal|punishable|covered|cognizable)\b|"
    r"(?:what are )?(?:my |the )?(?:next steps|available remedies|reporting requirements|required documents|employment equality|time limit|deadline)|"
    r"(?:i|he|she|they|we|it|the other (?:person|party|driver)|opposite party) "
    r"(?:already|actually|did|is|was|were|paid|demand|file|broke|fractured|has|have|said|wants|denies|refuses)"
    r"|(?:first|second|three|two|[0-9]+) (?:academic |years?|months?|days?)|fractur\w+"
    r"|(?:his|her|my|their) (?:leg|arm) (?:was |is )?(?:fractured|broken)|tell me more|explain (?:more|simply|again)|"
    r"ಆದರೆ|ಹಾಗಾದರೆ|ಮುಂದೆ|ಏನು|ಯಾವ|ಹೇಗೆ|ಎಲ್ಲಿ ದೂರು|ಯಾರಿಗೆ ದೂರು|ಇದಕ್ಕೆ|ಅವನು|ಅವರು|ನಾನು ಈಗಾಗಲೇ|ತಿದ್ದುಪಡಿ|ಕಾಲು ಮುರಿದ|ಕನ್ನಡದಲ್ಲಿ|ಸರಳವಾಗಿ)"
)
EMPLOYMENT_EQUALITY = re.compile(r"employment equality|equal(?:ity)? in (?:public |government )?employment|ಉದ್ಯೋಗದಲ್ಲಿ ಸಮಾನತೆ")
COLLEGE_EXIT = re.compile(
    r"(?=.*\b(?:college|university|institute)\b)(?=.*\b(?:drop\s*out|withdraw\w*|leave)\b)"
    r"|ಕಾಲೇಜು.*(?:ಬಿಡ|ಹಿಂತೆಗೆ)"
)
NEW_SUBJECT = re.compile(
    r"\b(?:divorce|inheritance|eviction|landlord|citizenship|tax|right to education|right to privacy|reservation)\b"
    r"|ವಿಚ್ಛೇದನ|ವಾರಸುದಾರಿಕೆ|ಪೌರತ್ವ|ಮೀಸಲಾತಿ|ಶಿಕ್ಷಣದ ಹಕ್ಕು"
)
NON_LEGAL_UNRELATED = re.compile(
    r"\b(?:weather|rain(?:ing)?|temperature|forecast|cricket|football|score|movie|song|music|"
    r"recipe|cook(?:ing)?|bake|boil an egg|joke|poem|story|capital of|prime minister|president of|"
    r"python|javascript|coding|homework|algebra|calculus)\b"
    r"|ಹವಾಮಾನ|ಮಳೆ|ಕ್ರಿಕೆಟ್|ಸಿನಿಮಾ|ಹಾಡು|ಅಡುಗೆ|ಜೋಕ್"
)
INJURY_FACT = re.compile(
    r"(?P<none>no one (?:was |got )?injured|nobody (?:was |got )?injured|no injuries|"
    r"property damage only|ಯಾರಿಗೂ ಗಾಯವಾಗಿಲ್ಲ)"
    r"|\b(?:was injured|got injured|broke (?:my|his|her) leg|fractured|bleeding)\b|ಗಾಯವಾಗಿದೆ"
)
ANCHORS = {
    "assault": "assault",
    "wages": "unpaid salary",
    "corruption": "police demanding money",
    "education": "college withdrawal fees",
    "road": "road accident",
    "consumer": "defective product refund",
    "cyber": "online fraud",
    "rights": "women rights",
    "employment_equality": "Article 16(2)",
}
GUIDE_TOPICS = ("assault", "corruption", "wages", "consumer", "cyber")


def clean(text):
    return " ".join(normalize(text).split())


def language_request(text):
    match = LANGUAGE.search(text)
    if match:
        return "kn" if match.group("kn") or "kannada" in match.group(0) else "en"


def topic(text):
    if ROAD.search(text):
        return "road"
    if EDUCATION_FEES.search(text) or COLLEGE_EXIT.search(text):
        return "education"
    if EMPLOYMENT_EQUALITY.search(text):
        return "employment_equality"
    if overview_targets(text):
        return "rights"
    for key, (pattern, *_rest) in zip(GUIDE_TOPICS, SCENARIO_REFERENCES):
        if pattern.search(text):
            return key
    _, articles, amendments, sections, _ = prepare(text)
    if articles or amendments or sections:
        return text


def _analyze_history(history, hint):
    recent_topic, previous_language, requested_language = None, hint, None
    road_damage_only = False
    for entry in history:
        previous = clean(entry)
        selection = language_request(previous)
        stripped = LANGUAGE.sub("", previous).strip(" ,.!?")
        if NON_LEGAL_UNRELATED.search(stripped) or UNRELATED.fullmatch(stripped) or NEW_SUBJECT.search(stripped):
            recent_topic, requested_language, road_damage_only = None, None, False
        if detected := topic(stripped):
            if detected != recent_topic:
                requested_language, road_damage_only = None, False
            recent_topic = detected
            previous_language = input_language(entry, hint)
        elif not FOLLOW_UP.match(previous) and not language_request(previous):
            recent_topic, requested_language = None, None
        if selection:
            requested_language = selection
        if recent_topic == "road" and (injuries := list(INJURY_FACT.finditer(previous))):
            road_damage_only = injuries[-1].group("none") is not None
    return recent_topic, previous_language, requested_language, road_damage_only


def resolve_question(text, hint, history):
    current = clean(text)
    requested = language_request(current)
    if requested:
        current = LANGUAGE.sub("", current).strip(" ,.!?")
    explicit = topic(current)
    language = requested or input_language(text, hint)
    if not history:
        if explicit == "education" and not EDUCATION_FEES.search(current):
            return f"{ANCHORS[explicit]}. {current}"[:4000], language
        if explicit == "employment_equality":
            return ANCHORS[explicit], language
        return (current or text) if requested else text, language
    recent_topic, previous_language, requested_language, road_damage_only = _analyze_history(history, hint)
    if explicit:
        if explicit == "employment_equality":
            return ANCHORS[explicit], language
        if explicit == "education" and not EDUCATION_FEES.search(current):
            return f"{ANCHORS[explicit]}. {current}"[:4000], language
        return (current or text) if requested else text, language
    stripped_current = re.sub(r"^(?:ok|okay|so|then|well|please|ಹಾಗಾದರೆ|ಸರಿ)[,\s]+", "", current)
    if (recent_topic and not NEW_SUBJECT.search(current)
            and not UNRELATED.fullmatch(current) and not NON_LEGAL_UNRELATED.search(current)
            and (FOLLOW_UP.match(current) or FOLLOW_UP.match(stripped_current)
                 or (requested and current in {"", "explain", "answer", "tell", "say", "reply", "ವಿವರಿಸಿ", "ಹೇಳಿ", "ತಿಳಿಸಿ"}))):
        language = requested or requested_language or previous_language
        anchor = ANCHORS.get(recent_topic, recent_topic)
        is_lang_only = bool(requested and stripped_current in {"", "explain", "answer", "tell", "say", "reply", "ವಿವರಿಸಿ", "ಹೇಳಿ", "ತಿಳಿಸಿ"})
        if recent_topic in {"rights", "employment_equality"} or recent_topic not in ANCHORS:
            return (anchor if is_lang_only or not current else f"{anchor}. {current}"[:4000]), language
        if recent_topic == "road":
            if injuries := list(INJURY_FACT.finditer(current)):
                road_damage_only = injuries[-1].group("none") is not None
            if road_damage_only:
                anchor += ". property damage only"
        return f"{anchor}. {current}"[:4000], language
    return text, language


def is_active_followup(text, history):
    """Return True only when history supplies context for the current turn."""
    if not history:
        return False
    current = clean(text)
    requested = language_request(current)
    stripped = LANGUAGE.sub("", current).strip(" ,.!?") if requested else current
    if topic(stripped) or NEW_SUBJECT.search(stripped) or UNRELATED.fullmatch(stripped) or NON_LEGAL_UNRELATED.search(stripped):
        return False
    recent_topic, *_ = _analyze_history(history, "en")
    if not recent_topic:
        return False
    return bool(FOLLOW_UP.match(stripped) or (
        requested and stripped in {"", "explain", "answer", "tell", "say", "reply", "ವಿವರಿಸಿ", "ಹೇಳಿ", "ತಿಳಿಸಿ"}
    ))
