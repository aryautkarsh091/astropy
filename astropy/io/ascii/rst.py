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
    end_line = -1
    splitter_class = FixedWidthTwoLineDataSplitter

    @property
    def start_line(self):
        # Data starts after the separator line following all header rows
        # Line 0: separator
        # Lines 1 to N: header rows
        # Line N+1: separator
        # Line N+2: first data line
        header_rows = getattr(self.header, "header_rows", ["name"])
        return 1 + len(header_rows) + 1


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

    def write(self, lines):
        lines = super().write(lines)
        # The separator line is right after all header rows
        # With header_rows, the structure from FixedWidth.write is:
        # - header row 1 (e.g., names)
        # - header row 2 (e.g., units)
        # - ...
        # - header row N
        # - position line (the separator with === characters)
        # - data lines
        header_rows = getattr(self.header, "header_rows", ["name"])
        # Position line is at index equal to the number of header rows
        # (since indexing starts at 0)
        sep_line_index = len(header_rows)
        separator_line = lines[sep_line_index]
        lines = [separator_line] + lines + [separator_line]
        return lines
