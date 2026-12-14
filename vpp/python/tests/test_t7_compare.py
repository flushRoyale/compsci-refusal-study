"""The T7 comparison script on Python-vs-Python copies (no R output used)."""
import shutil
from pathlib import Path

import pandas as pd
import pytest

import t7_compare as t7

RUN = Path(__file__).resolve().parents[2] / "results" / "python" / "20261213T090325Z_SF_2026-04"


@pytest.fixture
def copy(tmp_path):
    if not RUN.exists():
        pytest.skip("published Python run not present")
    d = tmp_path / "Rlike_SF_2026-04"
    shutil.copytree(RUN, d)
    return d


def test_self_comparison_passes(copy):
    df = t7.compare_runs(RUN, copy)
    t = df[df.kind == "T7"]
    assert len(t) == 11 and t.passed.all()          # S1, S4, and S2/S3/S4n at three alphas
    assert (df[df.kind == "info"].note == "").all()


def test_r_style_blanks_and_number_format_match(copy):
    s = pd.read_csv(copy / "summary.csv", dtype=str, keep_default_na=False)
    s["alpha"] = s["alpha"].replace("", "NA").str.replace("0.5", "0.50", regex=False)
    s = s.iloc[::-1]                                 # row order must not matter
    s.to_csv(copy / "summary.csv", index=False)
    assert t7.compare_runs(RUN, copy).query("kind == 'T7'").passed.all()


def test_difference_beyond_tolerance_fails(copy):
    s = pd.read_csv(copy / "summary.csv")
    i = s.index[(s.scenario == "S3") & (s.alpha == 0.5)][0]
    s.loc[i, "total_cost"] += 0.01                   # 1 cent: above abs 1e-4 and rel 1e-6 here
    s.to_csv(copy / "summary.csv", index=False)
    t = t7.compare_runs(RUN, copy).query("kind == 'T7'")
    assert (~t.passed).sum() == 1 and t[~t.passed].key.iloc[0] == "scenario=S3,alpha=0.5"


def test_difference_within_tolerance_passes(copy):
    s = pd.read_csv(copy / "summary.csv")
    s["total_cost"] += 5e-5
    s.to_csv(copy / "summary.csv", index=False)
    assert t7.compare_runs(RUN, copy).query("kind == 'T7'").passed.all()


def test_missing_row_fails(copy):
    s = pd.read_csv(copy / "summary.csv")
    s[s.scenario != "S4"].to_csv(copy / "summary.csv", index=False)
    t = t7.compare_runs(RUN, copy).query("kind == 'T7'")
    assert list(t[~t.passed].note) == ["row missing on the R side"]


def test_missing_column_is_a_clear_error(copy):
    s = pd.read_csv(copy / "summary.csv").drop(columns="alpha")
    s.to_csv(copy / "summary.csv", index=False)
    with pytest.raises(ValueError, match="alpha"):
        t7.compare_runs(RUN, copy)


def test_info_differences_do_not_fail(copy):
    s = pd.read_csv(copy / "summary.csv")
    s["export_kWh"] += 10.0                          # another optimal dispatch
    s.to_csv(copy / "summary.csv", index=False)
    df = t7.compare_runs(RUN, copy)
    assert df.query("kind == 'T7'").passed.all()
    assert (df.query("kind == 'info'").note == "differs (info only)").sum() == 11


def test_auto_pairing_and_cli(tmp_path, copy):
    r_root = tmp_path / "R"
    r_root.mkdir()
    shutil.move(str(copy), r_root / "anyname_SF_2026-04")
    rc = t7.main(["--pair", str(RUN), str(r_root / "anyname_SF_2026-04"), "--out", str(tmp_path / "o")])
    assert rc == 0 and (tmp_path / "o" / "t7_comparison.csv").exists()
    pairs, unpaired = t7.auto_pairs(RUN.parent, "20261213T090325Z", r_root)
    assert [p.name for p, _ in pairs] == ["20261213T090325Z_SF_2026-04"]
    assert len(unpaired) == 9                        # the other market-months have no R folder here


def test_r_per_alpha_layout_is_merged(tmp_path):
    """R-like layout: one folder per alpha, alpha only in run.json, S1 and S4 repeated in each."""
    if not RUN.exists():
        pytest.skip("published Python run not present")
    s = pd.read_csv(RUN / "summary.csv", dtype=str, keep_default_na=False)
    v = pd.read_csv(RUN / "value.csv", dtype=str, keep_default_na=False)
    r_root = tmp_path / "R"
    for a in ("0.0", "0.5", "1.0"):
        d = r_root / f"x_py-profiles-1_a{a}_sf_2026-04"
        d.mkdir(parents=True)
        rows = s[(s.alpha == a) | (s.alpha == "")].drop(columns="alpha")
        rows.to_csv(d / "summary.csv", index=False)
        v[(v.alpha == a) & (v.beta == "0.0")].to_csv(d / "value.csv", index=False)
        (d / "run.json").write_text(f'{{"market": "sf", "month": "2026-04", "alpha": {a}}}')
    pairs, unpaired = t7.per_alpha_pairs(RUN.parent, "20261213T090325Z", r_root, "*", tmp_path / "m")
    assert len(pairs) == 1 and len(unpaired) == 9
    df = t7.compare_runs(*pairs[0])
    t = df.query("kind == 'T7'")
    assert len(t) == 11 and t.passed.all()
    assert pd.read_csv(pairs[0][1] / "r_consistency.csv").passed.all()
