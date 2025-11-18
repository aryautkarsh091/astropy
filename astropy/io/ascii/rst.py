# Licensed under a 3-clause BSD style license
"""
:Author: Simon Gibbons (simongibbons@gmail.com)
"""


from .core import DefaultSplitter
from .fixedwidth import (
    FixedWidth,
    FixedWidthData,
    FixedWidthHeader,
    FixedWidthTwoLineDataSplitter,
)


class SimpleRSTHeader(FixedWidthHeader):
    position_line = 0
    start_line = 1
    splitter_class = DefaultSplitter
    position_char = "="

    def get_fixedwidth_params(self, line):
        vals, starts, ends = super().get_fixedwidth_params(line)
        # The right hand column can be unbounded
        ends[-1] = None
        return vals, starts, ends


class SimpleRSTData(FixedWidthData):
    start_line = 3
    end_line = -1
    splitter_class = FixedWidthTwoLineDataSplitter


class RST(FixedWidth):
    """reStructuredText simple format table.

    See: https://docutils.sourceforge.io/docs/ref/rst/restructuredtext.html#simple-tables

    Example::

        ==== ===== ======
        Col1  Col2  Col3
        ==== ===== ======
          1    2.3  Hello
          2    4.5  Worlds
        ==== ===== ======

    Currently there is no support for reading tables which utilize continuation lines,
    or for ones which define column spans through the use of an additional
    line of dashes in the header.

    """

    _format_name = "rst"
    _description = "reStructuredText simple table"
    data_class = SimpleRSTData
    header_class = SimpleRSTHeader

    def __init__(self, header_rows=None):
        super().__init__(delimiter_pad=None, bookend=False, header_rows=header_rows)
        # For RST format with multiple header rows:
        # Line 0: separator (===)
        # Lines 1..N: header rows (name, unit, etc.)
        # Line N+1: separator (===)
        # Line N+2: data starts
        # Default is just ["name"], so data starts at line 3 (0 + 1 + 1 + 1 = 3)
        if header_rows is None:
            header_rows = ["name"]
        self.data.start_line = len(header_rows) + 2

    def write(self, lines):
        lines = super().write(lines)
        # For RST format, we need to add separator lines at the top and bottom
        # The position line (with "===") is at index len(header_rows) after the header rows
        # For default ["name"], it's at index 1
        # For ["name", "unit"], it's at index 2, etc.
        header_rows = getattr(self.header, "header_rows", ["name"])
        position_line_index = len(header_rows)
        lines = [lines[position_line_index]] + lines + [lines[position_line_index]]
        return lines
