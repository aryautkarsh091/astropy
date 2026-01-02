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
        if header_rows is None:
            header_rows = ["name"]
        super().__init__(delimiter_pad=None, bookend=False, header_rows=header_rows)
        # For RST tables, position_line is always 0 (the first === line defines column widths)
        # This is already set in SimpleRSTHeader, so we don't need to change it
        # But we do need to set position_char
        self.header.position_char = "="
        # Data starts after all header rows and one position line
        # Line 0: ===, Line 1-N: headers, Line N+1: ===, Line N+2: data
        self.data.start_line = len(header_rows) + 2

    def write(self, lines):
        lines = super().write(lines)
        # For RST tables, we need a position line before and after the header and data
        # The position line is always at index corresponding to len(header_rows)
        position_line_index = len(self.header.header_rows)
        position_line = lines[position_line_index]
        lines = [position_line] + lines + [position_line]
        return lines
