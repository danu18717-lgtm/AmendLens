"""Request-scoped user context and structured conversation state.

Previous assistant turns are accepted structurally for multi-turn chat compatibility
but are NEVER treated as authoritative legal evidence or factual proof.
"""
from dataclasses import dataclass
import re

from .input_language import input_language
from .kanglish import language_preference, strip_language_preference
from .retrieval import (
    CHIT_DISPUTE, EDUCATION_FEES, FAMILY_MAINTENANCE, NOISE_POLLUTION, PERSONAL_DEBT, ROAD,
    SCENARIO_REFERENCES, TRAFFIC_CHALLAN, UNRELATED, VAGUE,
)
from .retrieval_lexical import normalize, prepare
from .rights_overview import overview_targets

LANGUAGE = re.compile(
    r"\b(?:in|use|switch to|reply in|answer in|respond in|explain in)\s+(?:english|kannada|roman(?:ized)?\s+kannada|kanglish)\b"
    r"|\b(?:english|kannada|roman\s+kannada|kanglish)\s+(?:please|version|alli)\b"
    r"|(?P<kn>ಕನ್ನಡದಲ್ಲಿ|kannada\s+alli|ಕಂಗ್ಲಿಷ್(?:‌| )?ನಲ್ಲಿ|ರೋಮನ್\s+ಲಿಪಿಯಲ್ಲಿ\s+ಕನ್ನಡ)|(?P<en>ಇಂಗ್ಲಿಷ್(?:‌| )?ನಲ್ಲಿ|english\s+alli)",
    re.I,
)
FOLLOW_UP = re.compile(
    r"^(?:and\b|also\b|actually\b|correction\b|then\b|but\b|same\b|"
    r"what (?:if|about|should|can|do|happens|else|evidence|documents|records|information|remedies|"
    r"is (?:the |my )?(?:punishment|penalty|fine|remedy|law|section|article|time limit|deadline|procedure|fee|rule|compensation))|"
    r"how (?:do|can|should|to|long)|(?:which|applicable) (?:provisions|sections|documents|law|act|authority|authorities|court|forum|office)|"
    r"where (?:can|do|should|may|must|to) (?:i|we) (?:file|lodge|make|submit|register|report|complain|raise|apply|appeal|claim|go|approach|seek)\b|"
    r"where (?:to|do i) (?:file|complain|report|seek|go)\b|"
    r"who(?:m)? (?:can|do|should|to|handles) (?:i|we)?\s*(?:report|complain|contact|approach|file|complaints?|this)?\b|"
    r"(?:can|do|should|will|would|could|does|is|are) (?:i|he|she|they|we|it|my|the|there|this|these|that|those|enactment|a census)\b|"
    r"(?:it is|the (?:property|school|college|bank|seller|account|incident|employer) is)\b|"
    r"this (?:happened|happens|is)\b|"
    r"(?:what are )?(?:my |the )?(?:next steps|available remedies|reporting requirements|required documents|employment equality|time limit|deadline)|"
    r"(?:i|he|she|they|we|it|the other (?:person|party|driver)|opposite party) "
    r"(?:already|actually|still|live in|have|had|did|is|was|were|paid|demand|file|broke|fractured|has|said|wants|denies|refuses)"
    r"|(?:first|second|three|two|[0-9]+) (?:academic |years?|months?|days?)|fractur\w+"
    r"|(?:his|her|my|their) (?:leg|arm) (?:was |is )?(?:fractured|broken)|tell me more|explain (?:more|simply|again|them|this)|"
    r"ಆದರೆ|ಹಾಗಾದರೆ|ಮುಂದೆ|ಏನು|ಯಾವ|ಹೇಗೆ|ಎಲ್ಲಿ ದೂರು|ಯಾರಿಗೆ ದೂರು|ಇದಕ್ಕೆ|ಇದರ|ಅದಕ್ಕೆ|ಅವನು|ಅವರು|ನಾನು ಈಗಾಗಲೇ|ತಿದ್ದುಪಡಿ|ಕಾಲು ಮುರಿದ|ಕನ್ನಡದಲ್ಲಿ|ಸರಳವಾಗಿ)",
    re.I,
)
ANAPHORIC_FOLLOWUP = re.compile(
    r"\b(?:this|that|these|those|they|them|their|the (?:request|property|bank|seller|incident|location|application|account|notice|agreement|case|matter|issue|dispute|options?))\b"
    r"|\b(?:what next|what now|what else|what if|does that|does this|do i need|next steps|seek help|what should i bring|escaped|vehicle number|compensation)\b",
    re.I,
)
EMPLOYMENT_EQUALITY = re.compile(r"employment equality|equal(?:ity)? in (?:public |government )?employment|ಉದ್ಯೋಗದಲ್ಲಿ ಸಮಾನತೆ")
COLLEGE_EXIT = re.compile(
    r"(?=.*\b(?:college|university|institute)\b)(?=.*\b(?:drop\s*out|withdraw\w*|leave)\b)"
    r"|ಕಾಲೇಜು.*(?:ಬಿಡ|ಹಿಂತೆಗೆ)"
)
NEW_SUBJECT = re.compile(
    r"\b(?:divorce|inheritance|eviction|landlord|citizenship|tax|right to education|right to privacy|reservation|"
    r"fundamental rights|fundamental duties|child marriage|dowry|domestic violence|lok adalat)\b"
    r"|ವಿಚ್ಛೇದನ|ವಾರಸುದಾರಿಕೆ|ಪೌರತ್ವ|ಮೀಸಲಾತಿ|ಶಿಕ್ಷಣದ ಹಕ್ಕು|ಮೂಲಭೂತ ಹಕ್ಕು|ಮೂಲಭೂತ ಕರ್ತವ್ಯ|ಲೋಕ ಅದಾಲತ್",
    re.I,
)
NON_LEGAL_UNRELATED = re.compile(
    r"\b(?:weather|rain(?:ing)?|temperature|forecast|cricket|football|score|movie|song|music|"
    r"recipe|cook(?:ing)?|bake|boil an egg|joke|poem|story|capital of|prime minister|president of|"
    r"python|javascript|coding|homework|algebra|calculus|clean a keyboard|learn french|play guitar|water plants)\b"
    r"|ಹವಾಮಾನ|ಮಳೆ|ಕ್ರಿಕೆಟ್|ಸಿನಿಮಾ|ಹಾಡು|ಅಡುಗೆ|ಜೋಕ್",
    re.I,
)
INJURY_FACT = re.compile(
    r"(?P<none>no one (?:was |got )?injured|nobody (?:was |got )?injured|no injuries|"
    r"property damage only|ಯಾರಿಗೂ ಗಾಯವಾಗಿಲ್ಲ)"
    r"|\b(?:was injured|got injured|broke (?:my|his|her) leg|fractured|bleeding)\b|ಗಾಯವಾಗಿದೆ"
)
THIRD_PARTY_CORRECTION = re.compile(
    r"\b(?:actually|correction)?\s*(?:this|it)\s+happened\s+to\s+(?:my|a)\s+"
    r"(?P<person>brother|sister|friend|relative|mother|father|parent|child|wife|husband)\b(?:,?\s*not\s+me)?",
    re.I,
)
ACCUSED_ROLE = re.compile(
    r"\b(?:accused me of|false (?:complaint|case|allegation)|that i deny|falsely accused|mele false case"
    r"|i\s+(?:beat|hit|slapped|punched|assaulted)|(?:police\s+complaint|fir|case)\s+against\s+me)\b",
    re.I,
)
ANCHORS = {
    "assault": "assault",
    "wages": "unpaid salary",
    "maintenance": "family maintenance",
    "traffic_challan": "traffic challan",
    "civil_debt": "personal loan repayment",
    "chit_dispute": "chit fund dispute",
    "noise_pollution": "noise pollution",
    "corruption": "police demanding money",
    "education": "college withdrawal fees",
    "road": "road accident",
    "consumer": "defective product refund",
    "cyber": "online fraud",
    "account_access": "unauthorised access to an online account",
    "cyber_identity": "fake profile",
    "rights": "women rights",
    "employment_equality": "Article 16(2)",
}
GUIDE_TOPICS = {
    (1, "bharatiya-nagarik-suraksha-sanhita-2023"): "assault",
    (1, "prevention-of-corruption-act-1988"): "corruption",
    (4, "code-on-wages-2019"): "wages",
    (3, "consumer-protection-act-2019"): "consumer",
    (7, "information-technology-act-2000"): "cyber",
    (7, "unauthorised-computer-access"): "account_access",
    (7, "cyber-identity-privacy"): "cyber_identity",
}
LANG_ONLY_VERBS = {"", "explain", "answer", "tell", "say", "reply", "ವಿವರಿಸಿ", "ಹೇಳಿ", "ತಿಳಿಸಿ"}


