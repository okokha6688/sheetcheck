from sheetcheck.cli import main


def _write(path, text):
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_cli_exit_zero_when_tables_agree(tmp_path, capsys):
    left = _write(tmp_path / "l.csv", "id,amount\nA1,100\n")
    right = _write(tmp_path / "r.csv", "id,amount\nA1,100.00\n")
    assert main(["compare", left, right, "--key", "id"]) == 0
    assert "OK" in capsys.readouterr().out


def test_cli_exit_one_and_json_on_mismatch(tmp_path, capsys):
    left = _write(tmp_path / "l.csv", "id,amount\nA1,100\n")
    right = _write(tmp_path / "r.csv", "id,amount\nA1,90\n")
    assert main(["compare", left, right, "--key", "id", "--format", "json"]) == 1
    out = capsys.readouterr().out
    assert '"mismatch_count": 1' in out


def test_cli_exit_two_on_missing_file(tmp_path, capsys):
    right = _write(tmp_path / "r.csv", "id,amount\nA1,90\n")
    assert main(["compare", str(tmp_path / "nope.csv"), right, "--key", "id"]) == 2
    assert "error" in capsys.readouterr().err


def test_cli_writes_markdown_report_file(tmp_path):
    left = _write(tmp_path / "l.csv", "id,amount\nA1,100\n")
    right = _write(tmp_path / "r.csv", "id,amount\nA1,90\n")
    out_file = tmp_path / "report.md"
    code = main(
        ["compare", left, right, "--key", "id", "--format", "markdown", "--out", str(out_file)]
    )
    assert code == 1
    assert "Cell mismatches" in out_file.read_text(encoding="utf-8")
