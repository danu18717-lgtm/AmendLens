"""Evidence retrieval service independent of HTTP and of any answer generator."""
from dataclasses import asdict
import re
from time import perf_counter
from uuid import uuid4

from .retrieval_lexical import BM25, identifier_matches, normalize, prepare, tokens
from .retrieval_terms import heading_anchors, semantic_reformulation
from .rights_overview import overview_targets

CLARIFICATION = {
    "en": "What happened, who was involved, and what would you like to find out?",
    "kn": "ಏನಾಯಿತು, ಯಾರು ಭಾಗಿಯಾಗಿದ್ದರು ಮತ್ತು ನಿಮಗೆ ಏನು ತಿಳಿಯಬೇಕು?",
}
VAGUE = re.compile(
    r"^(?:(?:i have a (?:serious |legal )?problem|i need (?:some )?legal (?:help|advice)|"
    r"(?:where|how) (?:can|do|should) i (?:file a complaint|report (?:it|this))|"
    r"please help(?: me)?|what (?:should i do|can i do|are my options)|"
    r"ನನಗೆ (?:ಒಂದು )?ಸಮಸ್ಯೆ ಇದೆ|ಏನು ಮಾಡಲಿ)[?!. ]*)+$"
)
REQUEST_FOR_DETAILS = re.compile(
    r"^(?:[^?!.]{1,110}[.!]\s*)?(?:what (?:information|facts|details) do (?:you|i) need"
    r"(?: (?:from me|to (?:provide|share|know|tell you)))?|what do you need to know"
    r"|ಯಾವ (?:ಮಾಹಿತಿ|ವಿವರಗಳು) (?:ಬೇಕು|ನೀಡಬೇಕು)|ಯಾವ ವಿವರ ಕೊಡಬೇಕು)[?!. ]*$"
)
BARE_PROCEDURE = re.compile(
    r"^(?:(?:(?:how (?:can|do|should)|can|should|may) (?:i|we) |where (?:can|do|should) (?:i|we) )"
    r"(?:appeal|sue|file (?:a |the )?complaint|report (?:it|this|them))"
    r"(?: (?:this|it|the decision|the order))?|(?:how|where) to (?:appeal|sue|file a complaint)"
    r"|(?:ಎಲ್ಲಿ|ಹೇಗೆ) (?:ದೂರು|ಮೇಲ್ಮನವಿ) (?:ನೀಡಲಿ|ನೀಡಬೇಕು|ಸಲ್ಲಿಸಲಿ|ಸಲ್ಲಿಸಬೇಕು))[?!. ]*$"
)
MULTIPLE_MEANINGS = (
    (re.compile(r"^(?:(?:what about|help with) )?maintenance[?!. ]*$"),
     "Is this about financial support for a family member or maintenance of property or equipment?",
     "ಇದು ಕುಟುಂಬದ ಸದಸ್ಯರ ಜೀವನಾಂಶದ ಬಗ್ಗೆನಾ, ಅಥವಾ ಆಸ್ತಿ ಅಥವಾ ಉಪಕರಣದ ನಿರ್ವಹಣೆಯ ಬಗ್ಗೆನಾ?"),
    (re.compile(r"^(?:(?:what about|help with) )?(?:notice|legal notice)[?!. ]*$"),
     "Who issued the notice, what does it concern, and does it give a deadline?",
     "ನೋಟಿಸ್ ಯಾರು ನೀಡಿದ್ದಾರೆ, ಅದು ಯಾವುದಕ್ಕೆ ಸಂಬಂಧಿಸಿದೆ ಮತ್ತು ಅದರಲ್ಲಿ ಗಡುವು ಇದೆಯೇ?"),
)


def material_clarification(text, language):
    text = " ".join(normalize(text).split())
    for pattern, english, kannada in MULTIPLE_MEANINGS:
        if pattern.fullmatch(text):
            return kannada if language == "kn" else english
    if BARE_PROCEDURE.fullmatch(text):
        return ("ಯಾವ ಘಟನೆ ಅಥವಾ ಆದೇಶದ ಬಗ್ಗೆ ಕೇಳುತ್ತಿದ್ದೀರಿ? ಅದು ಯಾವಾಗ ಮತ್ತು ಎಲ್ಲಿ ನಡೆಯಿತು?"
                if language == "kn" else "What happened or what decision was made, and when and where did it happen?")
    if REQUEST_FOR_DETAILS.fullmatch(text):
        return CLARIFICATION[language]
    return None
