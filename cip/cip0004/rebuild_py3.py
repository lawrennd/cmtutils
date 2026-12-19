"""Rebuild the tables exported by export_py2.py in a modern Python, check them, and write Parquet.

Run after export_py2.py, with the modern environment (pandas 3, pyarrow). Nothing is written to the review store:
outputs go to the directory given by --out (default /tmp/oldpickles).

The recovered all_reviews is compared with the Python 3 re-saves in the store (all_reviews3, final_reviews3).
final_reviews has three score columns that mix text ('4.00') with numbers (4.33); every text value is checked to
parse as a number, then the columns are stored as floats, because Parquet cannot hold a mixed column.
"""
import argparse
import os
import pickle

import pandas as pd

STORE = os.path.expanduser("~/lawrennd@gmail.com/NIPS/NIPS 2014/NIPS Review Histories")


def rebuild(out, name):
    p = pickle.load(open(os.path.join(out, name + ".export.pkl"), "rb"), encoding="utf-8")
    cols = {}
    for c in p["columns"]:
        dtype, vals = p["data"][c]
        if dtype.startswith("datetime64"):
            cols[c] = pd.Series(pd.to_datetime([pd.NaT if v is None else v for v in vals], unit="ns"))
        else:
            cols[c] = pd.Series(vals, dtype=object if dtype == "object" else dtype)
    df = pd.DataFrame(cols, columns=p["columns"])
    df.index = pd.Index(p["index"], name=p["index_name"])
    return df


def differences(a, b):
    out = []
    if a.shape != b.shape or list(a.columns) != list(b.columns) or not (a.index == b.index).all():
        return ["shape, columns or index differ"]
    for c in a.columns:
        ma, mb = a[c].isna().values, b[c].isna().values
        if not (ma == mb).all():
            out.append(f"missing values differ in {c!r}")
            continue
        keep = ~ma
        if (a[c][keep].astype(object).values != b[c][keep].astype(object).values).any():
            out.append(f"values differ in {c!r}")
    return out


def normalise_scores(df):
    out = df.copy()
    for c in [c for c in df.columns if c.startswith("Review: Avg")]:
        numeric = pd.to_numeric(df[c], errors="coerce")
        assert not (numeric.isna() & df[c].notna()).any(), c + " has text that is not a number"
        assert all(float(a) == b for a, b in zip(df[c][numeric.notna()], numeric[numeric.notna()]))
        out[c] = numeric.astype(float)
    for c in ("Rank", "RankComment"):  # entirely empty in this table
        out[c] = out[c].astype("string")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", default="/tmp/oldpickles")
    parser.add_argument("--store", default=STORE, help="review store holding the Python 3 re-saves")
    args = parser.parse_args()

    recovered = rebuild(args.out, "all_reviews")
    print("all_reviews", recovered.shape)
    for ref in ("all_reviews3", "final_reviews3"):
        diff = differences(recovered, pd.read_pickle(os.path.join(args.store, ref + ".pickle")))
        print("  versus", ref + ":", "identical" if not diff else diff)
    recovered.to_parquet(os.path.join(args.out, "all_reviews.recovered.parquet"))

    final = rebuild(args.out, "final_reviews")
    print("final_reviews", final.shape, "(a different table: one row per paper)")
    final = normalise_scores(final)
    final.to_parquet(os.path.join(args.out, "final_reviews.recovered.parquet"))
    print("wrote Parquet files to", args.out)


if __name__ == "__main__":
    main()
