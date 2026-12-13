import io
import subprocess
import sys

import pandas as pd
import pytest

from csvdoctor.cleaner import clean, load
from csvdoctor.diagnosis import CHOICES, EXAMPLE, plan, profile, script


def test_findings_and_no_changes_without_consent():
    df = load(EXAMPLE, "demo.csv")
    report = profile(df)
    assert {
        "duplicates",
        "missing",
        "category variants",
        "invalid or unsupported dates",
        "possible outliers",
        "mixed units",
        "German number format",
    } <= {i["issue"] for i in report["issues"]}
    pd.testing.assert_frame_equal(df, clean(df, plan(report, [])))


def test_generated_script_matches_reviewed_output_and_keeps_source(tmp_path):
    df = load(EXAMPLE, "demo.csv")
    df = df.rename(columns={"price": 'price\'s "EUR"'})
    # Keep one reviewed header with punctuation in both the plan and the input.
    inp = tmp_path / "input.csv"
    df.to_csv(inp, index=False)
    before = inp.read_bytes()
    actions = plan(profile(df), CHOICES)
    (tmp_path / "clean.py").write_text(script(actions))
    out = tmp_path / "output.csv"
    subprocess.run(
        [sys.executable, str(tmp_path / "clean.py"), str(inp), str(out)], check=True
    )
    expected = clean(df, actions)
    assert (
        len(expected) == 5
        and expected.iloc[0, 2] == "1234.56"
        and expected.iloc[0, 0] == "001"
    )
    assert (
        out.read_text() == expected.to_csv(index=False) and inp.read_bytes() == before
    )


def test_excel_and_malformed_inputs():
    buf = io.BytesIO()
    pd.DataFrame({"part": ["003", "004"]}).to_excel(buf, index=False)
    assert load(buf.getvalue(), "table.xlsx")["part"].tolist() == ["003", "004"]
    with pytest.raises(ValueError):
        load(b"x,x\n1,2\n", "x.csv")
    frame = load(b"x\nother\n", "f.csv")
    with pytest.raises(ValueError, match="headers"):
        clean(frame, {"columns": ["y"]})


def test_mixed_text_column_not_scheduled_for_numeric_conversion():
    df = load(b'price\n"1,25"\nask supplier\n', "price.csv")
    assert "price" not in profile(df)["numbers"]
