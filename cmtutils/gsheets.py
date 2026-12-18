# Interface between Google Sheets and pandas, built on gspread-pandas.
import os

import numpy as np
import pandas as pd

from cmtutils.config import config


def _spread_class():
    try:
        from gspread_pandas import Spread
    except ImportError as err:
        raise ImportError(
            "Google Sheets support requires gspread-pandas. "
            "Install it with: pip install 'cmtutils[sheets]'"
        ) from err
    return Spread


def spread_config():
    """Return the gspread-pandas credentials configuration.

    The path is taken from ``gspread_pandas_config`` in the
    ``[google docs]`` section of the cmtutils configuration. If that is
    empty, ``None`` is returned and gspread-pandas falls back to
    ``~/.config/gspread_pandas/google_secret.json``.
    """
    path = os.path.expandvars(
        config.get("google docs", "gspread_pandas_config", fallback="")
    ).strip()
    if not path:
        return None
    from gspread_pandas import conf

    path = os.path.expanduser(path)
    return conf.get_config(
        conf_dir=os.path.dirname(path), file_name=os.path.basename(path)
    )


class Sheet:
    """A worksheet in a Google spreadsheet, read and written as a pandas data frame.

    :param key: the spreadsheet key (the long identifier in the sheet's URL).
    :type key: str
    :param worksheet: worksheet title or zero-based position (default the first worksheet).
    :type worksheet: str or int
    :param header_row: the (one-based) row holding the column headers. Rows above it are free text, for example a comment written by ``write``.
    :type header_row: int
    :param index_field: column to use as the index on reading (default the first column).
    :type index_field: str
    :param create: create the worksheet if it does not exist.
    :type create: bool
    :param spread: an existing ``gspread_pandas.Spread`` to use instead of opening one.
    """

    def __init__(self, key, worksheet=None, header_row=1, index_field=None,
                 create=False, spread=None):
        self.key = key
        self.header_row = header_row
        self.index_field = index_field
        if spread is None:
            Spread = _spread_class()
            spread = Spread(
                key,
                sheet=0 if worksheet is None else worksheet,
                config=spread_config(),
                create_sheet=create,
            )
        self.spread = spread

    @property
    def url(self):
        return "https://docs.google.com/spreadsheets/d/" + self.key + "/"

    def read(self, column_fields=None):
        """Read the worksheet into a data frame.

        Empty cells are returned as NaN; other values are returned as strings.

        :param column_fields: rename columns by position, mapping one-based column numbers (as strings) to names, for example ``{'1': 'Name', '4': 'Email'}``.
        :type column_fields: dict
        """
        df = self.spread.sheet_to_df(
            index=None, header_rows=1, start_row=self.header_row
        )
        df = df.replace("", np.nan)
        if column_fields:
            df.columns = [
                column_fields.get(str(i + 1), column)
                for i, column in enumerate(df.columns)
            ]
        index_field = self.index_field or df.columns[0]
        if index_field not in df.columns:
            raise ValueError(
                "Index column '" + index_field + "' not found in header row "
                + str(self.header_row) + " of Google spreadsheet " + self.url
            )
        return df.set_index(index_field)

    def write(self, data_frame, comment=None):
        """Write a data frame (including its index) to the worksheet.

        Existing cells are overwritten but the sheet is not cleared first.

        :param comment: text to place in the top-left cell, which requires ``header_row`` of at least 2.
        :type comment: str
        """
        if comment is not None:
            if self.header_row < 2:
                raise ValueError(
                    "A comment needs header_row of at least 2, otherwise the "
                    "column headers overwrite it."
                )
            self.spread.update_cells((1, 1), (1, 1), [comment])
        self.spread.df_to_sheet(
            data_frame,
            index=True,
            headers=True,
            start=(self.header_row, 1),
            replace=False,
        )