@dataclass(frozen=True)
class ConversationState:
    active_followup: bool
    resolved_text: str
    language: str
    response_script: str
    user_role: str  # complainant_or_first_party | third_party:<person> | accused_or_defence
    topic_isolated: bool


def clean(text):
    return " ".join(normalize(text).split())


def user_turns(history) -> list[str]:
    """Extract only user messages from mixed legacy str or structured {role, content} history.

    Assistant replies are intentionally discarded so prior model prose never becomes legal evidence.
    """
    turns: list[str] = []
    for entry in history or ():
        if isinstance(entry, str):
            stripped = entry.strip()
            if stripped:
                turns.append(stripped)
            continue
        role = getattr(entry, "role", None) if not isinstance(entry, dict) else entry.get("role")
        content = getattr(entry, "content", None) if not isinstance(entry, dict) else entry.get("content")
        if role == "user" and isinstance(content, str) and content.strip():
            turns.append(content.strip())
    return turns[-6:]


def language_request(text):
    lang, _ = language_preference(text)
    return lang


def topic(text):
    if ROAD.search(text):
        return "road"
    for pattern, key in (
        (FAMILY_MAINTENANCE, "maintenance"), (TRAFFIC_CHALLAN, "traffic_challan"),
        (PERSONAL_DEBT, "civil_debt"), (CHIT_DISPUTE, "chit_dispute"), (NOISE_POLLUTION, "noise_pollution"),
    ):
        if pattern.search(text):
            return key
    if EDUCATION_FEES.search(text) or COLLEGE_EXIT.search(text):
        return "education"
    if EMPLOYMENT_EQUALITY.search(text):
        return "employment_equality"
    if overview_targets(text):
        return "rights"
    for pattern, domain, _, instruments in SCENARIO_REFERENCES:
        if (key := next((topic for (d, instrument), topic in GUIDE_TOPICS.items()
                         if d == domain and instrument in instruments), None)) and pattern.search(text):
            return key
    _, articles, amendments, sections, _ = prepare(text)
    if articles or amendments or sections:
        return text
    return None


