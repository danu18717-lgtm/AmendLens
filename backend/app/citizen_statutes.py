"""Reviewed bilingual explanations for complete sets of pinned statutory sections."""
from dataclasses import dataclass
import json
import re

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
MOTOR_AMENDMENT = "motor-vehicles-amendment-act-2019"
NO_INJURY = ("no one was injured", "nobody was injured", "no injuries", "property damage only", "ಯಾರಿಗೂ ಗಾಯವಾಗಿಲ್ಲ")
HIT_AND_RUN = re.compile(r"\bhit[- ]and[- ]run\b|\b(?:fled|drove away|rode away|did not stop)\b|ಗುದ್ದಿ ಓಡಿಹೋದ|ಡಿಕ್ಕಿ ಹೊಡೆದು ಓಡಿಹೋದ")
CONTEXT_GUIDE_TOPICS = {"family-maintenance", "civil-property-damage"}

GUIDES = (
    Guide("civil-property-damage", (("code-of-civil-procedure-1908", "9"),),
          "Section 9 of the Code of Civil Procedure gives courts jurisdiction to hear suits of a civil nature, subject to the Code and any express or implied bar. This source establishes the general jurisdiction rule. The legal basis for a claim, available remedies, and the competent court depend on the facts and other applicable law.",
          "ಸಿವಿಲ್ ಪ್ರಕ್ರಿಯಾ ಸಂಹಿತೆಯ ಸೆಕ್ಷನ್ 9ರ ಪ್ರಕಾರ, ಸಂಹಿತೆಯ ಇತರ ನಿಯಮಗಳು ಮತ್ತು ಸ್ಪಷ್ಟ ಅಥವಾ ಸೂಚಿತ ನಿರ್ಬಂಧಗಳಿಗೆ ಒಳಪಟ್ಟು ಸಿವಿಲ್ ಸ್ವರೂಪದ ದಾವೆಗಳನ್ನು ನ್ಯಾಯಾಲಯಗಳು ವಿಚಾರಣೆ ಮಾಡಬಹುದು. ಈ ವಿಧಿ ನ್ಯಾಯಾಲಯದ ಸಾಮಾನ್ಯ ವಿಚಾರಣಾಧಿಕಾರವನ್ನು ವಿವರಿಸುತ್ತದೆ. ದಾವೆಯ ಕಾನೂನು ಆಧಾರ, ಲಭ್ಯ ಪರಿಹಾರ ಮತ್ತು ಸಂಬಂಧಿತ ನ್ಯಾಯಾಲಯವು ಪ್ರಕರಣದ ಸಂಗತಿಗಳು ಹಾಗೂ ಅನ್ವಯಿಸುವ ಇತರ ಕಾನೂನುಗಳನ್ನು ಅವಲಂಬಿಸಿದೆ."),
    Guide("family-maintenance", ((BNSS, "144"),),
          "Section 144 of the Bharatiya Nagarik Suraksha Sanhita allows a Magistrate of the first class to order maintenance where a person with sufficient means neglects or refuses to maintain an eligible wife, child or parent. A wife who is unable to maintain herself can seek maintenance during marriage. The provision also includes a divorced wife who has not remarried. Eligibility for children and parents has its own conditions. The section provides for interim maintenance and excludes a wife who is living in adultery, refuses to live with her husband without sufficient reason, or lives separately by mutual consent.",
          "ಭಾರತೀಯ ನಾಗರಿಕ ಸುರಕ್ಷಾ ಸಂಹಿತೆಯ ಸೆಕ್ಷನ್ 144ರ ಪ್ರಕಾರ, ಸಾಕಷ್ಟು ಆರ್ಥಿಕ ಸಾಮರ್ಥ್ಯವಿರುವ ವ್ಯಕ್ತಿ ಅರ್ಹ ಹೆಂಡತಿ, ಮಗು ಅಥವಾ ತಂದೆತಾಯಿಯನ್ನು ಪೋಷಿಸಲು ನಿರ್ಲಕ್ಷಿಸಿದರೆ ಅಥವಾ ನಿರಾಕರಿಸಿದರೆ, ಪ್ರಥಮ ದರ್ಜೆ ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್ ಜೀವನಾಂಶ ನೀಡಲು ಆದೇಶಿಸಬಹುದು. ತನ್ನನ್ನು ತಾನೇ ಪೋಷಿಸಿಕೊಳ್ಳಲಾಗದ ಹೆಂಡತಿ ಮದುವೆ ಮುಂದುವರಿದಿರುವಾಗಲೂ ಜೀವನಾಂಶ ಕೇಳಬಹುದು. ಮರುಮದುವೆಯಾಗದ ವಿಚ್ಛೇದಿತ ಹೆಂಡತಿಯೂ ಈ ವಿಧಿಯ ವ್ಯಾಪ್ತಿಯಲ್ಲಿದ್ದಾರೆ. ಮಕ್ಕಳು ಮತ್ತು ತಂದೆತಾಯಿಯ ಅರ್ಹತೆಗೆ ಪ್ರತ್ಯೇಕ ಷರತ್ತುಗಳಿವೆ. ಈ ವಿಧಿಯಲ್ಲಿ ಮಧ್ಯಂತರ ಜೀವನಾಂಶಕ್ಕೂ ಅವಕಾಶವಿದೆ. ವ್ಯಭಿಚಾರದಲ್ಲಿ ಜೀವಿಸುತ್ತಿರುವ, ಸಾಕಷ್ಟು ಕಾರಣವಿಲ್ಲದೆ ಗಂಡನೊಂದಿಗೆ ವಾಸಿಸಲು ನಿರಾಕರಿಸುವ ಅಥವಾ ಪರಸ್ಪರ ಒಪ್ಪಿಗೆಯಿಂದ ಪ್ರತ್ಯೇಕವಾಗಿ ವಾಸಿಸುತ್ತಿರುವ ಹೆಂಡತಿಗೆ ಈ ವಿಧಿಯಡಿ ಜೀವನಾಂಶದ ಅರ್ಹತೆ ಇರುವುದಿಲ್ಲ."),
    Guide("road-accident", ((BNS, "281"), (BNSS, "173"), (BNSS, "174")),
          "Section 281 of the Bharatiya Nyaya Sanhita concerns driving or riding so rashly or negligently on a public way that it endangers life or is likely to injure someone. A collision, each rider’s account and a demand for money do not by themselves establish fault or what anyone owes. Keep the time, location, vehicle details, scene photos, witness contacts and any messages you already have. If the other person complains, give police your own factual account and preserve the original records. Under Sections 173 and 174 of the Bharatiya Nagarik Suraksha Sanhita, police follow different procedures for cognizable and non-cognizable offences. Obtain any complaint or report reference and tell your insurer promptly if you plan to claim under your policy.",
          "ಭಾರತೀಯ ನ್ಯಾಯ ಸಂಹಿತೆಯ ಸೆಕ್ಷನ್ 281 ಸಾರ್ವಜನಿಕ ರಸ್ತೆಯಲ್ಲಿ ಜೀವಕ್ಕೆ ಅಪಾಯ ಅಥವಾ ಮತ್ತೊಬ್ಬರಿಗೆ ಗಾಯವಾಗುವ ಸಾಧ್ಯತೆ ಉಂಟುಮಾಡುವಷ್ಟು ಅಜಾಗರೂಕತೆಯಿಂದ ವಾಹನ ಓಡಿಸುವುದಕ್ಕೆ ಸಂಬಂಧಿಸಿದೆ. ಡಿಕ್ಕಿ, ಇಬ್ಬರ ಹೇಳಿಕೆ ಅಥವಾ ಹಣದ ಬೇಡಿಕೆ ಮಾತ್ರದಿಂದ ತಪ್ಪು ಯಾರದು ಅಥವಾ ಎಷ್ಟು ಹಣ ಕೊಡಬೇಕು ಎಂದು ನಿರ್ಧರಿಸಲಾಗದು. ಸಮಯ, ಸ್ಥಳ, ವಾಹನದ ವಿವರಗಳು, ಘಟನೆಯ ಚಿತ್ರಗಳು, ಸಾಕ್ಷಿಗಳ ಸಂಪರ್ಕ ಮತ್ತು ನಿಮ್ಮಲ್ಲಿರುವ ಸಂದೇಶಗಳನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ. ಇನ್ನೊಬ್ಬರು ದೂರು ಕೊಟ್ಟರೆ ಪೊಲೀಸರಿಗೆ ನಡೆದದ್ದನ್ನು ನಿಮ್ಮ ದೃಷ್ಟಿಯಿಂದ ತಿಳಿಸಿ ಮತ್ತು ಮೂಲ ದಾಖಲೆಗಳನ್ನು ಉಳಿಸಿ. ಭಾರತೀಯ ನಾಗರಿಕ ಸುರಕ್ಷಾ ಸಂಹಿತೆಯ ಸೆಕ್ಷನ್ 173 ಮತ್ತು 174ರಲ್ಲಿ ಸಂಜ್ಞೇಯ ಮತ್ತು ಅಸಂಜ್ಞೇಯ ಅಪರಾಧಗಳಿಗೆ ಬೇರೆ ವಿಧಾನಗಳಿವೆ. ದೂರು ಅಥವಾ ವರದಿಯ ಸಂಖ್ಯೆ ಲಭ್ಯವಿದ್ದರೆ ಪಡೆಯಿರಿ. ವಿಮೆ ಕೋರಬೇಕಿದ್ದರೆ ವಿಮಾ ಸಂಸ್ಥೆಗೆ ಬೇಗ ತಿಳಿಸಿ."),
    Guide("road-injury", ((BNS, "125"),),
          "Seek medical care if anyone may be injured and keep medical records. Section 125 of the Bharatiya Nyaya Sanhita addresses rash or negligent acts that endanger life or personal safety, with separate treatment when hurt or grievous hurt is caused. The injury and the conduct both matter.",
          "ಯಾರಿಗಾದರೂ ಗಾಯವಾಗಿರಬಹುದು ಎಂದರೆ ವೈದ್ಯಕೀಯ ನೆರವು ಪಡೆಯಿರಿ ಮತ್ತು ಚಿಕಿತ್ಸೆಯ ದಾಖಲೆಗಳನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ. ಜೀವಕ್ಕೆ ಅಥವಾ ವೈಯಕ್ತಿಕ ಸುರಕ್ಷತೆಗೆ ಅಪಾಯ ಉಂಟುಮಾಡುವ ಅಜಾಗರೂಕ ಕೃತ್ಯಗಳಿಗೆ ಭಾರತೀಯ ನ್ಯಾಯ ಸಂಹಿತೆಯ ಸೆಕ್ಷನ್ 125 ಅನ್ವಯಿಸಬಹುದು. ಗಾಯ ಮತ್ತು ಗಂಭೀರ ಗಾಯಕ್ಕೆ ಬೇರೆ ನಿಯಮಗಳಿವೆ. ಗಾಯದ ಸ್ವರೂಪ ಮತ್ತು ನಡೆದಿರುವ ಕೃತ್ಯ ಎರಡೂ ಮುಖ್ಯ."),
    Guide("road-accident", ((MOTOR_AMENDMENT, "159"), (MOTOR_AMENDMENT, "160")),
          "Under Section 159 of the Motor Vehicles Act, the investigating police officer prepares an accident information report to help settle claims and submits it to the Claims Tribunal and other prescribed recipients. Section 160 provides a way for someone who claims entitlement to accident compensation, or for a qualifying insurer, to request vehicle particulars from the registering authority or police, subject to the prescribed procedure and fee. Ask about the report and what records your insurer requires. A police report does not guarantee an insurance payment or compensation.",
          "ಮೋಟಾರು ವಾಹನಗಳ ಕಾಯ್ದೆಯ ಸೆಕ್ಷನ್ 159ರ ಪ್ರಕಾರ ತನಿಖೆ ನಡೆಸುವ ಪೊಲೀಸ್ ಅಧಿಕಾರಿ ಪರಿಹಾರದ ದಾವೆಗೆ ನೆರವಾಗಲು ಅಪಘಾತ ಮಾಹಿತಿ ವರದಿ ಸಿದ್ಧಪಡಿಸಿ ದಾವೆ ನ್ಯಾಯಮಂಡಳಿ ಮತ್ತು ನಿಯಮದಲ್ಲಿ ತಿಳಿಸಿದ ಇತರ ಸಂಸ್ಥೆಗಳಿಗೆ ಸಲ್ಲಿಸುತ್ತಾರೆ. ಸೆಕ್ಷನ್ 160ರಡಿ ಪರಿಹಾರಕ್ಕೆ ಅರ್ಹರೆಂದು ಹೇಳುವವರು ಅಥವಾ ಅನ್ವಯಿಸುವ ವಿಮಾ ಸಂಸ್ಥೆ, ನಿಗದಿತ ವಿಧಾನ ಮತ್ತು ಶುಲ್ಕಕ್ಕೆ ಒಳಪಟ್ಟು ನೋಂದಣಿ ಪ್ರಾಧಿಕಾರ ಅಥವಾ ಪೊಲೀಸರಿಂದ ವಾಹನದ ವಿವರ ಕೇಳಬಹುದು. ವರದಿ ಮತ್ತು ವಿಮೆಗೆ ಬೇಕಾದ ದಾಖಲೆಗಳ ಬಗ್ಗೆ ವಿಚಾರಿಸಿ. ವರದಿ ಮಾತ್ರದಿಂದ ವಿಮಾ ಹಣ ಅಥವಾ ಪರಿಹಾರ ಖಚಿತವಾಗುವುದಿಲ್ಲ."),
    Guide("road-hit-run", ((MOTOR_AMENDMENT, "161(1)"),),
          "Section 161(1) of the Motor Vehicles Act provides for compensation under the applicable scheme for death or grievous hurt resulting from a qualifying hit-and-run motor accident. The other rider leaving the scene does not by itself establish eligibility. Report the collision and any known vehicle details to police and check the scheme requirements before relying on compensation.",
          "ಮೋಟಾರು ವಾಹನಗಳ ಕಾಯ್ದೆಯ ಸೆಕ್ಷನ್ 161(1) ಅನ್ವಯಿಸುವ ಯೋಜನೆಯಡಿ ಅರ್ಹ ಹಿಟ್ ಅಂಡ್ ರನ್ ಅಪಘಾತದಿಂದ ಸಾವು ಅಥವಾ ಗಂಭೀರ ಗಾಯವಾದರೆ ಪರಿಹಾರಕ್ಕೆ ಅವಕಾಶ ನೀಡುತ್ತದೆ. ಮತ್ತೊಬ್ಬ ಚಾಲಕ ಸ್ಥಳದಿಂದ ಹೋದ ಮಾತ್ರಕ್ಕೆ ಅರ್ಹತೆ ಸಾಬೀತಾಗುವುದಿಲ್ಲ. ಡಿಕ್ಕಿ ಮತ್ತು ತಿಳಿದಿರುವ ವಾಹನದ ವಿವರಗಳನ್ನು ಪೊಲೀಸರಿಗೆ ನೀಡಿ. ಪರಿಹಾರವನ್ನು ನಿರೀಕ್ಷಿಸುವ ಮೊದಲು ಯೋಜನೆಯ ಷರತ್ತುಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."),
    Guide(BNSS, ((BNS, "114"), (BNS, "115"), (BNS, "116"), (BNSS, "173"), (BNSS, "174")),
          "The Bharatiya Nyaya Sanhita defines hurt to include bodily pain. Voluntarily causing hurt requires intention or knowledge of likely hurt and actual hurt. Section 116 lists specific injuries that count as grievous hurt, including a fracture or dislocation of a bone or tooth. Whether an offence is cognizable or non-cognizable depends on the injuries, circumstances and applicable provisions. Seek medical care if needed and tell the police what happened, including any injuries and what is known about the person. The Bharatiya Nagarik Suraksha Sanhita sets different procedures for cognizable and non-cognizable offences. In a non-cognizable case the police record the information and refer the informant to a Magistrate. A Magistrate’s order is needed to investigate such a case.",
          "ಭಾರತೀಯ ನ್ಯಾಯ ಸಂಹಿತೆಯಲ್ಲಿ ದೈಹಿಕ ನೋವು ಕೂಡ ಗಾಯದ ವ್ಯಾಪ್ತಿಗೆ ಬರುತ್ತದೆ. ಉದ್ದೇಶಪೂರ್ವಕವಾಗಿ ಗಾಯ ಮಾಡುವುದು ಎಂದರೆ ಗಾಯ ಮಾಡುವ ಉದ್ದೇಶ ಅಥವಾ ಗಾಯವಾಗುವ ಸಾಧ್ಯತೆಯ ಅರಿವು ಇದ್ದು, ನಿಜವಾಗಿಯೂ ಗಾಯವಾಗಿರಬೇಕು. ಮೂಳೆ ಅಥವಾ ಹಲ್ಲು ಮುರಿಯುವುದು ಅಥವಾ ಕೀಲು ತಪ್ಪುವುದು ಸೇರಿದಂತೆ ಗಂಭೀರ ಗಾಯಗಳ ನಿರ್ದಿಷ್ಟ ಪಟ್ಟಿಯನ್ನು ಸೆಕ್ಷನ್ 116 ನೀಡುತ್ತದೆ. ಅಪರಾಧವು ಸಂಜ್ಞೇಯವೇ ಅಥವಾ ಅಸಂಜ್ಞೇಯವೇ ಎಂಬುದು ಗಾಯಗಳು, ಸಂದರ್ಭಗಳು ಮತ್ತು ಅನ್ವಯಿಸುವ ಕಾನೂನು ವಿಧಿಗಳ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿರುತ್ತದೆ. ಅಗತ್ಯವಿದ್ದರೆ ವೈದ್ಯಕೀಯ ನೆರವು ಪಡೆಯಿರಿ. ಘಟನೆ, ಗಾಯಗಳು ಮತ್ತು ಆ ವ್ಯಕ್ತಿಯ ಬಗ್ಗೆ ತಿಳಿದಿರುವ ಮಾಹಿತಿಯನ್ನು ಪೊಲೀಸರಿಗೆ ತಿಳಿಸಿ. ಭಾರತೀಯ ನಾಗರಿಕ ಸುರಕ್ಷಾ ಸಂಹಿತೆಯಲ್ಲಿ ಸಂಜ್ಞೇಯ ಮತ್ತು ಅಸಂಜ್ಞೇಯ ಅಪರಾಧಗಳಿಗೆ ಬೇರೆ ವಿಧಾನಗಳಿವೆ. ಅಸಂಜ್ಞೇಯ ಪ್ರಕರಣದಲ್ಲಿ ಪೊಲೀಸರು ಮಾಹಿತಿ ದಾಖಲಿಸಿ, ಮಾಹಿತಿ ನೀಡಿದವರನ್ನು ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್ ಬಳಿಗೆ ಕಳುಹಿಸುತ್ತಾರೆ. ತನಿಖೆಗೆ ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್ ಆದೇಶ ಬೇಕು."),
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
    if "road-accident" in topics:
        topics.difference_update({BNSS})
        if not any(term in text for term in NO_INJURY):
            topics.add("road-injury")
        if HIT_AND_RUN.search(text):
            topics.add("road-hit-run")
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
