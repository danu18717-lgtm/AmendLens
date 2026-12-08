"""Reviewed bilingual explanations for complete sets of pinned statutory sections."""
from dataclasses import dataclass
import json

from .database import DATA
from .retrieval import SCENARIO_REFERENCES


@dataclass(frozen=True)
class Guide:
    topic: str
    provisions: tuple[tuple[str, str], ...]
    en: str
    kn: str


BNS = "bharatiya-nyaya-sanhita-2023"
BNSS = "bharatiya-nagarik-suraksha-sanhita-2023"
CORRUPTION = "prevention-of-corruption-act-1988"
WAGES = "code-on-wages-2019"
CONSUMER = "consumer-protection-act-2019"
TECH = "information-technology-act-2000"

GUIDES = (
    Guide(BNSS, ((BNS, "114"), (BNS, "115"), (BNS, "116"), (BNSS, "173"), (BNSS, "174")),
          "The Bharatiya Nyaya Sanhita defines hurt to include bodily pain. Voluntarily causing hurt requires intention or knowledge of likely hurt and actual hurt. Section 116 lists specific injuries that count as grievous hurt, including a fracture or dislocation of a bone or tooth. The facts, including injuries and how they occurred, affect the legal classification. Seek medical care if needed and tell the police what happened, including any injuries and what is known about the person. The Bharatiya Nagarik Suraksha Sanhita sets different procedures for cognizable and non-cognizable offences. In a non-cognizable case the police record the information and refer the informant to a Magistrate. A Magistrate’s order is needed to investigate such a case.",
          "ಭಾರತೀಯ ನ್ಯಾಯ ಸಂಹಿತೆಯಲ್ಲಿ ದೈಹಿಕ ನೋವು ಕೂಡ ಗಾಯದ ವ್ಯಾಪ್ತಿಗೆ ಬರುತ್ತದೆ. ಉದ್ದೇಶಪೂರ್ವಕವಾಗಿ ಗಾಯ ಮಾಡುವುದು ಎಂದರೆ ಗಾಯ ಮಾಡುವ ಉದ್ದೇಶ ಅಥವಾ ಗಾಯವಾಗುವ ಸಾಧ್ಯತೆಯ ಅರಿವು ಇದ್ದು, ನಿಜವಾಗಿಯೂ ಗಾಯವಾಗಿರಬೇಕು. ಮೂಳೆ ಅಥವಾ ಹಲ್ಲು ಮುರಿಯುವುದು ಅಥವಾ ಕೀಲು ತಪ್ಪುವುದು ಸೇರಿದಂತೆ ಗಂಭೀರ ಗಾಯಗಳ ನಿರ್ದಿಷ್ಟ ಪಟ್ಟಿಯನ್ನು ಸೆಕ್ಷನ್ 116 ನೀಡುತ್ತದೆ. ಗಾಯ ಮತ್ತು ಅದು ಹೇಗೆ ಸಂಭವಿಸಿತು ಎಂಬ ಸಂಗತಿಗಳ ಮೇಲೆ ಕಾನೂನಿನ ವರ್ಗೀಕರಣ ಅವಲಂಬಿಸಿದೆ. ಅಗತ್ಯವಿದ್ದರೆ ವೈದ್ಯಕೀಯ ನೆರವು ಪಡೆಯಿರಿ. ಘಟನೆ, ಗಾಯಗಳು ಮತ್ತು ಆ ವ್ಯಕ್ತಿಯ ಬಗ್ಗೆ ತಿಳಿದಿರುವ ಮಾಹಿತಿಯನ್ನು ಪೊಲೀಸರಿಗೆ ತಿಳಿಸಿ. ಭಾರತೀಯ ನಾಗರಿಕ ಸುರಕ್ಷಾ ಸಂಹಿತೆಯಲ್ಲಿ ಸಂಜ್ಞೇಯ ಮತ್ತು ಅಸಂಜ್ಞೇಯ ಅಪರಾಧಗಳಿಗೆ ಬೇರೆ ವಿಧಾನಗಳಿವೆ. ಅಸಂಜ್ಞೇಯ ಪ್ರಕರಣದಲ್ಲಿ ಪೊಲೀಸರು ಮಾಹಿತಿ ದಾಖಲಿಸಿ, ಮಾಹಿತಿ ನೀಡಿದವರನ್ನು ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್ ಬಳಿಗೆ ಕಳುಹಿಸುತ್ತಾರೆ. ತನಿಖೆಗೆ ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್ ಆದೇಶ ಬೇಕು."),
    Guide(CORRUPTION, ((CORRUPTION, "7"), (CORRUPTION, "8")),
          "The Prevention of Corruption Act covers a public servant seeking an undue advantage in connection with public duties. A request for money alone does not establish the offence. Note what was requested, why, when and where, and preserve any messages you already have. If you were compelled to pay, the Act’s exception requires reporting to a law enforcement authority or investigating agency within seven days of payment.",
          "ಸಾರ್ವಜನಿಕ ಕರ್ತವ್ಯಕ್ಕೆ ಸಂಬಂಧಿಸಿ ಸಾರ್ವಜನಿಕ ಸೇವಕರು ಅನ್ಯಾಯದ ಲಾಭ ಪಡೆಯಲು ಯತ್ನಿಸುವುದನ್ನು ಭ್ರಷ್ಟಾಚಾರ ತಡೆ ಕಾಯ್ದೆ ಒಳಗೊಳ್ಳುತ್ತದೆ. ಹಣ ಕೇಳಿದ ಮಾತ್ರಕ್ಕೆ ಅಪರಾಧ ಸಾಬೀತಾಗುವುದಿಲ್ಲ. ಏನು, ಏಕೆ, ಯಾವಾಗ ಮತ್ತು ಎಲ್ಲಿ ಕೇಳಲಾಯಿತು ಎಂದು ದಾಖಲಿಸಿಕೊಳ್ಳಿ. ನಿಮ್ಮಲ್ಲಿರುವ ಸಂದೇಶಗಳನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ. ಬಲವಂತದಿಂದ ಹಣ ಕೊಟ್ಟಿದ್ದರೆ, ಕಾಯ್ದೆಯ ವಿನಾಯಿತಿಗೆ ಹಣ ಕೊಟ್ಟ ಏಳು ದಿನಗಳೊಳಗೆ ಕಾನೂನು ಜಾರಿ ಪ್ರಾಧಿಕಾರಕ್ಕೆ ಅಥವಾ ತನಿಖಾ ಸಂಸ್ಥೆಗೆ ವರದಿ ಮಾಡಬೇಕು."),
    Guide(WAGES, ((WAGES, "17"), (WAGES, "25"), (WAGES, "45")),
          "The Code on Wages ties the payment deadline to the wage period. The ordinary rule for monthly wages is payment before the seventh day of the next month ends. Different deadlines may apply under a government decision or another law. The payment chapter generally excludes government establishments unless the appropriate government applies it by notification. Keep wage slips, bank statements and dates of missed payments, and ask the relevant labour office which notified authority handles claims under the Code.",
          "ವೇತನ ಸಂಹಿತೆಯಲ್ಲಿ ಪಾವತಿಯ ಗಡುವು ವೇತನ ಅವಧಿಯ ಮೇಲೆ ಅವಲಂಬಿಸಿದೆ. ಮಾಸಿಕ ವೇತನವನ್ನು ಸಾಮಾನ್ಯವಾಗಿ ಮುಂದಿನ ತಿಂಗಳ ಏಳನೇ ದಿನ ಮುಗಿಯುವ ಮೊದಲು ಕೊಡಬೇಕು. ಸರ್ಕಾರದ ನಿರ್ಧಾರ ಅಥವಾ ಇತರ ಕಾನೂನಿನ ಪ್ರಕಾರ ಬೇರೆ ಗಡುವು ಅನ್ವಯಿಸಬಹುದು. ಸಂಬಂಧಿತ ಸರ್ಕಾರ ಅಧಿಸೂಚನೆಯ ಮೂಲಕ ಅನ್ವಯಿಸದಿದ್ದರೆ, ಈ ಪಾವತಿ ಅಧ್ಯಾಯ ಸಾಮಾನ್ಯವಾಗಿ ಸರ್ಕಾರಿ ಸಂಸ್ಥೆಗಳಿಗೆ ಅನ್ವಯಿಸುವುದಿಲ್ಲ. ವೇತನ ಚೀಟಿಗಳು, ಬ್ಯಾಂಕ್ ದಾಖಲೆಗಳು ಮತ್ತು ವೇತನ ಬಾರದ ದಿನಾಂಕಗಳನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ. ಸಂಹಿತೆಯಡಿ ದಾವೆಗಳನ್ನು ಯಾವ ಅಧಿಸೂಚಿತ ಪ್ರಾಧಿಕಾರ ನೋಡುತ್ತದೆ ಎಂದು ಕಾರ್ಮಿಕ ಕಚೇರಿಯಲ್ಲಿ ವಿಚಾರಿಸಿ."),
    Guide(TECH, ((BNS, "318"), (TECH, "66D")),
          "The Bharatiya Nyaya Sanhita’s cheating provision requires deception and the kind of inducement specified in the section. The Information Technology Act separately covers cheating by impersonation through a communication device or computer resource. An online dispute alone does not establish either offence. Keep transaction references and messages, and report what happened to the police. If a payment was involved, contact the bank or payment provider promptly.",
          "ಭಾರತೀಯ ನ್ಯಾಯ ಸಂಹಿತೆಯ ವಂಚನೆ ವಿಧಿಯಲ್ಲಿ ಮೋಸ ಮತ್ತು ಆ ವಿಧಿಯಲ್ಲಿ ಹೇಳಿರುವ ರೀತಿಯ ಪ್ರೇರಣೆ ಇರಬೇಕು. ಸಂಪರ್ಕ ಸಾಧನ ಅಥವಾ ಕಂಪ್ಯೂಟರ್ ಸಂಪನ್ಮೂಲ ಬಳಸಿ ಬೇರೊಬ್ಬರ ಸೋಗಿನಲ್ಲಿ ಮಾಡುವ ವಂಚನೆಯನ್ನು ಮಾಹಿತಿ ತಂತ್ರಜ್ಞಾನ ಕಾಯ್ದೆ ಪ್ರತ್ಯೇಕವಾಗಿ ಒಳಗೊಳ್ಳುತ್ತದೆ. ಆನ್‌ಲೈನ್ ವಿವಾದ ಮಾತ್ರದಿಂದ ಈ ಅಪರಾಧಗಳು ಸಾಬೀತಾಗುವುದಿಲ್ಲ. ವಹಿವಾಟಿನ ಉಲ್ಲೇಖಗಳು ಮತ್ತು ಸಂದೇಶಗಳನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ. ಏನಾಯಿತು ಎಂದು ಪೊಲೀಸರಿಗೆ ತಿಳಿಸಿ. ಹಣ ಪಾವತಿಸಿದ್ದರೆ ತಕ್ಷಣ ಬ್ಯಾಂಕ್ ಅಥವಾ ಪಾವತಿ ಸಂಸ್ಥೆಯನ್ನು ಸಂಪರ್ಕಿಸಿ."),
    Guide(CONSUMER, ((CONSUMER, "35"), (CONSUMER, "39")),
          "Under the Consumer Protection Act, an eligible consumer can bring a complaint about goods. If the District Commission has jurisdiction and finds the claimed defect proved, it can order a remedy such as repair, replacement or refund. A refusal by the shopkeeper does not by itself guarantee a refund. Keep the receipt, evidence of the defect and any reply from the seller, and check which consumer commission can hear the complaint.",
          "ಗ್ರಾಹಕ ಸಂರಕ್ಷಣಾ ಕಾಯ್ದೆಯಡಿ ಅರ್ಹ ಗ್ರಾಹಕರು ಸರಕಿನ ಬಗ್ಗೆ ದೂರು ನೀಡಬಹುದು. ಜಿಲ್ಲಾ ಆಯೋಗಕ್ಕೆ ಅಧಿಕಾರವಿದ್ದು, ದೂರಿನಲ್ಲಿ ಹೇಳಿದ ದೋಷ ಸಾಬೀತಾದರೆ ದೋಷ ಸರಿಪಡಿಸುವುದು, ಬದಲಿ ಸರಕು ನೀಡುವುದು ಅಥವಾ ಹಣ ಹಿಂತಿರುಗಿಸುವುದು ಮುಂತಾದ ಪರಿಹಾರವನ್ನು ಆದೇಶಿಸಬಹುದು. ಅಂಗಡಿಯವರು ನಿರಾಕರಿಸಿದ ಮಾತ್ರಕ್ಕೆ ಹಣ ಹಿಂತಿರುಗುವುದು ಖಚಿತವಲ್ಲ. ರಸೀದಿ, ದೋಷದ ಪುರಾವೆ ಮತ್ತು ಮಾರಾಟಗಾರರ ಉತ್ತರವನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ. ಯಾವ ಗ್ರಾಹಕ ಆಯೋಗ ದೂರು ವಿಚಾರಿಸಬಹುದು ಎಂದು ಪರಿಶೀಲಿಸಿ."),
)

MANIFEST = DATA / "metadata" / "reviewed-statutes.json"
PINNED = {entry["document"]["document_key"]: entry["document"]["sha256"]
          for entry in json.loads(MANIFEST.read_text(encoding="utf-8"))} if MANIFEST.is_file() else {}


def guides_for(text):
    topics = {key for pattern, _, _, instruments in SCENARIO_REFERENCES if pattern.search(text)
              for key in instruments}
    return (guide for guide in GUIDES if guide.topic in topics)


def guide_rows(guide, rows, value):
    found = {}
    for row in rows:
        document = value(row, "document")
        if (document not in PINNED or value(row, "source_hash") != PINNED[document]
                or value(row, "verification") != "verified_provision" or value(row, "lifecycle") != "current"):
            continue
        found[document, value(row, "provision")] = row
    return tuple(found[document, f"Section {number}"] for document, number in guide.provisions
                 if (document, f"Section {number}") in found)