def _is_bare_followup_fragment(text: str) -> bool:
    stripped = re.sub(r"^(?:ok|okay|so|then|well|please|ಹಾಗಾದರೆ|ಸರಿ)[,\s]+", "", text).strip(" ?!.")
    return stripped in {
        "what should i do", "what can i do", "where can i file a complaint",
        "where should i go", "tell me more", "explain", "explain more", "what next", "what now",
        "ಏನು ಮಾಡಲಿ", "ಮುಂದೆ ಏನು",
    }


def _substantive_topic(text: str) -> str | None:
    if known := topic(text):
        return known
    if not text or VAGUE.fullmatch(text) or UNRELATED.fullmatch(text) or NON_LEGAL_UNRELATED.search(text):
        return None
    if _is_bare_followup_fragment(text):
        return None
    words = re.findall(r"[\w\u0c80-\u0cff]+", text)
    return text if len(words) >= 3 else None


def _detect_user_role(turns: list[str], current: str) -> str:
    role = "complainant_or_first_party"
    for entry in [*turns, current]:
        if match := THIRD_PARTY_CORRECTION.search(entry):
            role = f"third_party:{match.group('person').casefold()}"
        elif ACCUSED_ROLE.search(entry):
            role = "accused_or_defence"
        elif re.search(r"\b(?:actually,?\s+)?i\s+am\s+(?:the\s+)?employer\b", entry, re.I):
            role = "employer"
        elif m_other := re.search(r"\bmy (brother|sister|relative|friend|child|parent|mother|father)\b", entry, re.I):
            role = f"third_party:{m_other.group(1).casefold()}"
    return role


