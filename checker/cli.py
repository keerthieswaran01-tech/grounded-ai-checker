"""Command-line entry point for the checker."""

import argparse
from pathlib import Path
import sys

from checker.verifier import verify_answer


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check an answer against a reference policy.")
    parser.add_argument("--policy", type=Path, required=True, help="UTF-8 policy text file")
    parser.add_argument("--answer", type=Path, required=True, help="UTF-8 answer text file")
    parser.add_argument("--threshold", type=float, default=0.5, help="Minimum claim-word overlap (default: 0.5)")
    args = parser.parse_args(argv)
    try:
        policy = args.policy.read_text(encoding="utf-8")
        answer = args.answer.read_text(encoding="utf-8")
        results = verify_answer(policy, answer, args.threshold)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    for index, result in enumerate(results, 1):
        print(f"Claim {index}: {result.claim}")
        print(f"Verdict: {result.verdict.value}")
        print(f"Evidence: {result.evidence or '(none found)'}")
        print(f"Explanation: {result.explanation}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
