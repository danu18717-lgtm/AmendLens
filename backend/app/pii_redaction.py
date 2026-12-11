"""Local PII minimization before transmitting user context to external providers."""
import re
from typing import Sequence

UPI_ID = re.compile(
    r"\b[a-zA-Z0-9._-]{2,}@(?:ok\w+|ybl|ibl|axl|paytm|upi|sbi|icici|hdfc(?:bank)?|axisbank|kotak|apl|"
    r"fam(?:pay)?|slice|yesbank|pt(?:yes|axis|hdfc|sbi)|wa(?:axis|hdfcbank|sbi|icici)|"
    r"jupiteraxis|naviaxis)\b",
    re.I,
)
EMAIL = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
GROUPED_ID = re.compile(r"\b\d{4}(?:[\s-]\d{4}){2,3}\b")
BANK_ACCOUNT = re.compile(
    r"\b(?:a/?c|acct|account)\s*(?:no\.?|number|#)?\s*[:=-]?\s*\d{9,18}\b",
    re.I,
)
LONG_DIGITS = re.compile(r"(?<!₹)(?<!Rs\.\s)(?<!Rs\s)(?<!INR\s)\b\d{11,18}\b", re.I)
IFSC = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
PHONE = re.compile(
    r"(?<!₹)(?<!Rs\.\s)(?<!Rs\s)(?<!INR\s)(?<!\d)(?:\+91[\s-]?|0?91[\s-])?[6-9]\d{4}[\s-]?\d{5}(?!\d)",
    re.I,
)
PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
VEHICLE_NO = re.compile(r"\b[A-Z]{2}[\s-]?\d{1,2}[\s-]?[A-Z]{1,3}[\s-]?\d{4}\b", re.I)
PIN_CODE = re.compile(r"\b(?:pin\s*(?:code)?|postal\s*code)\s*[:=-]?\s*[1-8]\d{5}\b", re.I)
STREET_ADDRESS = re.compile(
    r"(?:#|no\.?\s*\d+|\b(?:flat|house|door|plot)\s*(?:no\.?|#)?\s*\d+)[a-z0-9/\s,-]{3,60}"
    r"\b(?:road|rd|street|st|lane|cross|main|nagar|layout|colony|sector|phase)\b",
    re.I,
)
SELF_NAME_EN = re.compile(r"\b(my name is)\s+[A-Za-z][A-Za-z.\-']*(?:\s+[A-Za-z][A-Za-z.\-']*){0,2}", re.I)
SELF_NAME_KN = re.compile(r"(ನನ್ನ ಹೆಸರು)\s+[^\s,.!?]+(?:\s+[^\s,.!?]+){0,1}")


def redact_pii(text: str) -> str:
    """Strip common personal identifiers locally before any external LLM request."""
    cleaned = text.translate(str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789"))
    cleaned = UPI_ID.sub("[UPI_ID]", cleaned)
    cleaned = EMAIL.sub("[EMAIL]", cleaned)
    cleaned = GROUPED_ID.sub("[ID_NUMBER]", cleaned)
    cleaned = BANK_ACCOUNT.sub("[BANK_ACCOUNT]", cleaned)
    cleaned = LONG_DIGITS.sub("[ID_NUMBER]", cleaned)
    cleaned = IFSC.sub("[IFSC]", cleaned)
    cleaned = PHONE.sub("[PHONE]", cleaned)
    cleaned = PAN.sub("[PAN]", cleaned)
    cleaned = VEHICLE_NO.sub("[VEHICLE_NO]", cleaned)
    cleaned = PIN_CODE.sub("PIN [PIN]", cleaned)
    cleaned = STREET_ADDRESS.sub("[ADDRESS]", cleaned)
    cleaned = SELF_NAME_EN.sub(r"\1 [NAME]", cleaned)
    cleaned = SELF_NAME_KN.sub(r"\1 [NAME]", cleaned)
    return " ".join(cleaned.split())


def minimal_history_context(history: Sequence[str], *, max_turns: int = 2, max_chars: int = 240) -> list[str]:
    """Return at most the last `max_turns` redacted user turns, truncated for minimal transmission."""
    turns: list[str] = []
    for entry in history[-max_turns:]:
        redacted = redact_pii(entry)
        if not redacted:
            continue
        if len(redacted) > max_chars:
            redacted = redacted[: max_chars - 1].rstrip() + "…"
        turns.append(redacted)
    return turns