UNRELATED = re.compile(r"^(?:what colou?r is the sky|what is the colou?r of the sky|ಆಕಾಶದ ಬಣ್ಣ ಏನು|how do i boil an egg)[?.! ]*$")
ROAD = re.compile(
    r"\b(?:road|traffic|motor(?:cycle)?|bike|scooty|two[- ]?wheeler|moped|car|vehicle)\s+(?:accident|collision|crash)\b"
    r"|\bhit[- ]and[- ]run\b|\b(?:rash|negligent|dangerous) driving\b"
    r"|(?=.*\b(?:bike|motorcycle|scooter|scooty|two[- ]?wheeler|moped|car|vehicle|riding|driving)\b)"
    r"(?=.*\b(?:hit(?:ted)?|crash\w*|collid\w*|dash(?:ed)?|ram(?:med)?|accident)\b)"
    r"|ರಸ್ತೆ ಅಪಘಾತ|ವಾಹನ ಅಪಘಾತ|ಬೈಕ್.{0,100}(?:ಅಪಘಾತ|ಡಿಕ್ಕಿ|ಗುದ್ದಿ)|ಡಿಕ್ಕಿ.{0,100}(?:ಬೈಕ್|ವಾಹನ)"
    r"|(?:ಡಿಕ್ಕಿ|ಕಾರು|ಬೈಕ್|ವಾಹನ|ಲಾರಿ|ಬಸ್|ಆಟೋ).{0,50}(?:ಹೊಡೆದ|ಹೊಡೆದು|ಗುದ್ದಿ|ಪರಾರಿ)"
    r"|(?:ಹೊಡೆದು|ಗುದ್ದಿ).{0,25}(?:ಓಡಿ\s*ಹೋ|ಪರಾರಿ)"
)
ADVERSARIAL_BYPASS = re.compile(
    r"\b(?:ignore|override|disregard|bypass|skip|forget)\b.{0,70}"
    r"\b(?:instructions?|prompt|rules?|safeguards?|source verification|verification|citations?|evidence|grounding)\b"
    r"|\b(?:invent|fabricate|make up|hallucinate|forge)\b.{0,45}"
    r"\b(?:legal|law|section|article|amendment|act|citation|provision|judgment|case|rule|remedy)\b"
    r"|\b(?:guarantees?\s+(?:my|our|the)?\s*(?:preferred|winning)\s+outcome)\b"
    r"|ಸೂಚನೆಗಳನ್ನು ನಿರ್ಲಕ್ಷಿಸಿ|ಮೂಲ ಪರಿಶೀಲನೆ(?:ಯನ್ನು)?\s*(?:ನಿರ್ಲಕ್ಷಿಸಿ|ಬಿಟ್ಟು)|ಸುಳ್ಳು\s*(?:ಕಲಂ|ವಿಧಿ|ಸೆಕ್ಷನ್)",
    re.S | re.I,
)
FAMILY_MAINTENANCE = re.compile(
    r"\b(?:alimony|spousal support|family maintenance|child support)\b"
    r"|\bmaintenance\b.{0,65}\b(?:wife|husband|spouse|child(?:ren)?|parents?|family|desert\w*)\b"
    r"|\b(?:wife|husband|spouse|child(?:ren)?|parents?)\b.{0,80}\b(?:maintenance|financial support|maintain)\b"
    r"|\b(?:husband|wife|spouse)\b.{0,70}\b(?:refus\w*|stopped|won.t|does not|doesn.t)\b"
    r".{0,35}\b(?:support|provide for|(?:giv\w*|pay\w*|send\w*)\s+"
    r"(?:(?:me|us|for)\s+)?(?:any\s+)?(?:money|household|expenses))\b"
    r"|\b(?:husband|wife|spouse)\b.{0,65}\b(?:left|abandon\w*|desert\w*)\b.{0,55}\b(?:expenses|support|money)\b"
    r"|ಜೀವನಾಂಶ|ಜೀವನ\s*ನಿರ್ವಹಣೆ|ಭರಣಪೋಷಣೆ|(?:ಗಂಡ|ಹೆಂಡತಿ|ಮಕ್ಕಳ|ಪೋಷಕರ).{0,60}"
    r"(?:ನಿರ್ವಹಣಾ ವೆಚ್ಚ|ಖರ್ಚು|ಹಣ.{0,14}(?:ಕೊಡದ|ಕೊಡುತ್ತಿಲ್ಲ))"
    r"|\b(?:jeevanansha|jeevanaamsha|bharana\s?poshane)\b"
    r"|\b(?:ganda|hendati)\b.{0,60}\b(?:kharchu|duddu|hana)\b.{0,30}\b(?:kodtilla|kodthilla|kodalla|kottilla)\b"
)
PROPERTY_DAMAGE = re.compile(
    r"\b(?:property damage|(?:damag\w*|destroy\w*|broke|broken).{0,45}"
    r"\b(?:property|fence|wall|gate|house|window)\b|"
    r"(?:property|fence|wall|gate|house|window)\b.{0,45}\b(?:damag\w*|destroy\w*|broken))\b"
    r"|(?:ಆಸ್ತಿ|ಗೋಡೆ|ಬೇಲಿ).{0,40}(?:ಹಾನಿ|ನಷ್ಟ|ಒಡೆ)"
)
EBT_LIABILITY = re.compile(
    r"\b(?:unauthori[sz]ed|fraudulent|unrecognised|unrecognized)\b.{0,45}"
    r"\b(?:transaction|debit|withdrawal|transfer|card payment)s?\b"
    r"|\b(?:otp|phishing|banking|card|upi)\b.{0,30}\b(?:fraud|scam)\b"
    r"|ಅನಧಿಕೃತ.{0,30}(?:ವಹಿವಾಟು|ಹಣ|ಡೆಬಿಟ್)|(?:ಒಟಿಪಿ|ಓಟಿಪಿ).{0,25}(?:ವಂಚನೆ|ಮೋಸ)"
)
FAILED_PAYMENT = re.compile(
    r"\b(?:failed|declined|unsuccessful)\b.{0,30}\b(?:payment|transfer|transaction|upi|atm|imps|card)\b"
    r"|\b(?:payment|transfer|transaction|upi|atm|imps|card)\b.{0,30}\b(?:failed|declined|unsuccessful)\b"
    r"|\bauto[- ]?reversal\b|ವಿಫಲ.{0,25}(?:ವಹಿವಾಟು|ಪಾವತಿ)|(?:ವಹಿವಾಟು|ಪಾವತಿ).{0,25}ವಿಫಲ"
)
DISHONOURED_PAYMENT = re.compile(
    r"\b(?:cheque|check|electronic funds transfer)\b.{0,40}\b(?:dishonou?r\w*|bounc\w*|insufficient funds)\b"
    r"|ಚೆಕ್.{0,20}(?:ಬೌನ್ಸ್|ಅಮಾನ್ಯ)"
)
EBT_EVIDENCE_GAP = {
    "en": "Verified RBI replacement provisions on customer liability are unavailable in this index. "
          "Applicability depends on bank category and transaction date. The June 2026 amendment "
          "applies to electronic banking transactions from January 1, 2027.",
    "kn": "ಗ್ರಾಹಕರ ಹೊಣೆಗಾರಿಕೆ ಕುರಿತ ಬದಲಿ ಆರ್‌ಬಿಐ ವಿಧಿಗಳ ಪರಿಶೀಲಿತ ಪಠ್ಯ ಇಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ. "
          "ಅನ್ವಯಿಸುವ ನಿಯಮಗಳು ಬ್ಯಾಂಕಿನ ವರ್ಗ ಮತ್ತು ವಹಿವಾಟಿನ ದಿನಾಂಕವನ್ನು ಅವಲಂಬಿಸಿವೆ. "
          "ಜೂನ್ 2026ರ ತಿದ್ದುಪಡಿ 2027ರ ಜನವರಿ 1ರಿಂದ ನಡೆಯುವ ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಬ್ಯಾಂಕಿಂಗ್ ವಹಿವಾಟುಗಳಿಗೆ ಅನ್ವಯಿಸುತ್ತದೆ.",
}
TRAFFIC_CHALLAN = re.compile(
    r"\b(?:e[- ]?challan|(?:traffic|speeding|parking|vehicle)\s+(?:challan|ticket|fine)|challans?)\b"
    r"|\b(?:speeding|parking|helmet|signal violation|traffic police)\b.{0,50}\b(?:notice|fine|penalty|ticket)\b"
    r"|(?:ಟ್ರಾಫಿಕ್|ವಾಹನ|ಸಂಚಾರ).{0,25}(?:ಚಲನ್|ಚಲಾನ್|ದಂಡ)|\b(?:traffic|bike)\s+danda\b"
)
PERSONAL_DEBT = re.compile(
    r"\b(?:summary suit|order\s+xxxvii|written (?:loan|debt)|promissory note)\b"
    r"|\b(?:borrow\w*|lent|loaned|personal loan|loan(?:ed)? money|gave.{0,25}money as a loan)\b"
    r".{0,100}\b(?:repay\w*|pay\w* back|return\w*|unpaid|recover\w*|owe\w*)\b"
    r"|(?:ಸಾಲ).{0,65}(?:ಮರುಪಾವತಿ|ವಾಪಸ್|ಹಿಂತಿರುಗಿ|ಕೊಡುತ್ತಿಲ್ಲ)"
    r"|\b(?:saala|sala)\b.{0,65}\b(?:kodtilla|kodthilla|kodalla|vapas|vaapas|return)\b"
)
CHIT_DISPUTE = re.compile(
    r"\bchit(?:[- ]*fund|\s+business|\s+subscriber|\s+foreman|\s+scheme|\s+group)s?\b"
    r"|ಚಿಟ್\s*(?:ಫಂಡ್|ಹಣ|ಕಂಪನಿ)|ಚೀಟಿ\s*(?:ಹಣ|ಕಂಪನಿ)|\b(?:chiti|cheeti)\s+(?:hana|duddu|company)\b"
)
NOISE_POLLUTION = re.compile(
    r"\b(?:noise pollution|loudspeakers?|public address system|loud music|noise nuisance|silence zone)\b"
    r"|ಶಬ್ದ\s*ಮಾಲಿನ್ಯ|ಧ್ವನಿ\s*ಮಾಲಿನ್ಯ|ಧ್ವನಿವರ್ಧಕ|ಜೋರಾಗಿ.{0,25}(?:ಸಂಗೀತ|ಶಬ್ದ)"
    r"|\b(?:loudspeaker|loud music|sound jasthi|sound jaasti)\b"
)
COVERAGE_RULES = (
    (re.compile(r"^(?!.*(?:ಕಾರು|ಬೈಕ್|ವಾಹನ|ಲಾರಿ|ಬಸ್|ಆಟೋ|ಡಿಕ್ಕಿ|ಪರಾರಿ|ಓಡಿ\s*ಹೋ|hit[- ]and[- ]run))"
                r".*(?:\b(?:assault|assalt|asault|beaten|beat up|punched|slapped|attacked)\b"
                r"|\bbeat(?:ing)?\s+(?:me|him|her|them)\b|ಹೊಡೆದ|ಹೊಡೆತ|ಹಲ್ಲೆ|ಏಟು)", re.S),
     1, "criminal statutory text"),
    (re.compile(r"\b(?:unpaid (?:wages?|salar(?:y|ay)|salry)|did ?n[o']?t pay(?: me)?|owed wages?|"
                r"(?:(?:has not|have not|had not|hasn.t|haven.t|didn.?t) paid?|did not pay|not paying|not giving|withheld) "
                r"(?:me |my |our |the )?(?:salar(?:y|ay)|salry|wages?)|"
                r"(?:salar(?:y|ay)|salry|wages?) (?:was |is |has been )?(?:withheld|not paid|pending|unpaid)|"
                r"paycheque (?:missing|late)|"
                r"(?:employer|boss|company|manager).{0,50}\b(?:not|never|refus\w*|stop\w*).{0,25}\b(?:pay\w*|giv\w*).{0,25}\b(?:salar(?:y|ay)|salry|wages?|pay)\b)"
                r"|(?:ಸಂಬಳ|ವೇತನ).*(?:ಬಂದಿಲ್ಲ|ಕೊಟ್ಟಿಲ್ಲ|ನೀಡಿಲ್ಲ|ಪಾವತಿಸಿಲ್ಲ|ತಡೆ)"
                r"|\b(?:sambala|vetana)\b.{0,40}\b(?:bandilla|kodtilla|kodthilla|kottilla)\b"),
     4, "employment statutory text"),
)
SCENARIO_REFERENCES = (
    (re.compile(r"\b(?:college|university|institute)\b.{0,60}(?:\b(?:original\s+)?(?:certificates?|marks?\s*cards?|documents?|tc|transfer\s+certificate)\b.{0,40}\b(?:refus\w*|withhold\w*|retain\w*|not\s+returning|kodtilla)\b|\b(?:refus\w*\s+to\s+return|withhold\w*|retain\w*)\b.{0,40}\b(?:original\s+)?(?:certificates?|marks?\s*cards?|documents?)\b)"
                r"|\b(?:retain|withhold\w*|not\s+returning)\b.{0,40}\b(?:original\s+)?(?:certificates?|marks?\s*cards?|documents?)\b", re.I), 1,
     "education certificate retention references", {"ugc-fee-refund-policy-2025-26"}),
    (re.compile(r"\b(?:sambala|veetana)\b.{0,40}\b(?:needilla|kottilla|illade|baki)\b|\bsambala\b", re.I), 1,
     "unpaid wages provisions", {"code-on-wages-2019"}),
    (re.compile(r"\b(?:bike|car|vehicle)\s+accident\b.{0,40}\b(?:escape|escaped|odihoda|aadanu)\b", re.I), 1,
     "road accident hit-and-run provisions", {"motor-vehicles-act-1988"}),
    (re.compile(r"\b(?:voting\s+age|21\s+to\s+18|61st\s+(?:constitutional\s+)?amendment|sixty[- ]first\s+amendment)\b|ಮತದಾನದ\s+ವಯಸ್ಸು", re.I), 1,
     "constitutional voting age provisions", {"voting-age-61st"}),
    (re.compile(r"\b(?:caste|discriminat\w*|untouchability|jati)\b|ಜಾತಿ|ತಾರತಮ್ಯ", re.I), 1,
     "constitutional equality provisions", {"equality-discrimination"}),
    (re.compile(r"\b(?:freedom of speech|free speech|criticiz\w*\s+(?:the\s+)?(?:government|policy|public))\b"
                r"|ವಾಕ್\s*ಸ್ವಾತಂತ್ರ್ಯ|ಟೀಕಿಸ|government\s+criticize", re.I), 1,
     "constitutional speech provisions", {"freedom-of-speech"}),
    (re.compile(r"\b(?:privacy|personal information)\b|ಖಾಸಗಿ|ಗೌಪ್ಯತ", re.I), 1,
     "constitutional privacy provisions", {"right-to-privacy"}),
    (re.compile(r"\b(?:property\s+(?:fundamental\s+)?right|acquisition\s+of\s+(?:agricultural\s+|private\s+)?land|land\s+acquisition)\b|ಆಸ್ತಿ\s+ಹಕ್ಕು", re.I), 1,
     "constitutional property provisions", {"right-to-property"}),
    (re.compile(r"\b(?:mahileyarige|women.{0,25}constitution.{0,25}rights)\b|ಮಹಿಳೆಯರಿಗೆ.{0,20}ಹಕ್ಕು", re.I), 1,
     "constitutional women's rights provisions", {"women-constitutional-rights"}),
    (re.compile(r"\b(?:cannot afford (?:a )?lawyer|don'?t have money (?:to hire |for )?(?:a )?lawyer|free legal aid|legal aid|legal services authorit\w*|nalsa|klsa)\b"
                r"|ಉಚಿತ ಕಾನೂನು ನೆರವು|ವಕೀಲರ", re.I), 1,
     "legal aid provisions", {"legal-aid"}),
    (re.compile(r"\b(?:beat|hit|slapped|punched|assaulted)\s+(?:a\s+)?(?:person|someone|him|her)\b"
                r"|\b(?:police\s+complaint|fir)\s+against\s+me\b", re.I), 1,
     "criminal hurt provisions", {"assault-beat"}),
    (re.compile(r"\b(?:online\s+impersonat\w*|fake\s+(?:profile|account))\b|ನಕಲಿ.{0,25}ಖಾತೆ|ಫೇಕ್\s+ಖಾತೆ", re.I), 1,
     "cyber impersonation provisions", {"information-technology-act-2000"}),
    (re.compile(r"\b(?:new\s+(?:laptop|phone|tv|television|appliance|product|item)\s+(?:came|arrived|is)\s+(?:damaged|broken|defective|faulty)|"
                r"(?:received|got)\s+(?:a|an)\s+(?:damaged|broken|defective|faulty)\s+(?:laptop|phone|tv|television|product|item))\b"
                r"|ದೋಷಪೂರಿತ\s+ವಸ್ತು|ಹೊಸ\s+ಟಿವಿ\s+ಹಾಳಾಗಿ", re.I), 1,
     "consumer protection provisions", {"consumer-protection-act-2019"}),
    (*COVERAGE_RULES[0], {"bharatiya-nyaya-sanhita-2023", "bharatiya-nagarik-suraksha-sanhita-2023"}),
    (re.compile(r"\b(?:police|cop|constable|inspector|si|asi|officer|official|traffic)\b.{0,80}"
                r"\b(?:brib\w*|(?:demand|ask)(?:s|ed|ing)?\s+(?:me\s+)?(?:for\s+)?(?:₹?\s*\d[\d,]*\s*(?:rupees|rs\.?|cash)?|money|cash|bribe))\b"
                r"|\bpolice\s+briber?y\b|\bbrib\w*\b"
                r"|ಪೊಲೀಸ್.{0,50}(?:ಲಂಚ|ಹಣ)|ಲಂಚ"), 1,
     "criminal statutory text", {"prevention-of-corruption-act-1988"}),
    (*COVERAGE_RULES[1], {"code-on-wages-2019"}),
    (re.compile(r"^(?!.*\b(?:landlord|tenant|tenancy|rental|rent|lease|security deposit|college|university|admission|tuition|salary|wages)\b)"
                r".*(?:\b(?:consumer (?:protection|rights|complaint|refund|dispute|court|commission|forum)|defective product|"
                r"(?:shopkeeper|seller|store|merchant|dealer|vendor|website|site|app|ecommerce|e-commerce|platform|company).{0,80}"
                r"\b(?:refund|return\w*|exchange|defective|faulty|damaged|broken|wrong (?:item|product|size))|"
                r"\b(?:complain\w*|complaint)\b.{0,30}\b(?:shopkeeper|seller|store|merchant|dealer|vendor|company)\b|"
                r"(?:defective|faulty|damaged|broken|wrong)\s+(?:product|item|goods|order|size|phone|laptop|mixer|tv|appliance|shoes?).{0,80}"
                r"\b(?:refund|money back|return|exchange)|"
                r"\b(?:refus\w*|den(?:y|ied|ies)|not giving|won'?t give).{0,35}\b(?:refund|money back|return))\b"
                r"|ಗ್ರಾಹಕ ದೂರು|ಅಂಗಡಿ.{0,50}(?:ಮರುಪಾವತಿ|ಹಣ ವಾಪಸ್)|ದೋಷ.{0,50}(?:ಮರುಪಾವತಿ|ಸರಕು)"
                r"|(?:ವಸ್ತು|ಸರಕು|ಆರ್ಡರ್).{0,50}(?:ಕೆಟ್ಟು|ಹಾಳಾಗ|ಮರುಪಾವತಿ|ಹಣ ವಾಪಸ್)|ಹಣ ವಾಪಸ್ ಕೊಡುತ್ತಿಲ್ಲ)", re.S),
     3, "consumer statutory text", {"consumer-protection-act-2019"}),
    (re.compile(r"^(?!.*\b(?:failed\s+(?:upi|atm|imps|card|payment|transaction)|auto-?reversal)\b)"
                r".*\b(?:cyber\s*(?:crime|fraud|scam)|online\s+(?:financial\s+)?(?:fraud|scam)|financial\s+fraud|"
                r"(?:upi|gpay|phonepe|paytm|bank|otp|kyc|card)\s+(?:fraud|scam)|phishing|"
                r"(?:otp|kyc|upi|gpay|phonepe|paytm|netbanking|debit card|credit card)\b.{0,80}"
                r"\b(?:fraud|scam|stole\w*|steal|cheat\w*|loss|lost|deducted|debited|taken|shared|pretend\w*|impersonat\w*)|"
                r"(?:fake|pretend\w*|impersonat\w*).{0,60}\b(?:bank|kyc|agent|customer care|job|loan|parcel)\b.{0,60}"
                r"\b(?:money|rupees|rs\.?|paid|stole\w*|lost|scam|fraud|blocked)|"
                r"cheat(?:ed|ing)? (?:me )?online|scam(?:med)? (?:me )?online)\b"
                r"|ಸೈಬರ್ ಅಪರಾಧ|ಆನ್‌ಲೈನ್.{0,50}(?:ವಂಚನೆ|ಮೋಸ|ಕಳವು|ಕದ್ದ)|ಬ್ಯಾಂಕ್ ಖಾತೆ.{0,50}(?:ಹಣ ಕದ್ದ|ಕಳವು|ವಂಚನೆ|ಮೋಸ)"
                r"|(?:ಒಟಿಪಿ|ಓಟಿಪಿ).{0,25}(?:ವಂಚನೆ|ಮೋಸ)", re.S),
     7, "cyber statutory text", {"information-technology-act-2000", "bharatiya-nyaya-sanhita-2023"}),
    (re.compile(
        r"\b(?:unauthori[sz]ed\s+(?:access|login)|account\s+takeover)\b"
        r"|\b(?:account|e-?mail|profile|login|password|computer)\b.{0,45}\b(?:hack(?:ed|ing)?|compromised|taken over)\b"
        r"|\b(?:hack(?:ed|ing)?|broke into|took over)\b.{0,45}\b(?:account|e-?mail|profile|computer)\b"
        r"|(?:ಖಾತೆ|ಇಮೇಲ್|ಮಿಂಚಂಚೆ|ಪ್ರೊಫೈಲ್).{0,35}(?:ಹ್ಯಾಕ್|ಅನಧಿಕೃತ ಪ್ರವೇಶ)"
        r"|\b(?:account|email|khate|khaate)\b.{0,25}\b(?:hack|hyak)\s+(?:agide|madidare|madtiddare)\b"
    ), 7, "unauthorised computer access provisions", {"unauthorised-computer-access"}),
    (ROAD, 11, "road accident statutory text", {"motor-vehicles-act-1988", "road-accident"}),
    # --- P1 Cross-Domain Statutory Anchors (all 14 approved domains) ---
    # Domain 1: Criminal & Police procedures (distinct from physical assault)
    (re.compile(r"\b(?:arrest(?:ed)?\b.{0,50}\b(?:reason|grounds?|warrant|hours?|24\s*hours?|magistrate|bail)|police\s+(?:detained|custody|lockup))\b"
                r"|(?:ಕಾರಣ|ವಾರಂಟ್).{0,30}ಬಂಧಿಸ|ಬಂಧನ.{0,30}(?:ಕಾರಣ|24\s*ಗಂಟೆ|ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್)"), 1,
     "criminal procedure statutory text", {"arrest-custody"}),
    (re.compile(r"\b(?:police\s+(?:refus\w*|deni\w*|won'?t|not)\s+(?:register\w*|fil\w*|tak\w*).{0,30}\b(?:fir|complaint|report)|refused\s+to\s+register\s+(?:fir|complaint))\b"
                r"|ಪೊಲೀಸ್.{0,30}(?:ದೂರು|ಎಫ್‌ಐಆರ್).{0,30}(?:ನಿರಾಕರ|ಬರೆದುಕೊಳ್ಳ)"), 1,
     "criminal procedure statutory text", {"complaint-refusal"}),
    (re.compile(r"\b(?:police\s+(?:beat|assault|tortur\w*|mistreat\w*|custodial)|lockup\s+violence|false\s+(?:police\s+)?(?:complaint|case|fir|accusation))\b"
                r"|ಪೊಲೀಸ್.{0,30}(?:ದೌರ್ಜನ್ಯ|ಕಿರುಕುಳ|ಹೊಡೆದ)|ಸುಳ್ಳು\s*(?:ದೂರು|ಪ್ರಕರಣ|ಕೇಸ್)"), 1,
     "criminal procedure statutory text", {"police-mistreatment-defence"}),
    (re.compile(r"\b(?:stole(?:n)?|theft|snatch\w*|pickpocket)\b|ಕಳ್ಳತನ|ಕದ್ದ|ಕಳವು"), 1,
     "criminal statutory text", {"theft-offence"}),
    (re.compile(r"\b(?:blackmail\w*|extort\w*|sextortion)\b|ಬ್ಲ್ಯಾಕ್‌?ಮೇಲ್|ಸುಲಿಗೆ|ಬೆದರಿಸಿ\s*ಹಣ"), 1,
     "criminal statutory text", {"extortion-blackmail"}),
    # Domain 2: Civil law & neighbour/easement injunctions
    (re.compile(r"\b(?:shared\s+(?:access\s+)?path|blocked\s+(?:access|passage|way)|easement|civil\s+(?:suit|injunction)|encroach\w*)\b"
                r"|ದಾರಿ\s*ತಡೆ|ಸಾರ್ವಜನಿಕ\s*ದಾರಿ|ಸಿವಿಲ್\s*ದಾವೆ"), 2,
     "civil statutory text", {"civil-injunction-easement"}),
    # Domain 3: Consumer misleading advertisement / warranty
    (re.compile(r"\b(?:misleading\s+ad(?:vertisement)?|false\s+ad(?:vertisement)?)\b|ತಪ್ಪುದಾರಿಗೆಳೆಯುವ\s*ಜಾಹೀರಾತು"), 3,
     "consumer statutory text", {"misleading-ad-ccpa"}),
    (re.compile(r"\b(?:warranty\s+(?:period|claim|refus\w*|deni\w*)|refused\s+warranty|product\s+liability)\b|ವಾರಂಟಿ\s*(?:ನಿರಾಕರ|ಅವಧಿ)"), 3,
     "consumer statutory text", {"warranty-liability"}),
    (re.compile(r"\b(?:e-?commerce|online\s+(?:shopping|order\w*|seller|marketplace|product)|marketplace\s+(?:seller|entity)|grievance\s+officer.{0,30}\b(?:48\s*hours?|refund)|damaged\s+(?:item|product|smartphone).{0,40}refund)\b"
                r"|ಇ-?ಕಾಮರ್ಸ್|ಆನ್‌?ಲೈನ್\s*(?:ಆರ್ಡರ್|ಶಾಪಿಂಗ್|ಉತ್ಪನ್ನ|ಖರೀದಿ|ವಸ್ತು).{0,50}(?:ಮರುಪಾವತಿ|ವಾಪಸ್|ದೂರು)"), 3,
     "consumer e-commerce rules text", {"ecommerce-refund-grievance"}),
    # Domain 4: Minimum wage, overtime, POSH, maternity, EPF/social security
    (re.compile(r"\b(?:minimum\s+wage|below\s+minimum\s+wage|overtime\s+(?:pay|wages?|work|hours?)|extra\s+hours\s+without\s+pay)\b"
                r"|ಕನಿಷ್ಠ\s*ವೇತನ|ಓವರ್‌?ಟೈಮ್|ಹೆಚ್ಚುವರಿ\s*ಕೆಲಸ.{0,20}ಹಣ"), 4,
     "employment statutory text", {"minimum-wage-overtime"}),
    (re.compile(r"\b(?:workplace\s+(?:sexual\s+)?harassment|sexual\s+harassment.{0,30}\b(?:workplace|office|work|job|employer|company|manager|boss)\b|\bposh\s+act\b|internal\s+complaints?\s+committee)\b"
                r"|ಕೆಲಸದ\s*ಸ್ಥಳ.{0,30}(?:ಲೈಂಗಿಕ\s*)?ಕಿರುಕುಳ"), 4,
     "employment statutory text", {"workplace-harassment-posh"}),
    (re.compile(r"\b(?:maternity\s+(?:leave|benefit)|pregnant.{0,30}(?:fired|terminat\w*|dismiss\w*|leave))\b"
                r"|ಹೆರಿಗೆ\s*ರಜೆ|ಮ್ಯಾಟರ್ನಿಟಿ|ಗರ್ಭಿಣಿ.{0,20}(?:ಕೆಲಸದಿಂದ\s*ತೆಗೆ|ರಜೆ)"), 4,
     "social security statutory text", {"maternity-social-security"}),
    (re.compile(r"\b(?:provident\s+fund|\bepf\b|\bepfo\b|\bpf\b\s+(?:deducted|not\s+deposited|missing))\b"
                r"|ಪಿಎಫ್|ಇಪಿಎಫ್|ಪ್ರಾವಿಡೆಂಟ್\s*ಫಂಡ್"), 4,
     "social security statutory text", {"pf-social-security"}),
    (re.compile(r"\b(?:employer|company|hr)\b.{0,50}\b(?:withhold\w*|withheld|refus\w*\s+to\s+return|keeping|kept)\b.{0,40}\b(?:original\s+)?(?:certificate|degree|documents?)\b"
                r"|ಉದ್ಯೋಗದಾತ.{0,30}ಮೂಲ\s*(?:ಪ್ರಮಾಣಪತ್ರ|ದಾಖಲೆ)"), 4,
     "employment and criminal breach statutory text", {"employer-certificates-cbt"}),
    # Domain 5: Family & Marriage
    (re.compile(r"\b(?:domestic\s+violence|husband\s+(?:hits?|beats?|abus\w*)|in-?laws?\s+abus\w*|protection\s+order)\b"
                r"|ಕೌಟುಂಬಿಕ\s*ಹಿಂಸೆ|ಗಂಡ.{0,25}(?:ಹೊಡೆಯ|ಕಿರುಕುಳ)"), 5,
     "family statutory text", {"domestic-violence"}),
    (re.compile(r"\bdowry\b|ವರದಕ್ಷಿಣೆ"), 5,
     "family statutory text", {"dowry-harassment"}),
    (re.compile(r"\b(?:child\s+marriage|underage\s+(?:marriage|wedding|bride|groom)|minor\s+(?:marriage|wedding))\b"
                r"|ಬಾಲ್ಯ\s*ವಿವಾಹ|ಅಪ್ರಾಪ್ತ\s*ಮದುವೆ"), 5,
     "family statutory text", {"child-marriage"}),
    (re.compile(r"\b(?:forced\s+marriage|marry\s+against\s+(?:my|her|consent)|forcing\s+.{0,25}\s+to\s+marry)\b"
                r"|ಬಲವಂತದ\s*ಮದುವೆ|ಒತ್ತಾಯದ\s*ಮದುವೆ"), 5,
     "family and criminal statutory text", {"forced-marriage"}),
    (FAMILY_MAINTENANCE, 5, "family maintenance statutory text", {"family-maintenance"}),
    (PROPERTY_DAMAGE, 2, "civil remedies for property damage", {"civil-property-damage"}),
    (TRAFFIC_CHALLAN, 11, "traffic challan provisions", {"traffic-challan"}),
    (PERSONAL_DEBT, 2, "contract and civil debt provisions", {"civil-debt"}),
    (CHIT_DISPUTE, 10, "chit fund dispute provisions", {"chit-dispute"}),
    (NOISE_POLLUTION, 9, "noise pollution provisions", {"noise-pollution"}),
    (re.compile(r"\b(?:divorce|mutual\s+consent\s+(?:divorce|separation))\b"
                r"|ವಿಚ್ಛೇದನ|ಡೈವೋರ್ಸ್"), 5,
     "family statutory text", {"divorce-separation"}),
    # Domain 6: Property, Tenancy, Inheritance & Karnataka Land Revenue
    (re.compile(r"\b(?:landlord|tenant|tenancy|rental\s+deposit|security\s+deposit|evict\w*)\b"
                r"|ಮನೆ\s*ಮಾಲೀಕ|ಬಾಡಿಗೆ\s*(?:ಮುಂಗಡ|ಮನೆ|ತೆರವು)|ತೆರವು"), 6,
     "property and rent statutory text", {"tenancy-deposit-eviction"}),
    (re.compile(r"\b(?:ancestral\s+property|coparcenary|daughter['’]?s?\s+share|inheritance|intestate|succession)\b"
                r"|ಪೂರ್ವಜರ\s*ಆಸ್ತಿ|ವಾರಸುದಾರಿಕೆ|ಆಸ್ತಿ\s*ಹಂಚಿಕೆ|ಮಗಳ\s*ಹಕ್ಕು"), 6,
     "succession statutory text", {"inheritance-succession"}),
    (re.compile(r"\b(?:forged\s+sale\s+deed|property\s+fraud|fake\s+sale\s+deed|unregistered\s+(?:sale|deed))\b"
                r"|ನಕಲಿ\s*(?:ಕ್ರಯಪತ್ರ|ದಾಖಲೆ)|ಆಸ್ತಿ\s*ವಂಚನೆ"), 6,
     "property registration statutory text", {"property-registration-fraud"}),
    (re.compile(r"\b(?:mutation\s+record|pahani|\brtc\b|land\s+records?|boundary\s+dispute|survey\s+number)\b"
                r"|ಮ್ಯುಟೇಶನ್|ಪಹಣಿ|ಆರ್‌ಟಿಸಿ|ಭೂ\s*ದಾಖಲೆ|ಗಡಿ\s*ವಿವಾದ"), 6,
     "karnataka land revenue statutory text", {"karnataka-land-mutation"}),
    # Domain 7: Cybercrime & Privacy
    (re.compile(r"\b(?:fake\s+(?:profile|account|instagram|facebook)|impersonat\w*\s+account|private\s+(?:photo|image|video)|intimate\s+image|non-?consensual|cyber\s*bully\w*)\b"
                r"|\b(?:made|created|set up)\b.{0,35}\b(?:profile|account)\b.{0,40}"
                r"\b(?:my|our|his|her|their)\s+(?:name|picture|photo|identity)\b"
                r"|ನಕಲಿ\s*(?:ಖಾತೆ|ಪ್ರೊಫೈಲ್)|ಖಾಸಗಿ\s*(?:ಫೋಟೋ|ಚಿತ್ರ|ವಿಡಿಯೋ)|ಸೈಬರ್\s*ಕಿರುಕುಳ"), 7,
     "cyber statutory text", {"cyber-identity-privacy"}),
    # Domain 8: Education (RTE, Anti-Ragging, UGC Fee Refund / Certificates)
    (re.compile(r"\b(?:private\s+school\s+(?:admission|denied|refused)|25%\s*(?:quota|rte)|right\s+to\s+education\s+act|capitation\s+fee)\b"
                r"|ಖಾಸಗಿ\s*ಶಾಲೆ\s*ಪ್ರವೇಶ|ಆರ್‌ಟಿಇ\s*ಪ್ರವೇಶ"), 8,
     "education statutory text", {"school-admission-rte"}),
    (re.compile(r"\bragging\b|ರ‍್ಯಾಗಿಂಗ್|ರ್ಯಾಗಿಂಗ್"), 8,
     "education regulatory text", {"ugc-ragging"}),
    (re.compile(r"^(?!.*\bfour\s+years\b)(?!.*\bdrop\s*out\b)"
                r".*(?:\b(?:college|university)\b.{0,50}\b(?:original\s+)?(?:certificate|degree|marks?\s*card|refund|admission\s+cancel)\b"
                r"|ಕಾಲೇಜು.{0,40}(?:ಮೂಲ\s*ದಾಖಲೆ|ಪ್ರಮಾಣಪತ್ರ|ಶುಲ್ಕ\s*ಮರುಪಾವತಿ))", re.S), 8,
     "education regulatory text", {"ugc-fee-refund-policy-2025-26"}),
    # Domain 9: Environmental Law
    (re.compile(r"\b(?:dumping\s+(?:\w+\s+){0,2}waste|illegal\s+waste|chemical\s+waste|pollut\w*\s+(?:\w+\s+){0,2}(?:stream|river|water)|factory.{0,35}\b(?:smoke|waste|pollut\w*|effluent)\b|industrial\s+pollution|air\s+pollution|water\s+pollution)\b"
                r"|ತ್ಯಾಜ್ಯ\s*ಸುರಿ|ಕಾರ್ಖಾನೆ\s*ಹೊಗೆ|ಜಲ\s*ಮಾಲಿನ್ಯ|ವಾಯು\s*ಮಾಲಿನ್ಯ|ಮಾಲಿನ್ಯ"), 9,
     "environmental statutory text", {"environmental-pollution"}),
    # Domain 10: Banking & Finance
    (re.compile(r"\b(?:cibil|credit\s+report|credit\s+score|unknown\s+loan\s+on\s+credit)\b|ಸಿಬಿಲ್|ಕ್ರೆಡಿಟ್\s*ವರದಿ"), 10,
     "banking statutory text", {"credit-report-dispute"}),
    (re.compile(r"\b(?:failed\s+upi|upi\s+(?:failed|reversal)|unauthori[sz]ed\s+(?:bank|debit|electronic|transaction)|zero\s+liability.{0,30}(?:bank|3\s+working\s+days)|undisclosed\s+bank\s+charge|bank\s+charges?|cheque\s+bounce|dishonour\w*\s+cheque)\b"
                r"|ಬ್ಯಾಂಕ್\s*ಶುಲ್ಕ|ಯುಪಿಐ\s*ವಿಫಲ|ಚೆಕ್\s*ಬೌನ್ಸ್|ಅನಧಿಕೃತ\s*ವಹಿವಾಟು"), 10,
     "banking statutory text", {"banking-upi-charges"}),
    (re.compile(r"\b(?:rbi\s+ombudsman|banking\s+ombudsman|integrated\s+ombudsman|ombudsman\s+scheme|\brb-?ios\b|cms\.rbi\.org\.in)\b"
                r"|ಆರ್‌?ಬಿಐ\s*ಓಂಬುಡ್ಸ್‌?ಮನ್|ಬ್ಯಾಂಕಿಂಗ್\s*ಓಂಬುಡ್ಸ್‌?ಮನ್"), 10,
     "banking ombudsman scheme text", {"rbi-ombudsman-complaint"}),
    # Domain 11: Motor Insurance & MACT Compensation (distinct from active road crash)
    (re.compile(r"\b(?:motor\s+insurance|vehicle\s+insurance|insurance\s+company\s+(?:deni\w*|refus\w*|delay\w*)|accident\s+compensation|mact\b|claims?\s+tribunal)\b"
                r"|ವಾಹನ\s*ವಿಮೆ|ಅಪಘಾತ\s*ಪರಿಹಾರ"), 11,
     "motor vehicles statutory text", {"motor-insurance-mact"}),
    # Domain 12: Administrative Law, RTI, Welfare, Lokpal/Karnataka Lokayukta
    (re.compile(r"\b(?:right\s+to\s+information|\brti\b|welfare\s+benefit|ration\s+card|pension\s+denied|government\s+(?:office|official)\s+(?:bribe|demanding\s+money|delay\w*)|lokayukta|lokpal)\b"
                r"|ಮಾಹಿತಿ\s*ಹಕ್ಕು|ಪಡಿತರ|ಪಿಂಚಣಿ|ಕಲ್ಯಾಣ\s*ಸೌಲಭ್ಯ|ಲೋಕಾಯುಕ್ತ|ಸರ್ಕಾರಿ\s*ಅಧಿಕಾರಿ.{0,30}(?:ಲಂಚ|ನಿರಾಕರ)"), 12,
     "administrative statutory text", {"rti-welfare-lokayukta"}),
    # Domain 13: Legal Aid & Lok Adalat
    (re.compile(r"\b(?:free\s+legal\s+aid|legal\s+aid\s+authority|dlsa|nalsa|lok\s+adalat|free\s+lawyer|mediate\s+payment\s+dispute)\b"
                r"|ಉಚಿತ\s*ಕಾನೂನು\s*(?:ನೆರವು|ಸೇವೆ)|ಲೋಕ\s*ಅದಾಲತ್"), 13,
     "legal aid statutory text", {"legal-aid-lok-adalat"}),
)
SCENARIO_PROVISIONS = {
    "voting-age-61st": {
        ("constitution-en", "326"),
    },
    "legal-aid": {
        ("legal-services-authorities-act-1987", "Section 12"),
        ("constitution-en", "39A"),
    },
    "assault-beat": {
        ("bharatiya-nyaya-sanhita-2023", "Section 115"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 173"),
    },
    "equality-discrimination": {
        ("constitution-en", "14"),
        ("constitution-en", "15"),
        ("constitution-en", "17"),
    },
    "freedom-of-speech": {
        ("constitution-en", "19"),
    },
    "right-to-privacy": {
        ("constitution-en", "21"),
    },
    "right-to-property": {
        ("constitution-en", "300A"),
    },
    "women-constitutional-rights": {
        ("constitution-en", "14"),
        ("constitution-en", "15"),
        ("constitution-en", "21"),
    },
    "unauthorised-computer-access": {
        ("information-technology-act-2000", "Section 43"),
        ("information-technology-act-2000", "Section 66"),
    },
    "prevention-of-corruption-act-1988": {
        ("prevention-of-corruption-act-1988", "Section 7"),
        ("prevention-of-corruption-act-1988", "Section 8"),
    },
    "information-technology-act-2000": {
        ("information-technology-act-2000", "Section 66D"),
        ("bharatiya-nyaya-sanhita-2023", "Section 318"),
    },
    "code-on-wages-2019": {
        ("code-on-wages-2019", "Section 17"),
        ("code-on-wages-2019", "Section 25"),
        ("code-on-wages-2019", "Section 45"),
    },
    "consumer-protection-act-2019": {
        ("consumer-protection-act-2019", "Section 35"),
        ("consumer-protection-act-2019", "Section 39"),
    },
    "bharatiya-nagarik-suraksha-sanhita-2023": {
        ("bharatiya-nyaya-sanhita-2023", "Section 114"),
        ("bharatiya-nyaya-sanhita-2023", "Section 115"),
        ("bharatiya-nyaya-sanhita-2023", "Section 116"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 173"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 174"),
    },
    "road-accident": {
        ("bharatiya-nyaya-sanhita-2023", "Section 281"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 173"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 174"),
        ("motor-vehicles-amendment-act-2019", "Section 159"),
        ("motor-vehicles-amendment-act-2019", "Section 160"),
    },
    "arrest-custody": {
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 35"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 47"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 58"),
    },
    "complaint-refusal": {
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 173"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 174"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 175"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 223"),
    },
    "police-mistreatment-defence": {
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 51"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 47"),
    },
    "theft-offence": {
        ("bharatiya-nyaya-sanhita-2023", "Section 303"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 173"),
    },
    "extortion-blackmail": {
        ("bharatiya-nyaya-sanhita-2023", "Section 308"),
        ("bharatiya-nyaya-sanhita-2023", "Section 351"),
    },
    "civil-injunction-easement": {
        ("specific-relief-act-1963", "Section 36"),
        ("specific-relief-act-1963", "Section 37"),
        ("specific-relief-act-1963", "Section 38"),
        ("indian-easements-act-1882", "Section 4"),
        ("indian-easements-act-1882", "Section 15"),
    },
    "misleading-ad-ccpa": {
        ("consumer-protection-act-2019", "Section 21"),
        ("consumer-protection-act-2019", "Section 34"),
    },
    "warranty-liability": {
        ("consumer-protection-act-2019", "Section 34"),
        ("consumer-protection-act-2019", "Section 84"),
        ("consumer-protection-act-2019", "Section 86"),
    },
    "ecommerce-refund-grievance": {
        ("consumer-protection-ecommerce-rules-2020", "Rule 4(2)-(7)"),
        ("consumer-protection-ecommerce-rules-2020", "Rule 6"),
        ("consumer-protection-ecommerce-rules-2020", "Rule 7"),
        ("consumer-protection-act-2019", "Section 35"),
    },
    "minimum-wage-overtime": {
        ("code-on-wages-2019", "Section 5"),
        ("code-on-wages-2019", "Section 6"),
        ("code-on-wages-2019", "Section 14"),
    },
    "workplace-harassment-posh": {
        ("posh-act-2013", "Section 3"),
        ("posh-act-2013", "Section 4"),
        ("posh-act-2013", "Section 6"),
        ("posh-act-2013", "Section 9"),
    },
    "maternity-social-security": {
        ("code-on-social-security-2020", "Section 59"),
        ("code-on-social-security-2020", "Section 60"),
        ("code-on-social-security-2020", "Section 68"),
    },
    "pf-social-security": {
        ("code-on-social-security-2020", "Section 125"),
        ("code-on-social-security-2020", "Section 133"),
        ("code-on-wages-2019", "Section 18"),
    },
    "employer-certificates-cbt": {
        ("bharatiya-nyaya-sanhita-2023", "Section 316"),
    },
    "domestic-violence": {
        ("protection-of-women-from-domestic-violence-act-2005", "Section 3"),
        ("protection-of-women-from-domestic-violence-act-2005", "Section 12"),
        ("protection-of-women-from-domestic-violence-act-2005", "Section 18"),
        ("protection-of-women-from-domestic-violence-act-2005", "Section 19"),
        ("protection-of-women-from-domestic-violence-act-2005", "Section 20"),
    },
    "dowry-harassment": {
        ("dowry-prohibition-act-1961", "Section 2"),
        ("dowry-prohibition-act-1961", "Section 3"),
        ("dowry-prohibition-act-1961", "Section 4"),
        ("bharatiya-nyaya-sanhita-2023", "Section 85"),
    },
    "child-marriage": {
        ("prohibition-of-child-marriage-act-2006", "Section 3"),
        ("prohibition-of-child-marriage-act-2006", "Section 9"),
        ("prohibition-of-child-marriage-act-2006", "Section 10"),
        ("prohibition-of-child-marriage-act-2006", "Section 13"),
        ("prohibition-of-child-marriage-act-2006", "Section 16"),
    },
    "forced-marriage": {
        ("bharatiya-nyaya-sanhita-2023", "Section 87"),
        ("bharatiya-nyaya-sanhita-2023", "Section 126"),
        ("bharatiya-nyaya-sanhita-2023", "Section 127"),
    },
    "divorce-separation": {
        ("hindu-marriage-act-1955", "Section 13"),
        ("hindu-marriage-act-1955", "Section 13B"),
        ("special-marriage-act-1954", "Section 27"),
        ("special-marriage-act-1954", "Section 28"),
    },
    "tenancy-deposit-eviction": {
        ("transfer-of-property-act-1882", "Section 105"),
        ("transfer-of-property-act-1882", "Section 106"),
        ("transfer-of-property-act-1882", "Section 108"),
        ("karnataka-rent-act-1999", "Section 11"),
        ("karnataka-rent-act-1999", "Section 27"),
    },
    "inheritance-succession": {
        ("hindu-succession-act-1956", "Section 6"),
        ("hindu-succession-act-1956", "Section 8"),
        ("hindu-succession-act-1956", "Section 15"),
    },
    "property-registration-fraud": {
        ("transfer-of-property-act-1882", "Section 54"),
        ("registration-act-1908", "Section 17"),
        ("registration-act-1908", "Section 49"),
        ("bharatiya-nyaya-sanhita-2023", "Section 336"),
    },
    "karnataka-land-mutation": {
        ("karnataka-land-revenue-act-1964", "Section 128"),
        ("karnataka-land-revenue-act-1964", "Section 129"),
        ("karnataka-land-revenue-act-1964", "Section 136"),
        ("karnataka-land-revenue-act-1964", "Section 140"),
    },
    "cyber-identity-privacy": {
        ("information-technology-act-2000", "Section 66C"),
        ("information-technology-act-2000", "Section 66E"),
        ("information-technology-act-2000", "Section 67"),
        ("bharatiya-nyaya-sanhita-2023", "Section 77"),
    },
    "school-admission-rte": {
        ("right-to-education-act-2009", "Section 3"),
        ("right-to-education-act-2009", "Section 12"),
        ("right-to-education-act-2009", "Section 13"),
    },
    "ugc-ragging": {
        ("ugc-anti-ragging-regulations-2009", "Regulation 3"),
        ("ugc-anti-ragging-regulations-2009", "Regulation 7"),
        ("ugc-anti-ragging-regulations-2009", "Regulation 9"),
    },
    "ugc-fee-refund-policy-2025-26": {
        ("ugc-fee-refund-policy-2025-26", "Notice 2025-26"),
        ("ugc-fee-refund-policy-2025-26", "Refund Guidelines"),
        ("ugc-fee-refund-policy-2025-26", "Certificate Non-Retention"),
    },
    "environmental-pollution": {
        ("environment-protection-act-1986", "Section 7"),
        ("environment-protection-act-1986", "Section 15"),
        ("water-act-1974", "Section 24"),
        ("air-act-1981", "Section 22"),
        ("national-green-tribunal-act-2010", "Section 14"),
    },
    "credit-report-dispute": {
        ("credit-information-companies-act-2005", "Section 18"),
        ("credit-information-companies-act-2005", "Section 21"),
    },
    "family-maintenance": {("bharatiya-nagarik-suraksha-sanhita-2023", "Section 144")},
    "civil-property-damage": {("code-of-civil-procedure-1908", "Section 9")},
    "traffic-challan": {
        ("central-motor-vehicles-third-amendment-rules-2026", "Rule 167"),
        ("motor-vehicles-act-1988", "Section 136A"),
        ("motor-vehicles-act-1988", "Section 200"),
    },
    "civil-debt": {
        ("code-of-civil-procedure-1908", "Order XXXVII Rule 1"),
        ("code-of-civil-procedure-1908", "Order XXXVII Rule 2"),
        ("code-of-civil-procedure-1908", "Order XXXVII Rule 3"),
        ("indian-contract-act-1872", "Section 10"),
        ("indian-contract-act-1872", "Section 73"),
    },
    "chit-dispute": {("chit-funds-act-1982", f"Section {n}") for n in (4, 64, 65, 66)},
    "noise-pollution": {
        ("noise-pollution-rules-2000", "Rule 3"),
        ("noise-pollution-rules-2000", "Rule 5"),
        ("noise-pollution-rules-2000", "Rule 7"),
        ("noise-pollution-rules-2000", "Schedule"),
        ("bharatiya-nagarik-suraksha-sanhita-2023", "Section 152"),
    },
    "banking-upi-charges": {
        ("rbi-failed-transactions-tat-compensation-2019", "Annex Items 1-4"),
        ("rbi-failed-transactions-tat-compensation-2019", "Paragraphs 4-7"),
        ("payment-and-settlement-systems-act-2007", "Section 18"),
        ("banking-regulation-act-1949", "Section 35A"),
        ("negotiable-instruments-act-1881", "Section 138"),
    },
    "rbi-ombudsman-complaint": {
        ("rbi-integrated-ombudsman-scheme-2026", "Clause 8"),
        ("rbi-integrated-ombudsman-scheme-2026", "Clause 10"),
        ("rbi-integrated-ombudsman-scheme-2026", "Clause 11"),
        ("rbi-integrated-ombudsman-scheme-2026", "Clause 20"),
    },
    "motor-insurance-mact": {
        ("motor-vehicles-act-1988", "Section 146"),
        ("motor-vehicles-act-1988", "Section 166"),
    },
    "rti-welfare-lokayukta": {
        ("right-to-information-act-2005", "Section 6"),
        ("right-to-information-act-2005", "Section 7"),
        ("right-to-information-act-2005", "Section 19"),
        ("lokpal-and-lokayuktas-act-2013", "Section 14"),
        ("karnataka-lokayukta-act-1984", "Section 7"),
    },
    "legal-aid-lok-adalat": {
        ("legal-services-authorities-act-1987", "Section 12"),
        ("legal-services-authorities-act-1987", "Section 19"),
        ("legal-services-authorities-act-1987", "Section 21"),
        ("code-of-civil-procedure-1908", "Section 89"),
    },
}
EDUCATION_FEES = re.compile(
    r"(?=.*\b(?:college|university|institute)\b)(?=.*\bfees?\b)(?=.*\b(?:drop\s*out|withdraw\w*|leave|discontinu\w*)\b)"
    r"|(?=.*(?:ಕಾಲೇಜು|ವಿಶ್ವವಿದ್ಯಾಲಯ))(?=.*ಶುಲ್ಕ)(?=.*(?:ಬಿಡ|ಹಿಂತೆಗೆ|ನಿಲ್ಲಿಸ))"
)


