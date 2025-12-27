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
        # Line 0: position line (====)
        # Lines 1 to len(header_rows): header rows
        # Line len(header_rows)+1: position line (====)
        # Lines len(header_rows)+2 onwards: data
        # So data.start_line = header.start_line + len(header_rows) + 1
        if header_rows is not None and len(header_rows) > 1:
            self.data.start_line = self.header.start_line + len(header_rows) + 1

    def write(self, lines):
        lines = super().write(lines)
        # The position line is written after all header rows by FixedWidthData.write()
        # For header_rows with length N, the position line is at index N
        header_rows = getattr(self.data, "header_rows", ["name"])
        position_line_index = len(header_rows)
        lines = [lines[position_line_index]] + lines + [lines[position_line_index]]
        return lines
