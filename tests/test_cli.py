from checker.cli import main


def test_cli_report(tmp_path, capsys):
    policy = tmp_path / "policy.txt"
    answer = tmp_path / "answer.txt"
    policy.write_text("Employees receive leave.", encoding="utf-8")
    answer.write_text("Employees receive leave.", encoding="utf-8")
    assert main(["--policy", str(policy), "--answer", str(answer)]) == 0
    output = capsys.readouterr().out
    for label in ("Claim 1:", "Verdict: SUPPORTED", "Evidence:", "Explanation:"):
        assert label in output


def test_cli_missing_file(tmp_path, capsys):
    missing = str(tmp_path / "missing.txt")
    assert main(["--policy", missing, "--answer", missing]) == 2
    assert "Error:" in capsys.readouterr().err
