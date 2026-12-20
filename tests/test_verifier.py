from pathlib import Path

import pytest

from checker.verifier import Verdict, verify_answer, verify_claim

POLICY = "Employees receive 20 days of paid annual leave."


def test_supported_preserves_evidence():
    result = verify_answer(POLICY, "EMPLOYEES receive 20 days of paid annual leave!")[0]
    assert result.verdict == Verdict.SUPPORTED
    assert result.evidence == POLICY
    assert result.explanation


def test_exact_match_without_contradiction_is_supported():
    result = verify_answer("Employees receive leave.", "Employees receive leave.")[0]
    assert result.verdict == Verdict.SUPPORTED
    assert result.evidence == "Employees receive leave."


@pytest.mark.parametrize("policy", [
    "Employees receive leave.\nEmployees do not receive leave.",
    "Employees do not receive leave.\nEmployees receive leave.",
])
def test_exact_match_with_direct_contradiction_is_unsupported_in_either_order(policy):
    result = verify_answer(policy, "Employees receive leave.")[0]
    assert result.verdict == Verdict.UNSUPPORTED
    assert result.evidence == "Employees do not receive leave."
    assert "directly contradictory" in result.explanation


def test_partial_unmatched_detail():
    result = verify_answer(POLICY, "Employees receive 20 days of paid annual leave with a cash bonus.")[0]
    assert result.verdict == Verdict.PARTIALLY_SUPPORTED
    assert result.evidence == POLICY
    assert "bonus" in result.explanation


@pytest.mark.parametrize(("claim", "reason"), [
    ("Employees receive 30 days of paid annual leave.", "numeric"),
    ("Employees do not receive 20 days of paid annual leave.", "negation"),
])
def test_contradictions(claim, reason):
    result = verify_answer(POLICY, claim)[0]
    assert result.verdict == Verdict.UNSUPPORTED
    assert result.evidence == POLICY
    assert reason in result.explanation


def test_unrelated_and_keyword_only():
    results = verify_answer(POLICY, "The moon is bright. Employees enjoy free gym memberships.")
    assert all(r.verdict == Verdict.UNSUPPORTED for r in results)
    assert all(r.evidence is None for r in results)


def test_reordered_words_never_supported():
    result = verify_answer("Managers approve employees.", "Employees approve managers.")[0]
    assert result.verdict != Verdict.SUPPORTED


@pytest.mark.parametrize(("policy", "answer"), [("", "text"), ("text", "  ")])
def test_empty_inputs(policy, answer):
    with pytest.raises(ValueError):
        verify_answer(policy, answer)


@pytest.mark.parametrize("threshold", [0, -1, 1.1, float("nan")])
def test_invalid_threshold(threshold):
    with pytest.raises(ValueError):
        verify_claim("A claim.", [POLICY], threshold)


def test_no_policy_sentences():
    assert verify_claim("A claim.", []).verdict == Verdict.UNSUPPORTED


def test_policy_qualifier_is_preserved():
    policy = "Employees receive paid leave; only after one year of service."
    result = verify_answer(policy, "Employees receive paid leave.")[0]
    assert result.verdict != Verdict.SUPPORTED
    assert result.evidence == policy


def test_no_claims():
    with pytest.raises(ValueError, match="no claims"):
        verify_answer(POLICY, "; ;")


def test_examples():
    folder = Path(__file__).resolve().parents[1] / "examples"
    policy = (folder / "policy.txt").read_text(encoding="utf-8")
    expected = {
        "supported.txt": [Verdict.SUPPORTED, Verdict.SUPPORTED],
        "unsupported.txt": [Verdict.UNSUPPORTED, Verdict.UNSUPPORTED],
        "partially_supported.txt": [Verdict.PARTIALLY_SUPPORTED],
    }
    for name, verdicts in expected.items():
        answer = (folder / name).read_text(encoding="utf-8")
        assert [r.verdict for r in verify_answer(policy, answer)] == verdicts


@pytest.mark.parametrize("answer", [
    "Employees receive leave; only after probation.",
    "Employees receive leave\nonly after probation.",
    "Employees receive leave?",
])
def test_qualifiers_and_questions_are_not_supported(answer):
    assert all(r.verdict != Verdict.SUPPORTED for r in verify_answer("Employees receive leave.", answer))


def test_signed_numeric_mismatch():
    result = verify_answer("Employees receive 20 days of leave.", "Employees receive -20 days of leave.")[0]
    assert result.verdict == Verdict.UNSUPPORTED
    assert "numeric" in result.explanation


@pytest.mark.parametrize("answer", [
    "Employees don't receive paid leave.",
    "Employees don\u2019t receive paid leave.",
    "Employees didn't receive paid leave.",
])
def test_contracted_negation(answer):
    result = verify_answer("Employees receive paid leave.", answer)[0]
    assert result.verdict == Verdict.UNSUPPORTED
    assert "negation" in result.explanation


def test_paraphrase_is_not_supported_by_overlap():
    result = verify_answer("Employees receive paid leave.", "Employees get paid leave.")[0]
    assert result.verdict == Verdict.PARTIALLY_SUPPORTED
    assert result.evidence == "Employees receive paid leave."


def test_evidence_is_an_original_policy_substring():
    policy = "Contractors receive no leave.\nEmployees receive paid leave\nonly after probation."
    result = verify_answer(policy, "Employees receive paid leave with a bonus.")[0]
    assert result.evidence == "Employees receive paid leave\nonly after probation."
    assert result.evidence in policy


@pytest.mark.parametrize(("policy", "answer"), [("...", "!"), ("Policy text.", "?!")])
def test_punctuation_only_input(policy, answer):
    with pytest.raises(ValueError):
        verify_answer(policy, answer)


def test_shared_qualifier_does_not_create_supported_claim():
    results = verify_answer("Employees receive leave.",
                            "Employees receive leave and they receive bonuses only after probation.")
    assert all(r.verdict != Verdict.SUPPORTED for r in results)


def test_policy_question_is_not_support():
    result = verify_answer("Employees receive leave?", "Employees receive leave.")[0]
    assert result.verdict != Verdict.SUPPORTED


def test_negation_in_policy_is_detected():
    result = verify_answer("Contractors do not receive paid leave.",
                           "Contractors do receive paid leave.")[0]
    assert result.verdict == Verdict.UNSUPPORTED
    assert "negation" in result.explanation
