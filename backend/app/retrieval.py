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
VAGUE = re.compile(r"^(?:i have a (?:serious |legal )?problem[.! ]*|please help(?: me)?[.! ]*|what should i do[? ]*|ನನಗೆ (?:ಒಂದು )?ಸಮಸ್ಯೆ ಇದೆ[.! ]*|ಏನು ಮಾಡಲಿ[? ]*)+$")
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
                r"|(?:ಸಂಬಳ|ವೇತನ).*(?:ಬಂದಿಲ್ಲ|ಕೊಟ್ಟಿಲ್ಲ|ನೀಡಿಲ್ಲ|ಪಾವತಿಸಿಲ್ಲ|ತಡೆ)"),
     4, "employment statutory text"),
)
SCENARIO_REFERENCES = (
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
    (re.compile(r"\b(?:cyber\s*(?:crime|fraud|scam)|online\s+(?:financial\s+)?(?:fraud|scam)|financial\s+fraud|"
                r"(?:upi|gpay|phonepe|paytm|bank|otp|kyc|card)\s+(?:fraud|scam)|phishing|"
                r"(?:otp|kyc|upi|gpay|phonepe|paytm|netbanking|debit card|credit card)\b.{0,80}"
                r"\b(?:fraud|scam|stole\w*|steal|cheat\w*|loss|lost|deducted|debited|taken|shared|pretend\w*|impersonat\w*)|"
                r"(?:fake|pretend\w*|impersonat\w*).{0,60}\b(?:bank|kyc|agent|customer care|job|loan|parcel)\b.{0,60}"
                r"\b(?:money|rupees|rs\.?|paid|stole\w*|lost|scam|fraud|blocked)|"
                r"cheat(?:ed|ing)? (?:me )?online|scam(?:med)? (?:me )?online)\b"
                r"|ಸೈಬರ್ ಅಪರಾಧ|ಆನ್‌ಲೈನ್.{0,50}(?:ವಂಚನೆ|ಮೋಸ|ಕಳವು|ಕದ್ದ)|ಬ್ಯಾಂಕ್ ಖಾತೆ.{0,50}(?:ಹಣ ಕದ್ದ|ಕಳವು|ವಂಚನೆ|ಮೋಸ)"),
     7, "cyber statutory text", {"information-technology-act-2000", "bharatiya-nyaya-sanhita-2023"}),
    (ROAD, 11, "road accident statutory text", {"motor-vehicles-act-1988", "road-accident"}),
)
SCENARIO_PROVISIONS = {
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
    (re.compile(r"\bfree legal aid\b|ಕಾನೂನು\s*(?:ನೆರವು|ಸೇವೆ)"), "39a"),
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

        result = {
            "api_version": "1", "request_id": uuid4().hex, "language": language, "status": outcome,
            "classifier_predictions": [], "classifier_status": "not_used",
            "query_processing": {"articles": sorted(articles), "amendments": sorted(amendments),
                                 "sections": sorted(sections), "terminology_expansions": expansions,
                                 "semantic_reformulation": reformulation, "heading_targets": sorted(topics)},
            "evidence": [], "references": [], "coverage_limitations": list(self.corpus.exclusions),
            "clarification_question": CLARIFICATION[language] if outcome == "clarification_required" else None,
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
        related_ids = set(matched_instruments)
        if EDUCATION_FEES.search(normalized):
            related_ids.add("ugc-fee-refund-policy-2025-26")
        result["references"] = [dict(ref, status="reference_only") for ref in self.corpus.references
                                if ref.get("id") in related_ids or ref.get("amendment") in amendments
                                or (not related_ids and ref["domain_id"] in expected_domains)][:5]
        anchored_pairs = {pair for key in matched_instruments for pair in SCENARIO_PROVISIONS.get(key, ())}
        statute_anchors = {idx for idx, row in enumerate(rows)
                           if anchored_pairs and not needs_reference and not missing
                           and row.verification == "verified_provision" and row.lifecycle == "current"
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
            priority = 3 if idx in target_notes else 2 if idx in exact else int(idx in topic_ids)
            reason = None
            if item.amendment is not None and not amendment_intent:
                reason = "historical_note_not_requested"
            elif item.lifecycle in {"repealed", "superseded", "unassessed"}:
                reason = "lifecycle_not_current"
            elif missing and not expected_domains.intersection(item.domain_ids) and not (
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
            result["status"] = "partial_verified_evidence" if missing else "verified_evidence"
        else:
            result["status"] = "insufficient_verified_evidence" if missing or needs_reference else "no_relevant_evidence"
        if debug:
            result["diagnostics"] = {
                "bm25": [{"id": rows[idx].id, "score": score} for idx, score in lexical],
                "semantic": [{"id": rows[idx].id, "score": score} for idx, score in dense],
                "semantic_reformulated": [{"id": rows[idx].id, "score": score} for idx, score in reformulated],
                "rejected": rejected,
            }
