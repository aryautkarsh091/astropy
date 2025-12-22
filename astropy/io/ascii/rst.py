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

    Like other fixed-width formats, this class supports the ``header_rows``
    parameter to specify multiple header rows such as name and unit::

        ==== ========
        wave response
          nm       ct
        ==== ========
         350      0.7
         950      1.2
        ==== ========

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
        # For RST format, data starts after: separator + header_rows + separator
        # With header_rows specified, we need to adjust the data start line
        if header_rows is not None:
            # Line 0 = separator, lines 1..n = headers, line n+1 = separator, line n+2 = data
            self.data.start_line = len(header_rows) + 2

    def write(self, lines):
        lines = super().write(lines)
        # For RST tables, we need separator lines at the top, after headers, and at bottom
        # The separator line should be based on the first line which contains the header
        # When header_rows is specified, lines[0] to lines[len(header_rows)-1] are headers
        # and lines[len(header_rows)] is the position line (separator)
        header_rows = getattr(self.data, "header_rows", ["name"])
        num_header_rows = len(header_rows)
        # The position line is at index num_header_rows (0-indexed)
        separator_line = lines[num_header_rows]
        # Insert separator at top, keep it after headers, and add at bottom
        lines = [separator_line] + lines + [separator_line]
        return lines
