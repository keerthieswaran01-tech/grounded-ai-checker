"""Explainable lexical checks for reference-based claims.

Only full normalized sentence matches can be supported. Overlap is a retrieval
signal and cannot establish entailment.
"""

from dataclasses import dataclass
from enum import Enum
import re

from checker.claims import extract_claims, split_sentences


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"


@dataclass(frozen=True)
class Result:
    claim: str
    verdict: Verdict
    evidence: str | None
    explanation: str


STOP_WORDS = frozenset("a an the is are was were be been being to of in on for and or with by at from that this it as".split())
NEGATION = frozenset({"not", "no", "never", "without", "cannot", "can't", "don't", "doesn't", "isn't", "aren't", "won't"})


def normalize(text: str) -> str:
    """Normalize case and whitespace, preserving internal punctuation."""
    return " ".join(text.lower().replace("’", "'").split()).rstrip(".!")


def words(text: str) -> set[str]:
    return set(re.findall(r"\b[\w]+(?:'[\w]+)?\b", normalize(text)))


def content_words(text: str) -> set[str]:
    return words(text) - STOP_WORDS


def numbers(text: str) -> set[str]:
    return set(re.findall(r"(?<![\w.])[+-]?\d+(?:\.\d+)?", text))


def has_negation(text: str) -> bool:
    return any(word in NEGATION or word.endswith("n't") for word in words(text))


def directly_contradicts(first: str, second: str) -> bool:
    """Detect matching wording with opposite explicit negation."""
    ignored = STOP_WORDS | NEGATION | {"do", "does", "did"}
    first_terms = words(first) - ignored
    second_terms = words(second) - ignored
    return (
        bool(first_terms)
        and first_terms == second_terms
        and numbers(first) == numbers(second)
        and has_negation(first) != has_negation(second)
    )


def verify_claim(claim: str, policy_sentences: list[str], threshold: float = 0.5) -> Result:
    """Retrieve a relevant sentence and apply conservative verdict rules."""
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be greater than 0 and at most 1")
    if not any(char.isalnum() for char in claim):
        raise ValueError("claim must contain text")
    if claim.rstrip().endswith("?"):
        return Result(claim, Verdict.UNSUPPORTED, None, "A question does not assert a claim.")
    exact_matches = [
        sentence for sentence in policy_sentences
        if not sentence.rstrip().endswith("?") and normalize(claim) == normalize(sentence)
    ]
    for exact_match in exact_matches:
        contradictory = next(
            (
                sentence for sentence in policy_sentences
                if normalize(sentence) != normalize(exact_match)
                and not sentence.rstrip().endswith("?")
                and directly_contradicts(exact_match, sentence)
            ),
            None,
        )
        if contradictory is not None:
            return Result(
                claim,
                Verdict.UNSUPPORTED,
                contradictory,
                "A directly contradictory policy sentence has the same key wording with opposite explicit negation.",
            )
    if exact_matches:
        return Result(claim, Verdict.SUPPORTED, exact_matches[0], "The complete normalized claim matches the policy sentence.")

    claim_words = content_words(claim)
    candidates = []
    for sentence in policy_sentences:
        overlap = claim_words & content_words(sentence)
        score = len(overlap) / len(claim_words) if claim_words else 0
        candidates.append((score, len(overlap), sentence))
    if not candidates:
        return Result(claim, Verdict.UNSUPPORTED, None, "The policy contains no sentences.")
    # Preserve policy order on ties.
    score, count, evidence = max(candidates, key=lambda item: (item[0], item[1]))
    if count < 2 or score < threshold:
        return Result(claim, Verdict.UNSUPPORTED, None, "No policy sentence meets the content-word overlap threshold.")

    if numbers(claim) != numbers(evidence):
        return Result(claim, Verdict.UNSUPPORTED, evidence, "The claim and related policy sentence contain different numeric values.")
    if has_negation(claim) != has_negation(evidence):
        return Result(claim, Verdict.UNSUPPORTED, evidence, "The claim and related policy sentence differ in explicit negation.")
    unmatched = sorted(claim_words - content_words(evidence))
    detail = ", ".join(unmatched) if unmatched else "word order or phrasing"
    return Result(claim, Verdict.PARTIALLY_SUPPORTED, evidence, f"Related words occur in the policy, but the full claim does not match. Review unmatched details: {detail}.")


def verify_answer(policy: str, answer: str, threshold: float = 0.5) -> list[Result]:
    """Verify each extracted answer claim against the policy."""
    if not any(char.isalnum() for char in policy) or not answer.strip():
        raise ValueError("policy and answer must both contain text")
    sentences = split_sentences(policy)
    claims = extract_claims(answer)
    if not claims:
        raise ValueError("answer contains no claims")
    return [verify_claim(claim, sentences, threshold) for claim in claims]
