# Grounded or Not

A local Python CLI that checks an answer against a reference policy. It produces a verdict, policy evidence and an explanation for each extracted claim. The checker uses deterministic text rules and makes no external AI calls.

## Installation

Use Python 3.10 or newer. From the project directory, create and activate a virtual environment, then install the project and test dependency.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
```

The checker itself uses only the standard library. Installing the test extra installs pytest.

## Usage

Provide UTF-8 text files for the policy and answer.

```powershell
python -m checker.cli --policy examples/policy.txt --answer examples/supported.txt
python -m checker.cli --policy examples/policy.txt --answer examples/unsupported.txt
python -m checker.cli --policy examples/policy.txt --answer examples/partially_supported.txt
python -m pytest -q
```

After installation, `grounded-check` is also available. Use `--threshold 0.7` to change the minimum overlap for retrieving related evidence. The default is 0.5. Invalid input or file errors produce exit code 2. A completed report returns 0 regardless of verdicts.

## Architecture

`checker/claims.py` splits text into sentences and extracts simple claims. `checker/verifier.py` retrieves policy sentences and applies verdict rules. `checker/cli.py` reads files and prints reports. The `examples` directory contains a shared policy and three answers. The `tests` directory covers extraction, verification and CLI behavior.

## Design decisions

1. Split answers at sentence boundaries and at selected semicolons or conjunctions followed by an explicit subject. Keep wrapped lines and potentially scoped qualifiers together. Preserve policy sentences for evidence.
2. Mark a claim `SUPPORTED` only when its complete text matches a policy sentence after case, whitespace and terminal period or exclamation mark normalization, and no other policy sentence has the same key wording with opposite explicit negation. Questions do not receive support.
3. Otherwise, rank policy sentences by the fraction of claim content words they share. Require at least two shared words and the configured threshold.
4. For related sentences, differing digit-based numeric values or explicit negation produce `UNSUPPORTED`. Other nonmatching claims receive `PARTIALLY_SUPPORTED` with unmatched words or a phrasing warning. Without a sufficiently related sentence, return `UNSUPPORTED` with no evidence.

Evidence for an unsupported claim can be a related sentence that contradicts it. A partial verdict means lexical similarity needs review. Word overlap cannot establish that any part of a claim is true.

## Limitations

The checker does not understand meaning, paraphrases, relationships, scope, exceptions or complex negation. It can miss relevant evidence, and numeric checks compare digit-based values without interpreting units or number words. Sentence splitting can mishandle abbreviations and complex clauses. Exact text can still be misleading when context lies elsewhere in the policy. Review consequential results manually.

## Future improvements

Add domain-specific numeric and conditional rules, improve sentence and claim segmentation, and evaluate against a labeled set of paraphrases and contradictions. An optional local entailment model could be evaluated separately if resources permit.
