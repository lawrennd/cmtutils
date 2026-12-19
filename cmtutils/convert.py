"""Convert the pickles in the review store to Parquet and JSON (CIP-0004).

Run as ``python -m cmtutils.convert`` (or ``scripts/convert_review_store.py``).
By default nothing is written to the store: each pickle is converted into a
temporary directory and verified, and the report says what ``--apply`` would
do. With ``--apply`` each converted file is verified against its source and
only then is a source pickle that lives in the store moved to ``archive/``.
Existing outputs are never overwritten.
"""
import argparse
import gzip
import json
import os
import re
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

CITES_DIR = "semantic-scholar-cites"
RAW_DIR = "semantic-scholar-raw"
ARCHIVE_DIR = "archive"

_DATE = r"(\d{4}-\d{2}-\d{2})"
_CITES = re.compile(_DATE + r"-semantic-scholar-(?:cites|info)\.pickle$")
_RAW = re.compile(_DATE + r"_semantic-scholar-info_dict\.pickle$")


# ---------------------------------------------------------------- comparison

def _plain(value):
    """Convert numpy containers and scalars to plain Python, recursively."""
    if isinstance(value, np.ndarray):
        return [_plain(v) for v in value.tolist()]
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    return value


def _comparable(value):
    """Plain Python with the numeric changes Parquet makes by design removed.

    A nested integer field that is sometimes missing is stored as a float
    (``2015`` comes back as ``2015.0``), and ``NaN`` stands for missing, so
    whole-number floats are compared as integers and ``NaN`` as ``None``.
    """
    value = _plain(value)
    if isinstance(value, float):
        if np.isnan(value):
            return None
        return int(value) if value.is_integer() else value
    if isinstance(value, list):
        return [_comparable(v) for v in value]
    if isinstance(value, dict):
        return {k: _comparable(v) for k, v in value.items()}
    return value


def _canonical(value):
    return json.dumps(_comparable(value), sort_keys=True, default=str)


def _is_nested(series):
    if series.dtype != object:
        return False
    return bool(series.dropna().map(lambda v: isinstance(v, (list, tuple, dict, np.ndarray))).any())


def frame_differences(original, converted):
    """Describe how a converted data frame differs in content from the original.

    Representation changes that Parquet makes by design are ignored: ``None``
    and ``NaN`` are both missing, text may change from ``object`` to a string
    dtype, nested lists may become NumPy arrays, and whole numbers inside
    nested records may become floats (see ``_comparable``). Returns a list of
    strings; an empty list means the contents are the same.
    """
    problems = []
    if original.shape != converted.shape:
        return ["shape " + str(original.shape) + " became " + str(converted.shape)]
    if list(original.columns) != list(converted.columns):
        return ["column names or order changed"]
    if not (original.index.astype(str) == converted.index.astype(str)).all():
        problems.append("index values changed")
    for column in original.columns:
        a, b = original[column], converted[column]
        if _is_nested(a) or _is_nested(b):
            if not (a.map(_canonical).values == b.map(_canonical).values).all():
                problems.append("nested column '" + str(column) + "' changed")
            continue
        missing_a, missing_b = a.isna(), b.isna()
        if not (missing_a.values == missing_b.values).all():
            problems.append("missing values in '" + str(column) + "' changed")
            continue
        keep = ~missing_a.values
        if not (a[keep].astype(object).values == b[keep].astype(object).values).all():
            problems.append("values in '" + str(column) + "' changed")
    return problems


# ---------------------------------------------------------------- conversion

