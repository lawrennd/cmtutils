"""nipsy loaders and savers for the Parquet/JSON layout (CIP-0004)."""
import textwrap

import pandas as pd


def _cfg(store):
    return f"""
        [review data]
        directory = {store}
        file = all_reviews3.pickle
        final_decisions = decisions.xlsx
        outlet_name_mapping = mapping.yaml
        """


def _citations():
    return pd.DataFrame(
        {"venue": ["NeurIPS", None], "numCitedBy": [10, 3],
         "authors": [[{"name": "A"}, {"name": "B"}], []]},
        index=pd.Index(["1", "2"], name="id"),
    )


def test_citation_roundtrip_and_dates(run_isolated, tmp_path):
    store = tmp_path / "store"
    store.mkdir()
    _citations().to_pickle(store / "2021-06-11-semantic-scholar-cites.pickle")
    out = run_isolated(
        """
        import pandas as pd
        import cmtutils.nipsy as nipsy
        df = pd.DataFrame({'venue': ['NeurIPS', None], 'numCitedBy': [10, 3],
                           'authors': [[{'name': 'A'}], []]}, index=['1', '2'])
        path = nipsy.save_citation_counts(df, '2024-12-12')
        assert path.endswith('semantic-scholar-cites/2024-12-12.parquet'), path
        back = nipsy.load_citation_counts('2024-12-12')
        assert back['numCitedBy'].tolist() == [10, 3]
        assert len(back['authors'].iloc[1]) == 0 and back['authors'].iloc[0][0]['name'] == 'A'
        # the older pickle layout is still read
        assert nipsy.load_citation_counts('2021-06-11').shape == (2, 3)
        assert nipsy.citation_dates() == ['2021-06-11', '2024-12-12']
        print('ok')
        """,
        user_cfg=_cfg(store),
    )
    assert out.strip() == "ok"


def test_parquet_preferred_over_pickle(run_isolated, tmp_path):
    store = tmp_path / "store"
    (store / "semantic-scholar-cites").mkdir(parents=True)
    pickled = _citations()
    pickled["numCitedBy"] = [1, 1]
    pickled.to_pickle(store / "2024-12-12-semantic-scholar-cites.pickle")
    _citations().to_parquet(store / "semantic-scholar-cites" / "2024-12-12.parquet")
    out = run_isolated(
        """
        import cmtutils.nipsy as nipsy
        assert nipsy.load_citation_counts('2024-12-12')['numCitedBy'].tolist() == [10, 3]
        print('ok')
        """,
        user_cfg=_cfg(store),
    )
    assert out.strip() == "ok"


def test_missing_snapshot_error_names_paths_and_dates(run_isolated, tmp_path):
    store = tmp_path / "store"
    store.mkdir()
    _citations().to_pickle(store / "2021-06-11-semantic-scholar-cites.pickle")
    out = run_isolated(
        """
        import cmtutils.nipsy as nipsy
        try:
            nipsy.load_citation_counts('2030-01-01')
        except FileNotFoundError as err:
            print(err)
        """,
        user_cfg=_cfg(store),
    )
    assert "semantic-scholar-cites/2030-01-01.parquet" in out
    assert "2030-01-01-semantic-scholar-cites.pickle" in out
    assert "2021-06-11" in out


def test_review_history_prefers_parquet_and_falls_back(run_isolated, tmp_path):
    store = tmp_path / "store"
    store.mkdir()
    reviews = pd.DataFrame({"ID": [1, 2], "LastUpdated": pd.to_datetime(["2014-07-24", "2014-07-25"])})
    reviews.to_pickle(store / "all_reviews3.pickle")
    code = """
        import cmtutils.nipsy as nipsy
        print(len(nipsy.load_review_history()))
        """
    assert run_isolated(code, user_cfg=_cfg(store)).strip() == "2"  # pickle fallback
    reviews.iloc[:1].to_parquet(store / "all_reviews3.parquet")
    assert run_isolated(code).strip() == "1"  # parquet wins


def test_review_history_missing_names_both_paths(run_isolated, tmp_path):
    store = tmp_path / "store"
    store.mkdir()
    out = run_isolated(
        """
        import cmtutils.nipsy as nipsy
        try:
            nipsy.load_review_history()
        except FileNotFoundError as err:
            print(err)
        """,
        user_cfg=_cfg(store),
    )
    assert "all_reviews3.parquet" in out and "all_reviews3.pickle" in out


def test_raw_responses_roundtrip(run_isolated, tmp_path):
    store = tmp_path / "store"
    store.mkdir()
    out = run_isolated(
        """
        import os
        import cmtutils.nipsy as nipsy
        raw = {'1': {'title': 'A', 'citations': [{'paperId': 'x'}]}, '2': {'title': 'B'}}
        path = nipsy.save_raw_responses(raw, '2024-12-12')
        assert path.endswith('semantic-scholar-raw/2024-12-12.json.gz'), path
        assert nipsy.load_raw_responses('2024-12-12') == raw
        try:
            nipsy.load_raw_responses('2000-01-01')
        except FileNotFoundError:
            print('ok')
        """,
        user_cfg=_cfg(store),
    )
    assert out.strip() == "ok"
