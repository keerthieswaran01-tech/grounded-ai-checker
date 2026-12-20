import pytest

from checker.claims import extract_claims, split_sentences


def test_sentences_and_lines():
    assert extract_claims("First claim. Second claim!\nThird claim") == [
        "First claim.", "Second claim!", "Third claim"
    ]


def test_simple_compounds():
    assert extract_claims("Employees qualify and they receive leave; Staff qualify.") == [
        "Employees qualify", "they receive leave", "Staff qualify."
    ]


@pytest.mark.parametrize("answer", ["", "  \n ", "; ;"])
def test_empty_segments(answer):
    assert extract_claims(answer) == []


def test_decimal_not_split():
    assert extract_claims("The rate is 2.5 percent.") == ["The rate is 2.5 percent."]


def test_wrapped_qualifier_stays_with_claim():
    assert extract_claims("Employees receive leave\nonly after probation.") == [
        "Employees receive leave\nonly after probation."
    ]


def test_semicolon_qualifier_stays_with_claim():
    assert extract_claims("Employees receive leave; only after probation.") == [
        "Employees receive leave; only after probation."
    ]


def test_conditional_scope_is_not_split():
    answer = "If employees qualify and they apply, they receive leave."
    assert extract_claims(answer) == [answer]


def test_preserve_policy_sentence_verbatim():
    policy = "Employees receive leave\nonly after probation."
    assert split_sentences(policy) == [policy]


def test_multiple_explicit_subjects():
    assert extract_claims("Employees qualify and managers approve leave.") == [
        "Employees qualify", "managers approve leave."
    ]


@pytest.mark.parametrize("answer", [
    "Employees receive leave and they receive bonuses only after probation.",
    "Employees receive leave and they receive bonuses?",
])
def test_shared_scope_is_not_split(answer):
    assert extract_claims(answer) == [answer]