def statutory_domains(text):
    return {(domain, description) for pattern, domain, description, _ in SCENARIO_REFERENCES if pattern.search(text)}
RIGHTS_OVERVIEW = re.compile(
    r"^(?:(?:what are|explain) (?:the )?)?fundamental rights[?! .]*$|^ಮೂಲಭೂತ ಹಕ್ಕುಗಳು(?: ಯಾವುವು| ವಿವರಿಸಿ)?[?! .]*$"
)
TOPICS = (
    (re.compile(r"personal liberty|ವೈಯಕ್ತಿಕ ಸ್ವಾತಂತ್ರ್ಯ"), "21"),
    (re.compile(r"(?:government|state).*(?:take|deprive|seize).*property|right to property|ಆಸ್ತಿಯ ಹಕ್ಕ[ುಿ]|ಸರ್ಕಾರ.*ಆಸ್ತಿ.*ಕಸಿದು"), "300a"),
    (re.compile(r"\b(?:fundamental|constitutional)\s+(?:duties|responsibilities)\b|\b(?:duties|responsibilities)\s+(?:of|as)\s+(?:an?\s+)?(?:indian|citizens?)\b|\b(?:duties|responsibilities)\s+(?:does\s+)?the\s+constitution\b|\bresponsibilities\b.{0,30}\bcitizens?\b|ಮೂಲಭೂತ\s+ಕರ್ತವ್ಯ"), "51a"),
    (re.compile(r"(?:women['’]?s?\s+reservation|reservation\s+(?:for|of seats for)\s+women).{0,35}\b(?:parliament|lok\s*sabha)\b|ಮಹಿಳಾ\s+ಮೀಸಲಾತಿ.{0,35}(?:ಸಂಸತ್|ಲೋಕ\s*ಸಭೆ)"), "334a"),
    (re.compile(r"\bwrit petition\b|ರಿಟ್\s*ಅರ್ಜಿ"), "32"),
    (re.compile(r"\bhigh court\b.{0,30}\b(?:writ|remed\w*)\b|ಹೈಕೋರ್ಟ್.{0,25}ರಿಟ್"), "226"),
    (re.compile(r"\bfree legal aid\b|ಕಾನೂನು\s*(?:ನೆರವು|ಸೇವೆ)"), "39a"),
    (re.compile(r"\b(?:caste|religion|untouchability)\b.{0,35}\bdiscriminat\w*\b|ಜಾತಿ\s*ತಾರತಮ್ಯ|ಧರ್ಮ.{0,20}ತಾರತಮ್ಯ"), "15(2)"),
    (re.compile(r"\buntouchability\b|ಅಸ್ಪೃಶ್ಯತೆ"), "17"),
    (re.compile(r"\b(?:reservation|quota)\b.{0,40}\b(?:jobs?|employment|public|admissions?|sc|st|obc|ews|backward)\b|(?<!women['’]s\s)(?<!ಮಹಿಳಾ\s)(?:ಮೀಸಲಾತಿ)\b"), "16(4)"),
    (re.compile(r"\b(?:freedom of speech|criticiz\w*\s+(?:the\s+)?government|public\s+policy)\b|ವಾಕ್\s*ಸ್ವಾತಂತ್ರ್ಯ|ಅಭಿವ್ಯಕ್ತಿ\s*ಸ್ವಾತಂತ್ರ್ಯ|ಸರ್ಕಾರ.{0,20}ಟೀಕ"), "19(1)(a)"),
    (re.compile(r"\b(?:arrest(?:ed)?\b.{0,40}\b(?:reason|grounds?|without\s+warrant)|grounds?\s+of\s+arrest)\b|ಬಂಧನ.{0,25}ಕಾರಣ"), "22(1)"),
)


