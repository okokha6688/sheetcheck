import pytest

from sheetcheck import SheetCheckError, compare_tables, read_table


def test_identical_tables_match():
    rows = [{"id": "A1", "amount": "100.00"}, {"id": "A2", "amount": "50"}]
    report = compare_tables(rows, list(rows), key="id")
    assert report.ok
    assert report.matched_rows == 2
    assert report.mismatches == []


def test_numeric_mismatch_is_reported_with_difference():
    left = [{"id": "A1", "amount": "100.00"}]
    right = [{"id": "A1", "amount": "99.50"}]
    report = compare_tables(left, right, key="id")
    assert not report.ok
    assert len(report.mismatches) == 1
    m = report.mismatches[0]
    assert (m.key, m.column) == ("A1", "amount")
    assert m.difference == pytest.approx(0.5)


def test_tolerance_absorbs_rounding():
    left = [{"id": "A1", "amount": "100.004"}]
    right = [{"id": "A1", "amount": "100.00"}]
    assert compare_tables(left, right, key="id", tolerance=0.01).ok
    assert not compare_tables(left, right, key="id").ok


def test_thousands_separators_and_percent_are_numeric():
    left = [{"id": "A1", "amount": "1,200.50", "rate": "3.5%"}]
    right = [{"id": "A1", "amount": 1200.5, "rate": 3.5}]
    assert compare_tables(left, right, key="id").ok


def test_missing_and_extra_rows():
    left = [{"id": "A1", "v": "1"}, {"id": "A2", "v": "2"}]
    right = [{"id": "A1", "v": "1"}, {"id": "A3", "v": "3"}]
    report = compare_tables(left, right, key="id")
    assert report.missing_in_right == ["A2"]
    assert report.extra_in_right == ["A3"]
    assert report.matched_rows == 1


def test_text_mismatch_and_ignore_case():
    left = [{"id": "A1", "status": "Active"}]
    right = [{"id": "A1", "status": "active"}]
    assert not compare_tables(left, right, key="id").ok
    assert compare_tables(left, right, key="id", ignore_case=True).ok


def test_ignore_columns():
    left = [{"id": "A1", "v": "1", "updated_at": "2026-01-01"}]
    right = [{"id": "A1", "v": "1", "updated_at": "2026-02-01"}]
    assert compare_tables(left, right, key="id", ignore_columns=["updated_at"]).ok


def test_duplicate_key_is_an_error():
    rows = [{"id": "A1", "v": "1"}, {"id": "A1", "v": "2"}]
    with pytest.raises(SheetCheckError, match="duplicate key"):
        compare_tables(rows, rows, key="id")


def test_missing_key_column_is_an_error():
    with pytest.raises(SheetCheckError, match="no key column"):
        compare_tables([{"x": "1"}], [{"x": "1"}], key="id")


def test_read_csv_and_compare(tmp_path):
    left = tmp_path / "left.csv"
    right = tmp_path / "right.csv"
    left.write_text("id,amount\nA1,100\nA2,50\n", encoding="utf-8")
    right.write_text("id,amount\nA1,100\nA2,51\n", encoding="utf-8")
    report = compare_tables(read_table(left), read_table(right), key="id")
    assert [m.key for m in report.mismatches] == ["A2"]


def test_read_xlsx_and_compare(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    for name, amount in [("a.xlsx", 100), ("b.xlsx", 100)]:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["id", "amount"])
        ws.append(["A1", amount])
        wb.save(tmp_path / name)
    report = compare_tables(
        read_table(tmp_path / "a.xlsx"), read_table(tmp_path / "b.xlsx"), key="id"
    )
    assert report.ok


def test_markdown_and_json_reports():
    report = compare_tables([{"id": "A1", "v": "1"}], [{"id": "A1", "v": "2"}], key="id")
    assert "DIFFERENCES FOUND" in report.to_markdown()
    assert '"mismatch_count": 1' in report.to_json()
