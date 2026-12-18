import pandas as pd


def _write_store(store):
    store.mkdir()
    decisions = pd.DataFrame({
        "index": [1, 2, 3],
        "Status": ["Poster", "Reject", "Oral"],
        "quality": ["6,7", "3,4", "8,9"],
        "impact": ["1,2", "1,1", "2,2"],
        "calibrated_quality": ["0.5,0.7", "-1,-0.5", "1.2,1.4"],
        "confidence": ["3,4", "2,3", "5,5"],
    })
    semantic = pd.DataFrame({"ID": [1, 2, 3], "S2CRID": [11.0, 22.0, float("nan")]})
    with pd.ExcelWriter(store / "decisions.xlsx") as writer:
        decisions.to_excel(writer, sheet_name="Final Decisions", index=False)
        semantic.to_excel(writer, sheet_name="Semantic Impact", index=False)
    citations = pd.DataFrame(
        {"venue": ["NeurIPS", "", "NeurIPS"], "arxivId": [None, "1234.5678", None],
         "numCitedBy": [10, 3, 50]},
        index=["1", "2", "3"],
    )
    citations.to_pickle(store / "2024-12-12-semantic-scholar-cites.pickle")


def test_loaders_and_join(run_isolated, tmp_path):
    store = tmp_path / "store"
    _write_store(store)
    out = run_isolated(
        """
        import cmtutils.nipsy as nipsy
        decisions = nipsy.load_decisions()
        assert list(decisions.index) == ['1', '2', '3']
        nipsy.augment_decisions(decisions)
        assert abs(decisions.loc['1', 'average_quality'] - 6.5) < 1e-12
        assert decisions['accept'].tolist() == [True, False, True]
        ids = nipsy.load_semantic_ids()
        assert ids.shape[0] == 3
        citations = nipsy.load_citation_counts(date='2024-12-12')
        joindf = nipsy.join_decisions_citations(decisions, citations)
        assert joindf.loc['2', 'venue'] == 'ArXiv'
        assert joindf['published'].tolist() == [True, False, True]
        print('ok')
        """,
        user_cfg=f"""
        [review data]
        directory = {store}
        file = all_reviews.pickle
        final_decisions = decisions.xlsx
        outlet_name_mapping = mapping.yaml
        """,
    )
    assert out.strip() == "ok"


def test_augment_handles_missing_scores(run_isolated):
    out = run_isolated("""
        import numpy as np
        import pandas as pd
        import cmtutils.nipsy as nipsy
        decisions = pd.DataFrame({
            'Status': ['Poster', 'Reject'],
            'quality': ['6,7', np.nan], 'impact': ['1,2', np.nan],
            'calibrated_quality': ['0.5,0.7', np.nan], 'confidence': ['3,4', np.nan],
        })
        nipsy.augment_decisions(decisions)
        assert np.isnan(decisions.loc[1, 'average_quality'])
        print('ok')
    """)
    assert out.strip() == "ok"