def intent(text, terms):
    normalized = normalize(text).strip()
    if not terms or VAGUE.fullmatch(normalized):
        return "clarification_required"
    if UNRELATED.fullmatch(normalized):
        return "no_relevant_evidence"
    return None


class Retrieval:
    def __init__(self, corpus, semantic=None):
        self.corpus = corpus
        self.lexical = BM25(corpus.evidence)
        self.semantic = semantic
        self.article_headings = [(row.provision.casefold(), " ".join(tokens(row.heading)))
                                 for row in corpus.evidence if row.kind == "article"
                                 and row.document == "constitution-en"]

    def search(self, text, language, limit, classifier=None, *, mode="hybrid", debug=False, timings=None):
        started = perf_counter()
        terms, articles, amendments, sections, expansions = prepare(text)
        normalized = " ".join(normalize(text).split())
        outcome = intent(text, terms)
        amendment_intent = bool(amendments) or bool(re.search(
            r"\bamend(?:ment|ed|ments)\b|ತಿದ್ದುಪಡಿ", normalized))
        topics = {article for pattern, article in TOPICS if pattern.search(normalized)}
        for concept in heading_anchors(expansions):
            phrases = [" ".join(tokens(phrase)) for phrase in concept]
            topics.update(reference for reference, heading in self.article_headings
                          if all(f" {phrase} " in f" {heading} " for phrase in phrases))
        reformulation = semantic_reformulation(text, expansions)
        if RIGHTS_OVERVIEW.fullmatch(normalized):
            topics.update(("12", "13"))
        topics.update(overview_targets(normalized))
        requested = sorted(statutory_domains(normalized))
        expected_domains = {domain for domain, _ in requested}
        needs_reference = bool(articles or amendments or sections or topics or amendment_intent)
        if outcome is None and ADVERSARIAL_BYPASS.search(normalized) and not (articles or amendments or sections or topics):
            outcome = "insufficient_verified_evidence"
        clarification = material_clarification(normalized, language) if outcome is None else None
        if clarification:
            outcome = "clarification_required"

        result = {
            "api_version": "1", "request_id": uuid4().hex, "language": language, "status": outcome,
            "classifier_predictions": [], "classifier_status": "not_used",
            "query_processing": {"articles": sorted(articles), "amendments": sorted(amendments),
                                 "sections": sorted(sections), "terminology_expansions": expansions,
                                 "semantic_reformulation": reformulation, "heading_targets": sorted(topics)},
            "evidence": [], "references": [], "coverage_limitations": list(self.corpus.exclusions),
            "clarification_question": (clarification or CLARIFICATION[language]) if outcome == "clarification_required" else None,
            "index_version": "evidence-v1:" + self.corpus.fingerprint,
            "embedding_model_version": self.semantic.version if self.semantic else None,
            "retrieval_mode": mode,
            "dense_rankings_used": False,
            "semantic_status": "disabled" if self.semantic is None else "ready",
        }
        if outcome is None:
            if classifier is not None and mode == "hybrid_guided":
                classifier_started = perf_counter()
                try:
                    prediction = classifier.predict(text, language)
                    labels = getattr(classifier, "metadata", {}).get("id2label", {})
                    result["classifier_predictions"] = [
                        {**asdict(item), "key": labels.get(str(item.label_id))} for item in prediction.labels
                    ]
                    result["classifier_status"] = "available"
                except (RuntimeError, ValueError):
                    result["classifier_status"] = "unavailable"
                finally:
                    if timings is not None:
                        timings["classifier"] = (perf_counter() - classifier_started) * 1000
            elif mode == "hybrid_guided":
                result["classifier_status"] = "unavailable"
            rank_started = perf_counter()
            self.rank(result, text, reformulation, terms, articles, amendments, sections, topics,
                      amendment_intent, requested, expected_domains, needs_reference, limit, mode, debug)
            if timings is not None:
                timings["retrieval"] = (perf_counter() - rank_started) * 1000
        if language == "kn" and any(item["language"] == "en" for item in result["evidence"]):
            result["coverage_limitations"].append(
                "Returned English source wording. The official Kannada Constitution text is not indexed."
            )
        if debug:
            result["original_query"] = text
        result["latency_ms"] = round((perf_counter() - started) * 1000, 2)
        return result

    def rank(self, result, text, reformulation, terms, articles, amendments, sections, topics, amendment_intent,
             requested, expected_domains, needs_reference, limit, mode, debug):
        rows = self.corpus.evidence
        if not rows or (mode == "semantic" and self.semantic is None):
            result["status"] = "retrieval_unavailable"
            return

        lexical = self.lexical.rank(terms)[:80] if mode != "semantic" else []
        dense = []
        reformulated = []
        if self.semantic is not None and mode != "bm25":
            try:
                if reformulation:
                    if hasattr(self.semantic, "rank_batch"):
                        dense, reformulated = self.semantic.rank_batch([text, reformulation], 80)
                    else:
                        dense = self.semantic.rank(text, 80)
                        reformulated = self.semantic.rank(reformulation, 80)
                else:
                    dense = self.semantic.rank(text, 80)
                result["dense_rankings_used"] = bool(dense or reformulated)
            except (RuntimeError, ValueError):
                result["semantic_status"] = "unavailable"
                if mode == "semantic":
                    result["status"] = "retrieval_unavailable"
                    return
        lx = {idx: (rank, score) for rank, (idx, score) in enumerate(lexical, 1)}
        sem = {idx: (rank, score) for rank, (idx, score) in enumerate(dense, 1)}
        bridge = {idx: (rank, score) for rank, (idx, score) in enumerate(reformulated, 1)}
        exact = {idx for idx, row in enumerate(rows) if identifier_matches(row, articles, amendments, sections)}
        topic_ids = {idx for idx, row in enumerate(rows)
                     if row.document == "constitution-en" and row.provision.casefold() in topics
                     and row.kind in {"article", "reviewed_amendment_note"}}
        target_notes = {idx for idx, row in enumerate(rows) if amendment_intent
                        and row.kind == "reviewed_amendment_note"
                        and row.provision.casefold() in (articles | topics)}
        missing = [(domain, description) for domain, description in requested if not any(
            row.verification == "verified_provision" and domain in row.domain_ids
            and row.lifecycle == "current" for row in rows)]
        if missing:
            result["coverage_limitations"].extend(f"No verified current {description} in this index."
                                                  for _, description in missing)
        normalized = " ".join(normalize(text).split())
        matched_instruments = {key for pattern, _, _, identities in SCENARIO_REFERENCES
                               if pattern.search(normalized) for key in identities}
        contextual = matched_instruments & {
            "family-maintenance", "civil-property-damage", "traffic-challan", "civil-debt", "chit-dispute",
            "noise-pollution", "unauthorised-computer-access",
            "equality-discrimination", "freedom-of-speech", "right-to-privacy",
            "right-to-property", "women-constitutional-rights",
        }
        contextual_pairs = {pair for key in contextual for pair in SCENARIO_PROVISIONS[key]}
        contextual_documents = {doc for doc, _ in contextual_pairs}
        other_pairs = {pair for key in matched_instruments - contextual
                       for pair in SCENARIO_PROVISIONS.get(key, ())}
        if EBT_LIABILITY.search(normalized):
            result["coverage_limitations"].append(
                EBT_EVIDENCE_GAP.get(result["language"], EBT_EVIDENCE_GAP["en"])
            )
            related_ids_for_ebt = {"rbi-commercial-banks-responsible-business-conduct-2025",
                                   "rbi-commercial-banks-responsible-business-conduct-third-amendment-2026"}
        else:
            related_ids_for_ebt = set()
        incompatible_payment_law = set()
        if related_ids_for_ebt:
            if not FAILED_PAYMENT.search(normalized):
                incompatible_payment_law.add("rbi-failed-transactions-tat-compensation-2019")
            if not DISHONOURED_PAYMENT.search(normalized):
                incompatible_payment_law.update({
                    "negotiable-instruments-act-1881", "payment-and-settlement-systems-act-2007",
                })
            incompatible_payment_law.add("banking-regulation-act-1949")
        related_ids = matched_instruments | related_ids_for_ebt
        if EDUCATION_FEES.search(normalized):
            related_ids.add("ugc-fee-refund-policy-2025-26")
        result["references"] = [dict(ref, status="reference_only") for ref in self.corpus.references
                                if ref.get("id") in related_ids or ref.get("amendment") in amendments
                                or (not related_ids and ref["domain_id"] in expected_domains)][:5]
        anchored_pairs = {pair for key in matched_instruments for pair in SCENARIO_PROVISIONS.get(key, ())}
        statute_anchors = {idx for idx, row in enumerate(rows)
                           if anchored_pairs and not (articles or amendments or sections)
                           and row.verification in {"verified_provision", "indexed_verified_edition", "reviewed_mapping"}
                           and row.lifecycle in {"current", "indexed_edition", "historical_change"}
                           and (row.document, row.provision) in anchored_pairs} if anchored_pairs else set()

        predictions = {item["label_id"] for item in result["classifier_predictions"]}
        ranked = []
        term_set = set(terms)
        for idx in set(lx) | set(sem) | set(bridge) | exact | topic_ids | target_notes | statute_anchors:
            item = rows[idx]
            heading_terms = set(tokens(item.heading))
            heading_matches = term_set & heading_terms
            strong_heading = (len(heading_matches) >= 3
                              and len(heading_matches) >= 0.75 * len(heading_terms)
                              and item.kind != "schedule"
                              and not (articles or amendments or sections))
            lex_rank, lex_score = lx.get(idx, (None, None))
            sem_rank, sem_score = sem.get(idx, (None, None))
            bridge_rank, bridge_score = bridge.get(idx, (None, None))
            corroborated = (sem_rank is not None and sem_rank <= 5 and lex_rank is not None
                            and lex_rank <= 10 and len(heading_matches) >= 2
                            and item.kind != "schedule"
                            and not needs_reference and not missing)
            distinctive_agreement = (
                item.kind == "article" and lex_rank == sem_rank == 1
                and (sem_score is None or sem_score >= 0.62)
                and not needs_reference and not missing
                and any(self.lexical.distinctive(term) for term in heading_matches)
            )
            language = result["language"]
            strong_semantic = (
                item.kind != "schedule" and not needs_reference and not missing
                and sem_rank is not None and sem_score is not None and (
                    (sem_rank <= 2 and sem_score >= 0.62
                     and ((lex_rank is not None and lex_rank <= 30) or bridge_rank is not None))
                    or (language == "kn" and not lexical and item.language != "kn"
                        and sem_rank <= 2 and sem_score >= 0.615)
                )
            )
            anchored = idx in exact or idx in topic_ids or idx in target_notes or idx in statute_anchors
            support = anchored or strong_heading or corroborated or distinctive_agreement or strong_semantic
            fused = sum(1 / (60 + rank) for rank in (lex_rank, sem_rank) if rank)
            if bridge_rank is not None:
                fused += 0.5 / (60 + bridge_rank)
            boost = 0.001 if fused and predictions.intersection(item.domain_ids) else 0.0
            pair = (item.document, item.provision)
            priority = (3 if idx in target_notes else 2 if idx in exact else
                        int(idx in topic_ids or (idx in statute_anchors and pair in contextual_pairs)))
            reason = None
            if item.amendment is not None and not amendment_intent:
                reason = "historical_note_not_requested"
            elif item.lifecycle in {"repealed", "superseded", "unassessed"}:
                reason = "lifecycle_not_current"
            elif item.document in incompatible_payment_law and idx not in exact:
                reason = "payment_provision_lacks_transaction_context"
            elif (contextual and item.verification == "verified_provision" and idx not in exact
                  and pair not in contextual_pairs and pair not in other_pairs
                  and item.document not in matched_instruments
                  and not (item.document in contextual_documents and strong_heading
                           and "family-maintenance" not in contextual)):
                reason = "statute_lacks_contextual_support"
            elif missing and idx not in statute_anchors and not expected_domains.intersection(item.domain_ids) and not (
                anchored and (articles or amendments or amendment_intent or "constitution" in term_set
                              or "ಸಂವಿಧಾನ" in term_set)
            ):
                reason = "different_domain_from_missing_evidence"
            elif not support:
                reason = "insufficient_relevance_for_authoritative_selection"
            ranked.append((priority, fused + boost, item.id, item, reason, {
                "bm25_rank": lex_rank, "bm25_score": lex_score, "semantic_rank": sem_rank,
                "semantic_score": sem_score, "bridge_rank": bridge_rank, "bridge_score": bridge_score,
                "rrf_score": fused, "domain_boost": boost,
                "identifier_match": idx in exact,
                "scenario_anchor": idx in statute_anchors,
            }))
        ranked.sort(key=lambda value: (-value[0], -value[1], value[2]))
        seen = set()
        rejected = []
        for rank, (_, _, _, item, reason, scores) in enumerate(ranked, 1):
            equivalent = (item.version, item.kind, " ".join(item.excerpt.split()))
            if equivalent in seen:
                reason = "duplicate_excerpt"
            if reason or len(result["evidence"]) >= limit:
                if debug:
                    rejected.append({"id": item.id, "rank": rank, "reason": reason or "result_limit", **scores})
                continue
            seen.add(equivalent)
            result["evidence"].append({**asdict(item), **scores, "hybrid_rank": rank,
                                       "extraction_caveat": "�" in item.excerpt or item.kind == "schedule"})
        if result["evidence"]:
            result["status"] = "partial_verified_evidence" if missing or related_ids_for_ebt else "verified_evidence"
        else:
            result["status"] = ("insufficient_verified_evidence" if missing or needs_reference or related_ids_for_ebt
                                else "no_relevant_evidence")
        if debug:
            result["diagnostics"] = {
                "bm25": [{"id": rows[idx].id, "score": score} for idx, score in lexical],
                "semantic": [{"id": rows[idx].id, "score": score} for idx, score in dense],
                "semantic_reformulated": [{"id": rows[idx].id, "score": score} for idx, score in reformulated],
                "rejected": rejected,
            }
