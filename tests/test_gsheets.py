import pandas as pd
import pytest

from cmtutils import gsheets


class FakeSpread:
    """Stands in for gspread_pandas.Spread, recording calls instead of contacting Google."""

    def __init__(self, rows):
        self.rows = rows  # list of lists, the whole worksheet
        self.calls = []

    def sheet_to_df(self, index=1, header_rows=1, start_row=1):
        self.calls.append(("sheet_to_df", index, header_rows, start_row))
        header = self.rows[start_row - 1]
        body = self.rows[start_row:]
        return pd.DataFrame(body, columns=header)

    def update_cells(self, start, end, vals):
        self.calls.append(("update_cells", start, end, vals))

    def df_to_sheet(self, df, **kwargs):
        self.calls.append(("df_to_sheet", df, kwargs))


def test_read_uses_first_column_as_index_and_empty_as_nan():
    spread = FakeSpread([["group", "email"], ["1", "a@x.org"], ["1", ""]])
    df = gsheets.Sheet("key", spread=spread).read()
    assert df.index.name == "group"
    assert df.index.tolist() == ["1", "1"]
    assert pd.isna(df["email"].iloc[1])


def test_read_header_row_skips_comment():
    spread = FakeSpread([["a comment"], ["paper", "notes"], ["17", "ok"]])
    df = gsheets.Sheet("key", header_row=2, spread=spread).read()
    assert spread.calls[0] == ("sheet_to_df", None, 1, 2)
    assert df.loc["17", "notes"] == "ok"


def test_read_column_fields_rename_by_position():
    spread = FakeSpread([["Timestamp", "Your name", "Your email"], ["t", "Ada", "ada@x.org"]])
    df = gsheets.Sheet("key", index_field="Email", spread=spread).read(
        column_fields={"2": "Name", "3": "Email"}
    )
    assert df.index.tolist() == ["ada@x.org"]
    assert list(df.columns) == ["Timestamp", "Name"]


def test_read_missing_index_field_raises():
    spread = FakeSpread([["a", "b"], ["1", "2"]])
    with pytest.raises(ValueError, match="Index column 'Email'"):
        gsheets.Sheet("key", index_field="Email", spread=spread).read()


def test_write_places_comment_and_table():
    spread = FakeSpread([])
    df = pd.DataFrame({"notes": ["x"]}, index=pd.Index(["17"], name="paper"))
    gsheets.Sheet("key", header_row=2, spread=spread).write(df, comment="Click me")
    assert spread.calls[0] == ("update_cells", (1, 1), (1, 1), ["Click me"])
    name, written, kwargs = spread.calls[1]
    assert written is df
    assert kwargs["start"] == (2, 1) and kwargs["index"] is True


def test_write_comment_needs_room_above_headers():
    with pytest.raises(ValueError, match="header_row of at least 2"):
        gsheets.Sheet("key", spread=FakeSpread([])).write(pd.DataFrame(), comment="c")


def test_drive_store_post_processes_reviewer_entries(monkeypatch):
    import cmtutils.cmtutils as cu

    rows = [["Name", "Email", "ScholarID"],
            ["Ada Lovelace", "  Ada@X.org ", "https://scholar.google.com/citations?user=abc&hl=en"]]
    real_sheet = gsheets.Sheet
    monkeypatch.setattr(
        cu.gsheets, "Sheet",
        lambda key, worksheet=None, header_row=1: real_sheet(key, worksheet, header_row, spread=FakeSpread(rows)),
    )
    monkeypatch.setattr(cu, "split_names", lambda names: (names, names, names))
    ds = cu.Drive_store("key", "Responses")
    ds.read()
    assert ds.reviewers.loc[0, "Email"] == "ada@x.org"
    assert ds.reviewers.loc[0, "ScholarID"] == "abc"
