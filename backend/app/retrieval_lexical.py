"""Deterministic BM25 with Unicode-aware terms and exact legal reference recognition."""
from collections import Counter, defaultdict
from math import log
import re
import unicodedata

from .retrieval_corpus import Evidence
from .retrieval_terms import terminology

ARTICLE = re.compile(r"(?:\barticles?\s*|ಅನುಚ್ಛೇದ\s*|ವಿಧಿ\s*|ಆರ್ಟಿಕಲ್\s*)(\d+[a-z]{0,3}(?:\([a-z0-9]+\)){0,4})(?!\w)", re.I)
AMENDMENT = re.compile(r"\b(\d+)(?:st|nd|rd|th)?\s*(?:constitutional\s+)?amendment\b|\bamendment\s+(\d+)\b|(?:ತಿದ್ದುಪಡಿ\s*(\d+)|(\d+)\s*(?:ನೇ\s*)?ತಿದ್ದುಪಡಿ)", re.I)
SECTION = re.compile(r"(?:\bsections?\s*|ಸೆಕ್ಷನ್\s*|ಕಲಂ\s*)(\d+[a-z]{0,3}(?:\([a-z0-9]+\)){0,4})(?!\w)", re.I)

STOP = frozenset("a an the of in on what which how is was are by at to can do does my for and me i this that should under with who where it be".split())


def normalize(text):
    return "".join(str(unicodedata.decimal(char)) if char.isdecimal() else char
                   for char in unicodedata.normalize("NFKC", text).casefold())


def tokens(text):
    # Kannada vowel signs and combining marks must stay attached to their base letters.
    out = []
    word = []
    for char in normalize(text) + " ":
        if unicodedata.category(char)[0] in "LMN":
            word.append(char)
        elif word:
            term = "".join(word)
            if term not in STOP:
                out.append(term)
            word.clear()
    return out


def prepare(text):
    text = normalize(text).replace("\u200c", "").replace("\u200d", "")
    expansions = terminology(text)
    articles = set(ARTICLE.findall(text))
    amendments = {int(next(value for value in groups if value)) for groups in AMENDMENT.findall(text)}
    sections = set(SECTION.findall(text))
    return sorted(set(tokens(" ".join([text, *expansions])))), articles, amendments, sections, expansions


def identifier_matches(item: Evidence, articles, amendments, sections):
    reference = item.provision.casefold()
    if item.kind == "archived_amendment_act_section":
        return item.amendment in amendments and (not sections or reference.removeprefix("section ") in sections)
    if item.document == "constitution-en":
        return ((item.kind in {"article", "clause", "subclause"} and reference in articles) or
                (item.amendment is not None and item.amendment in amendments))
    legal_reference = re.sub(r"^section\s+", "", reference)
    return legal_reference in sections


class BM25:
    def __init__(self, evidence):
        self.postings = defaultdict(list)
        self.lengths = []
        headings = {(item.version, item.provision): item.heading for item in evidence
                    if item.kind != "reviewed_amendment_note"}
        for index, item in enumerate(evidence):
            parent = headings.get((item.version, item.parent), "")
            counts = Counter(tokens(" ".join((item.title, item.heading, item.heading, item.provision,
                                             parent, item.excerpt, str(item.amendment or "")))))
            self.lengths.append(sum(counts.values()))
            for term, frequency in counts.items():
                self.postings[term].append((index, frequency))
        self.average = max(1, sum(self.lengths) / max(1, len(self.lengths)))

    def distinctive(self, term):
        return 0 < len(self.postings.get(term, ())) <= max(1, len(self.lengths) // 40)

    def rank(self, terms):
        scores = defaultdict(float)
        n = len(self.lengths)
        for term in terms:
            postings = self.postings.get(term, ())
            idf = log(1 + (n - len(postings) + .5) / (len(postings) + .5))
            for index, frequency in postings:
                length = self.lengths[index]
                scores[index] += idf * frequency * 2.2 / (frequency + 1.2 * (.25 + .75 * length / self.average))
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))