def _convert_frame(df, out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_parquet(out_path)
    return frame_differences(df, pd.read_parquet(out_path))


def _convert_raw(data, out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with gzip.open(out_path, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    with gzip.open(out_path, "rt", encoding="utf-8") as f:
        back = json.load(f)
    if json.dumps(data, sort_keys=True) != json.dumps(back, sort_keys=True):
        return ["JSON round trip changed the data"]
    return []


def plan_for(path):
    """Work out what to do with a pickle: ``(kind, relative output path)``, or ``None`` to skip."""
    name = os.path.basename(path)
    m = _RAW.match(name)
    if m:
        return "raw", os.path.join(RAW_DIR, m.group(1) + ".json.gz")
    m = _CITES.match(name)
    if m:
        return "table", os.path.join(CITES_DIR, m.group(1) + ".parquet")
    return "table", os.path.splitext(name)[0] + ".parquet"


def _records_for(directory):
    return sorted(
        os.path.join(directory, f) for f in os.listdir(directory) if f.endswith(".pickle")
    )


def convert_one(source, store, apply, in_store):
    """Convert one pickle. Returns ``(status, detail)``.

    Statuses: ``converted``, ``would convert``, ``already converted``,
    ``empty``, ``unreadable``, ``not a table``, ``FAILED``.
    """
    if os.path.getsize(source) == 0:
        return "empty", "0 bytes"
    try:
        obj = pd.read_pickle(source)
    except Exception as err:
        return "unreadable", type(err).__name__ + ": " + str(err)[:100]

    kind, rel = plan_for(source)
    if kind == "table" and not isinstance(obj, pd.DataFrame):
        return "not a table", type(obj).__name__
    if kind == "raw" and not isinstance(obj, dict):
        return "FAILED", "expected a dict, found " + type(obj).__name__

    target = os.path.join(store, rel)
    check = _convert_frame if kind == "table" else _convert_raw

    if os.path.exists(target):
        # Never overwrite. If what is there matches the source, a rerun can still archive the source.
        back = pd.read_parquet(target) if kind == "table" else None
        if kind == "table":
            problems = frame_differences(obj, back)
        else:
            with gzip.open(target, "rt", encoding="utf-8") as f:
                problems = [] if json.dumps(obj, sort_keys=True) == json.dumps(json.load(f), sort_keys=True) else ["differs from source"]
        if problems:
            return "FAILED", "output exists and differs from source: " + "; ".join(problems)
        status, detail = "already converted", rel
    elif apply:
        problems = check(obj, target)
        if problems:
            if os.path.exists(target):
                os.remove(target)
            return "FAILED", "; ".join(problems)
        status, detail = "converted", rel
    else:
        with tempfile.TemporaryDirectory() as tmp:
            problems = check(obj, os.path.join(tmp, rel))
        if problems:
            return "FAILED", "; ".join(problems)
        return "would convert", rel

    if apply and in_store:
        archive = os.path.join(store, ARCHIVE_DIR)
        os.makedirs(archive, exist_ok=True)
        destination = os.path.join(archive, os.path.basename(source))
        if os.path.exists(destination):
            return "FAILED", "archive already holds " + os.path.basename(source)
        shutil.move(source, destination)
        detail += " (source archived)"
    return status, detail


def convert_store(store, also=(), apply=False, out=sys.stdout):
    """Convert every pickle in ``store`` (and copy-convert those in ``also``).

    Sources in ``also`` (for example a notebooks directory) are converted into
    the store but left where they are. Returns the list of
    ``(source, status, detail)`` results.
    """
    results = []
    sources = [(p, True) for p in _records_for(store)]
    for directory in also:
        sources += [(p, False) for p in _records_for(directory)]
    for source, in_store in sources:
        status, detail = convert_one(source, store, apply, in_store)
        results.append((source, status, detail))
        print(status.ljust(18) + os.path.basename(source) + "  " + detail, file=out, flush=True)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--store", help="review store directory (default: [review data] directory in ~/.cmt_user.cfg)")
    parser.add_argument("--also", action="append", default=[], metavar="DIR",
                        help="also convert pickles found in DIR, leaving the originals in place (repeatable)")
    parser.add_argument("--apply", action="store_true", help="write the converted files (default is a dry run)")
    args = parser.parse_args(argv)

    store = args.store
    if store is None:
        from cmtutils import nipsy
        store = nipsy.review_store
    if not os.path.isdir(store):
        parser.error("review store not found: " + store)

    print(("APPLYING to " if args.apply else "DRY RUN on ") + store, flush=True)
    results = convert_store(store, args.also, apply=args.apply)
    counts = {}
    for _, status, _ in results:
        counts[status] = counts.get(status, 0) + 1
    print("\nSummary: " + ", ".join(k + " " + str(v) for k, v in sorted(counts.items())))
    if not args.apply:
        print("Nothing was written. Run again with --apply to convert.")
    return 1 if counts.get("FAILED") else 0


if __name__ == "__main__":
    sys.exit(main())
