#!/usr/bin/env python
"""Convert the review store from pickle to Parquet and JSON. See cmtutils/convert.py and CIP-0004."""
import sys

from cmtutils.convert import main

if __name__ == "__main__":
    sys.exit(main())
