"""The pickle to Parquet/JSON conversion (CIP-0004)."""
import io
import os

import numpy as np
import pandas as pd
import pytest

from cmtutils import convert


def _reviews():
    return pd.DataFrame(
        {"ID": [1, 2, 3], "Confidential": [None, "yes", np.nan],
         "LastUpdated": pd.to_datetime(["2014-07-24", "2014-07-25", "2014-07-26"])},
    )


def _citations():
    return pd.DataFrame(
        {"venue": ["NeurIPS", None], "numCitedBy": [10, 3],
         "authors": [[{"name": "A"}, {"name": "B"}], []]},
        index=pd.Index(["1", "2"]),
    )


@pytest.fixture
def store(tmp_path):
    s = tmp_path / "store"
    s.mkdir()
    _reviews().to_pickle(s / "all_reviews3.pickle")
    _citations().to_pickle(s / "2021-06-11-semantic-scholar-cites.pickle")
    (s / "empty.pickle").write_bytes(b"")
    (s / "broken.pickle").write_bytes(b"not a pickle")
    pd.to_pickle({"not": "a table"}, s / "keys.pickle")
    return s


def _status(results):
    return {os.path.basename(src): status for src, status, _ in results}


def test_dry_run_reports_and_writes_nothing(store):
    before = sorted(os.listdir(store))
    results = convert.convert_store(str(store), out=io.StringIO())
    assert sorted(os.listdir(store)) == before
    assert _status(results) == {
        "all_reviews3.pickle": "would convert",
        "2021-06-11-semantic-scholar-cites.pickle": "would convert",
        "empty.pickle": "empty",
        "broken.pickle": "unreadable",
        "keys.pickle": "not a table",
    }


def test_apply_converts_verifies_and_archives(store):
    results = convert.convert_store(str(store), apply=True, out=io.StringIO())
    status = _status(results)
    assert status["all_reviews3.pickle"] == "converted"
    assert status["2021-06-11-semantic-scholar-cites.pickle"] == "converted"

    back = pd.read_parquet(store / "all_reviews3.parquet")
    assert back.shape == (3, 3) and back["Confidential"].isna().tolist() == [True, False, True]
    cites = pd.read_parquet(store / "semantic-scholar-cites" / "2021-06-11.parquet")
    assert len(cites["authors"].iloc[1]) == 0 and cites["authors"].iloc[0][1]["name"] == "B"

    archive = os.listdir(store / "archive")
    assert sorted(archive) == ["2021-06-11-semantic-scholar-cites.pickle", "all_reviews3.pickle"]
    assert not (store / "all_reviews3.pickle").exists()
    # unreadable, empty and non-table files are reported and left alone
    for name in ("empty.pickle", "broken.pickle", "keys.pickle"):
        assert (store / name).exists()


def test_rerun_is_idempotent(store):
    convert.convert_store(str(store), apply=True, out=io.StringIO())
    again = _status(convert.convert_store(str(store), apply=True, out=io.StringIO()))
    assert "all_reviews3.pickle" not in again  # already archived, nothing left to convert


def test_existing_output_is_never_overwritten(store):
    other = _reviews().iloc[:1]
    other.to_parquet(store / "all_reviews3.parquet")
    results = convert.convert_store(str(store), apply=True, out=io.StringIO())
    assert _status(results)["all_reviews3.pickle"] == "FAILED"
    assert len(pd.read_parquet(store / "all_reviews3.parquet")) == 1  # untouched
    assert (store / "all_reviews3.pickle").exists()  # not archived


def test_matching_existing_output_lets_source_be_archived(store):
    _reviews().to_parquet(store / "all_reviews3.parquet")
    status = _status(convert.convert_store(str(store), apply=True, out=io.StringIO()))
    assert status["all_reviews3.pickle"] == "already converted"
    assert (store / "archive" / "all_reviews3.pickle").exists()


def test_also_directory_is_converted_but_left_in_place(store, tmp_path):
    notebooks = tmp_path / "notebooks"
    notebooks.mkdir()
    _citations().to_pickle(notebooks / "2024-12-12-semantic-scholar-info.pickle")
    raw = {"1": {"title": "A", "citations": [{"paperId": "x"}]}}
    pd.to_pickle(raw, notebooks / "2024-12-12_semantic-scholar-info_dict.pickle")

    convert.convert_store(str(store), also=[str(notebooks)], apply=True, out=io.StringIO())

    assert (store / "semantic-scholar-cites" / "2024-12-12.parquet").exists()
    assert (store / "semantic-scholar-raw" / "2024-12-12.json.gz").exists()
    assert sorted(os.listdir(notebooks)) == [
        "2024-12-12-semantic-scholar-info.pickle",
        "2024-12-12_semantic-scholar-info_dict.pickle",
    ]


def test_frame_differences_ignores_representation_but_catches_content():
    a = pd.DataFrame({"x": ["a", None, np.nan], "n": [[1], [], [2, 3]]})
    b = pd.DataFrame({"x": pd.array(["a", None, None], dtype="string"),
                      "n": [np.array([1]), np.array([]), np.array([2, 3])]})
    assert convert.frame_differences(a, b) == []

    changed = b.copy()
    changed.loc[0, "x"] = "z"
    assert convert.frame_differences(a, changed) == ["values in 'x' changed"]
    changed = b.copy()
    changed["n"] = [np.array([1]), np.array([]), np.array([9])]
    assert convert.frame_differences(a, changed) == ["nested column 'n' changed"]
    assert "shape" in convert.frame_differences(a, b.iloc[:2])[0]
    gap = b.copy()
    gap.loc[1, "x"] = "filled"
    assert convert.frame_differences(a, gap) == ["missing values in 'x' changed"]


def test_nested_whole_number_floats_are_not_content_changes():
    a = pd.DataFrame({"n": [[{"year": 2015, "t": "x"}, {"year": None, "t": "y"}]]})
    b = pd.DataFrame({"n": [np.array([{"year": 2015.0, "t": "x"}, {"year": np.nan, "t": "y"}], dtype=object)]})
    assert convert.frame_differences(a, b) == []
    c = pd.DataFrame({"n": [np.array([{"year": 2016.0, "t": "x"}, {"year": np.nan, "t": "y"}], dtype=object)]})
    assert convert.frame_differences(a, c) == ["nested column 'n' changed"]
    d = pd.DataFrame({"n": [np.array([{"year": 2015.5, "t": "x"}, {"year": np.nan, "t": "y"}], dtype=object)]})
    assert convert.frame_differences(a, d) == ["nested column 'n' changed"]


def test_nested_year_with_missing_values_survives_real_parquet_roundtrip(tmp_path):
    original = pd.DataFrame({"citations": [[{"year": 2015, "t": "x"}], [{"year": None, "t": "y"}]]},
                            index=["1", "2"])
    problems = convert._convert_frame(original, str(tmp_path / "out.parquet"))
    assert problems == []


def test_main_exit_status_and_dry_run_message(store, capsys):
    assert convert.main(["--store", str(store)]) == 0
    assert "Nothing was written" in capsys.readouterr().out
    _reviews().iloc[:1].to_parquet(store / "all_reviews3.parquet")
    assert convert.main(["--store", str(store), "--apply"]) == 1