def _analyze_history(history, hint):
    turns = user_turns(history)
    recent_topic, previous_language, requested_language, requested_script = None, hint, None, None
    road_damage_only = False
    for entry in turns:
        previous = clean(entry)
        sel_lang, sel_script = language_preference(entry)
        stripped = clean(strip_language_preference(entry))
        if NON_LEGAL_UNRELATED.search(stripped) or UNRELATED.fullmatch(stripped) or NEW_SUBJECT.search(stripped):
            recent_topic, requested_language, requested_script, road_damage_only = None, None, None, False
        if detected := _substantive_topic(stripped):
            if detected != recent_topic and (
                recent_topic is None or detected in ANCHORS or not FOLLOW_UP.match(stripped)
            ):
                requested_language, requested_script, road_damage_only = None, None, False
                recent_topic = detected
                previous_language = input_language(entry, hint)
        elif not FOLLOW_UP.match(previous) and not ANAPHORIC_FOLLOWUP.search(previous) and not sel_lang:
            recent_topic, requested_language, requested_script = None, None, None
        if sel_lang:
            requested_language = sel_lang
            requested_script = sel_script
        if recent_topic == "road" and (injuries := list(INJURY_FACT.finditer(previous))):
            road_damage_only = injuries[-1].group("none") is not None
    return recent_topic, previous_language, requested_language, requested_script, road_damage_only, turns


def analyze_conversation(text: str, hint: str, history) -> ConversationState:
    current = clean(text)
    req_lang, req_script = language_preference(text)
    if req_lang:
        current = clean(strip_language_preference(text))
    explicit = topic(current)
    detected_lang = req_lang or input_language(text, hint)
    script = req_script or ("kn" if detected_lang == "kn" else "en")
    turns = user_turns(history)
    user_role = _detect_user_role(turns, current)

    if not turns:
        if explicit == "education" and not EDUCATION_FEES.search(current):
            res = f"{ANCHORS[explicit]}. {current}"[:4000]
        elif explicit == "employment_equality":
            res = f"{ANCHORS[explicit]}. {current}"[:4000] if len(current.split()) > 3 else ANCHORS[explicit]
        else:
            res = (current or text) if req_lang else text
        return ConversationState(False, res, detected_lang, script, user_role, False)

    recent_topic, previous_language, requested_language, requested_script, road_damage_only, _ = _analyze_history(turns, hint)

    if NON_LEGAL_UNRELATED.search(current) or UNRELATED.fullmatch(current):
        return ConversationState(False, text, detected_lang, script, user_role, True)

    if (explicit and explicit != recent_topic) or NEW_SUBJECT.search(current):
        # Explicit standalone new topic resets prior history unless it's merely employment_equality follow-up phrasing.
        if explicit == "employment_equality":
            res = f"{ANCHORS[explicit]}. {current}"[:4000] if len(current.split()) > 3 else ANCHORS[explicit]
            return ConversationState(bool(recent_topic == "rights"), res, detected_lang, script, user_role, recent_topic != "rights")
        if explicit == "education" and not EDUCATION_FEES.search(current):
            return ConversationState(False, f"{ANCHORS[explicit]}. {current}"[:4000], detected_lang, script, user_role, True)
        return ConversationState(False, (current or text) if req_lang else text, detected_lang, script, user_role, True)

    stripped_current = re.sub(r"^(?:ok|okay|so|then|well|please|ಹಾಗಾದರೆ|ಸರಿ)[,\s]+", "", current)
    is_lang_only = bool(req_lang and stripped_current in LANG_ONLY_VERBS)
    looks_followup = bool(
        FOLLOW_UP.match(current)
        or FOLLOW_UP.match(stripped_current)
        or ANAPHORIC_FOLLOWUP.search(current)
        or THIRD_PARTY_CORRECTION.search(current)
        or re.match(r"^(?:which (?:one|of these)|where to|how about|enu|hege|elli)\b", stripped_current)
        or is_lang_only
    )
    if recent_topic and looks_followup:
        language = req_lang or requested_language or previous_language or detected_lang
        final_script = req_script or requested_script or ("kn" if language == "kn" else "en")
        anchor = ANCHORS.get(recent_topic, recent_topic)
        if recent_topic == "road":
            if injuries := list(INJURY_FACT.finditer(current)):
                road_damage_only = injuries[-1].group("none") is not None
            if road_damage_only:
                anchor += ". property damage only"
        if is_lang_only or not current:
            resolved = anchor
        else:
            resolved = f"{anchor}. {current}"[:4000]
        return ConversationState(True, resolved, language, final_script, user_role, False)

    return ConversationState(False, text, detected_lang, script, user_role, bool(recent_topic))


def resolve_question(text, hint, history):
    state = analyze_conversation(text, hint, history)
    return state.resolved_text, state.language


def is_active_followup(text, history):
    """Return True only when history supplies context for the current turn."""
    if not history:
        return False
    return analyze_conversation(text, "en", history).active_followup
