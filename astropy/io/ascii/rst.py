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
    _start_line = None

    @property
    def start_line(self):
        """Calculate start_line based on number of header_rows."""
        # If explicitly set, use that value
        if self._start_line is not None:
            return self._start_line
        # Otherwise calculate from header_rows
        header_rows = getattr(self, "header_rows", ["name"])
        # RST format has: separator line, header rows, separator line, then data
        return 1 + len(header_rows) + 1

    @start_line.setter
    def start_line(self, value):
        self._start_line = value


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

    def write(self, lines):
        lines = super().write(lines)
        header_rows = getattr(self.data, "header_rows", ["name"])
        # For RST format, we need:
        # - separator line (position line)
        # - all header rows
        # - separator line (position line)
        # - data rows
        # - separator line (position line)
        # The position line is at index 'len(header_rows)' in the lines list
        position_line_index = len(header_rows)
        separator_line = lines[position_line_index]
        # Insert separator at beginning and after all headers
        lines = [separator_line] + lines + [separator_line]
        return lines
