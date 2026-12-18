def test_import_without_user_config_or_googoal(run_isolated):
    out = run_isolated("""
        import sys
        sys.modules['googoal'] = None  # any import of googoal now fails
        sys.modules['gspread_pandas'] = None
        import cmtutils
        import cmtutils.nipsy
        import cmtutils.plot
        import cmtutils.gsheets
        print('ok')
    """)
    assert out.strip() == "ok"


def test_sheet_without_gspread_pandas_explains_extra(run_isolated):
    out = run_isolated("""
        import sys
        sys.modules['gspread_pandas'] = None
        from cmtutils import gsheets
        try:
            gsheets.Sheet('some-key')
        except ImportError as err:
            print(err)
    """)
    assert "cmtutils[sheets]" in out
