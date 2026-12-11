"""Scope and verify constitutional rights overviews from exact current units."""
import re

from .retrieval_lexical import normalize

GENERAL = re.compile(r"^(?:(?:what are(?: my| the)?|explain|list|mention|show)\s+)?(?:the\s+)?fundamental rights[?.! ]*$|^ಮೂಲಭೂತ ಹಕ್ಕುಗಳು(?: ಯಾವುವು| ವಿವರಿಸಿ)?[?.! ]*$")
WOMEN = re.compile(
    r"(?:(?:(?:what are|explain|list|mention|show|tell me about)\s+)?(?:the\s+)?"
    r"(?:women(?:['’]s)?\s+(?:(?:constitutional|fundamental)\s+)?(?:rights|protections)"
    r"|(?:constitutional |fundamental )?(?:rights|protections) (?:of|for|apply to) women)"
    r"|what (?:constitutional |fundamental )?(?:rights|protections) (?:do women have|apply to women))(?: in india)?[?.! ]*"
    r"|ಮಹಿಳೆಯರ\s+(?:ಸಾಂವಿಧಾನಿಕ\s+|ಮೂಲಭೂತ\s+)?"
    r"(?:ಹಕ್ಕುಗಳು(?: ಯಾವುವು| ಏನು)?|ಹಕ್ಕುಗಳನ್ನು (?:ತಿಳಿಸಿ|ವಿವರಿಸಿ))[?.! ]*"
    r"|ಮಹಿಳೆಯರಿಗೆ\s+ಯಾವ\s+ಹಕ್ಕುಗಳಿವೆ[?.! ]*"
)

RULES = {
    "14": ("equal protection of the laws", "Article 14 protects equality before the law and equal protection of the laws in India.",
           "ಭಾರತದಲ್ಲಿ ಕಾನೂನಿನ ಮುಂದೆ ಸಮಾನತೆ ಮತ್ತು ಕಾನೂನಿನ ಸಮಾನ ರಕ್ಷಣೆಯನ್ನು ಅನುಚ್ಛೇದ 14 ಒದಗಿಸುತ್ತದೆ."),
    "15(1)": ("discriminate against any citizen on grounds only of religion, race, caste, sex, place of birth",
              "Article 15(1) prohibits the State from discriminating against citizens solely on grounds such as sex.",
              "ಲಿಂಗದಂತಹ ಕಾರಣಗಳ ಆಧಾರದ ಮೇಲೆ ಮಾತ್ರ ರಾಜ್ಯವು ನಾಗರಿಕರ ವಿರುದ್ಧ ತಾರತಮ್ಯ ಮಾಡುವುದನ್ನು ಅನುಚ್ಛೇದ 15(1) ನಿಷೇಧಿಸುತ್ತದೆ."),
    "15(3)": ("making any special provision for women and children",
              "Article 15(3) allows the State to make special provisions for women and children.",
              "ಮಹಿಳೆಯರು ಮತ್ತು ಮಕ್ಕಳಿಗಾಗಿ ರಾಜ್ಯವು ವಿಶೇಷ ವ್ಯವಸ್ಥೆಗಳನ್ನು ಮಾಡಬಹುದು ಎಂದು ಅನುಚ್ಛೇದ 15(3) ಹೇಳುತ್ತದೆ."),
    "16(2)": ("ineligible for, or discriminated against in respect of, any employment or office under the state",
              "Article 16(2) protects citizens from discrimination solely on listed grounds, including sex, in employment or office under the State.",
              "ರಾಜ್ಯದ ಅಧೀನದ ಉದ್ಯೋಗ ಅಥವಾ ಹುದ್ದೆಗಳಲ್ಲಿ ಲಿಂಗ ಸೇರಿದಂತೆ ಪಟ್ಟಿಯಲ್ಲಿರುವ ಕಾರಣಗಳ ಮೇಲೆ ಮಾತ್ರ ತಾರತಮ್ಯ ಮಾಡುವುದನ್ನು ಅನುಚ್ಛೇದ 16(2) ನಿಷೇಧಿಸುತ್ತದೆ."),
    "21": ("except according to procedure established by law",
           "Article 21 protects life and personal liberty, subject to procedure established by law.",
           "ಕಾನೂನಿನಲ್ಲಿ ನಿಗದಿಪಡಿಸಿದ ಕ್ರಮಕ್ಕೆ ಒಳಪಟ್ಟು, ಅನುಚ್ಛೇದ 21 ಜೀವ ಮತ್ತು ವೈಯಕ್ತಿಕ ಸ್ವಾತಂತ್ರ್ಯವನ್ನು ರಕ್ಷಿಸುತ್ತದೆ."),
    "39(d)": ("equal pay for equal work for both men and women",
              "Article 39(d) is a Directive Principle calling for equal pay for equal work for men and women.",
              "ಸಮಾನ ಕೆಲಸಕ್ಕೆ ಪುರುಷರು ಮತ್ತು ಮಹಿಳೆಯರಿಗೆ ಸಮಾನ ವೇತನ ನೀಡಬೇಕೆಂದು ಅನುಚ್ಛೇದ 39(d) ನಿರ್ದೇಶಕ ತತ್ವ ಹೇಳುತ್ತದೆ."),
    "42": ("just and humane conditions of work and for maternity relief",
           "Article 42 is a Directive Principle on just and humane working conditions and maternity relief.",
           "ನ್ಯಾಯಯುತ ಮತ್ತು ಮಾನವೀಯ ಕೆಲಸದ ಪರಿಸ್ಥಿತಿ ಹಾಗೂ ಹೆರಿಗೆ ನೆರವಿನ ಕುರಿತು ಅನುಚ್ಛೇದ 42 ನಿರ್ದೇಶಕ ತತ್ವವಾಗಿದೆ."),
}


