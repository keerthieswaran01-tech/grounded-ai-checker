"""Simple, deliberately conservative claim segmentation."""

import re


# A limited list keeps clause splitting predictable.
SUBJECT = r"(?:employees|they|the company|staff|contractors|managers|workers|employers|we|he|she|it|you)"
CLAUSE_BOUNDARY = re.compile(rf"(?:;\s*|\s+(?:and|but)\s+)(?={SUBJECT}\s+)", re.IGNORECASE)
SUBJECT_START = re.compile(rf"^{SUBJECT}\s+", re.IGNORECASE)
SCOPE_MARKER = re.compile(
    r"\b(?:if|unless|when|only|except|provided|whether|that|not|never|no|without|although|because|neither|nor)\b|n['’]t\b",
    re.IGNORECASE,
)


def split_sentences(text: str) -> list[str]:
    """Split at sentence boundaries, keeping wrapped lines and original wording."""
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]


def extract_claims(answer: str) -> list[str]:
    """Split simple independent clauses while retaining possible qualifiers."""
    claims = []
    for sentence in split_sentences(answer):
        # A qualifier may apply to more than one coordinated clause.
        if SCOPE_MARKER.search(sentence) or sentence.endswith("?"):
            if any(char.isalnum() for char in sentence):
                claims.append(sentence)
            continue
        start = 0
        for boundary in CLAUSE_BOUNDARY.finditer(sentence):
            left = sentence[start:boundary.start()].strip()
            if not SUBJECT_START.match(left):
                break
            claims.append(left)
            start = boundary.end()
        remainder = sentence[start:].strip()
        if any(char.isalnum() for char in remainder):
            claims.append(remainder)
    return claims