def overview_targets(text):
    if WOMEN.fullmatch(text) or (
        WOMEN.search(text) and not re.search(r"\barticles?\s+\d|\bamendment\b|\breservation\b|ಮೀಸಲಾತಿ", text)
    ):
        return {"14", "15(1)", "15(3)", "16(2)", "39(d)", "42"}
    if GENERAL.fullmatch(text) or (
        re.search(r"\bfundamental rights\b|ಮೂಲಭೂತ ಹಕ್ಕುಗಳು", text)
        and not re.search(
            r"\barticles?\s+\d|\bamendment\b|\breservation\b|\barrest\w*\b|\bwarrant\b|\bdetention\b|"
            r"\bpolice\b|\bspeech\b|\breligion\b|\bcustody\b|ಮೀಸಲಾತಿ|women|ಮಹಿಳೆ|ಬಂಧನ|ಪೊಲೀಸ್",
            text,
        )
    ):
        return {"14", "15(1)", "16(2)", "21"}
    return set()


def rights_explanation(row, language):
    rule = RULES.get(row["provision"])
    if (rule and row["document"] == "constitution-en" and row["verification"] == "indexed_verified_edition"
            and rule[0] in " ".join(normalize(row["excerpt"]).split())):
        return rule[2 if language == "kn" else 1]


RIGHTS_GROUPS = (
    (("14", "15(1)", "15(3)"),
     "The Constitution protects equality in two connected ways. Article 14 gives everyone equality before the law and equal protection of the laws. Article 15(1) bars the State from discriminating against citizens solely on listed grounds, including sex. Article 15(3) allows the State to make special provisions for women and children.",
     "ಸಂವಿಧಾನವು ಸಮಾನತೆಯನ್ನು ಪರಸ್ಪರ ಸಂಬಂಧಿಸಿದ ಎರಡು ರೀತಿಯಲ್ಲಿ ರಕ್ಷಿಸುತ್ತದೆ. ಅನುಚ್ಛೇದ 14 ಎಲ್ಲರಿಗೂ ಕಾನೂನಿನ ಮುಂದೆ ಸಮಾನತೆ ಮತ್ತು ಕಾನೂನಿನ ಸಮಾನ ರಕ್ಷಣೆ ನೀಡುತ್ತದೆ. ಅನುಚ್ಛೇದ 15(1) ಲಿಂಗ ಸೇರಿದಂತೆ ಪಟ್ಟಿಯಲ್ಲಿರುವ ಕಾರಣಗಳ ಆಧಾರದ ಮೇಲೆ ಮಾತ್ರ ರಾಜ್ಯವು ನಾಗರಿಕರ ವಿರುದ್ಧ ತಾರತಮ್ಯ ಮಾಡುವುದನ್ನು ನಿಷೇಧಿಸುತ್ತದೆ. ಅನುಚ್ಛೇದ 15(3) ಮಹಿಳೆಯರು ಮತ್ತು ಮಕ್ಕಳಿಗಾಗಿ ವಿಶೇಷ ವ್ಯವಸ್ಥೆಗಳನ್ನು ಮಾಡಲು ರಾಜ್ಯಕ್ಕೆ ಅವಕಾಶ ನೀಡುತ್ತದೆ."),
    (("39(d)", "42"),
     "The Constitution also sets out goals for the State through Directive Principles. Article 39(d) calls for equal pay for equal work for men and women. Article 42 calls for just and humane working conditions and maternity relief.",
     "ನಿರ್ದೇಶಕ ತತ್ವಗಳ ಮೂಲಕ ಸಂವಿಧಾನವು ರಾಜ್ಯಕ್ಕೆ ಗುರಿಗಳನ್ನೂ ನೀಡುತ್ತದೆ. ಅನುಚ್ಛೇದ 39(d) ಪುರುಷರು ಮತ್ತು ಮಹಿಳೆಯರಿಗೆ ಸಮಾನ ಕೆಲಸಕ್ಕೆ ಸಮಾನ ವೇತನ ನೀಡಬೇಕೆಂದು ಹೇಳುತ್ತದೆ. ಅನುಚ್ಛೇದ 42 ನ್ಯಾಯಯುತ ಮತ್ತು ಮಾನವೀಯ ಕೆಲಸದ ಪರಿಸ್ಥಿತಿ ಹಾಗೂ ಹೆರಿಗೆ ನೆರವು ಒದಗಿಸಬೇಕೆಂದು ಹೇಳುತ್ತದೆ."),
)


def grouped_rights(rows, language):
    by_provision = {row["provision"]: row for row in rows if rights_explanation(row, language)}
    for provisions, en, kn in RIGHTS_GROUPS:
        if all(provision in by_provision for provision in provisions):
            yield tuple(by_provision[provision]["id"] for provision in provisions), kn if language == "kn" else en
