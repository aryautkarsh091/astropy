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

    def write(self, lines):
        lines = super().write(lines)
        # Find the position line (separator with ===) which is added by FixedWidthData.write()
        # when self.header.position_line is not None. For RST, this is the line that separates
        # headers from data and contains only the position_char (=) repeated.
        header_rows = getattr(self.header, "header_rows", ["name"])
        # The separator line is at index len(header_rows) because:
        # - First come all the header rows (name, unit, etc.)
        # - Then comes the separator line
        # - Then come the data rows
        separator_index = len(header_rows)
        if separator_index < len(lines):
            separator = lines[separator_index]
            # Add separator at top and bottom
            lines = [separator] + lines + [separator]
        else:
            # Fallback to old behavior if something unexpected happens
            lines = [lines[1]] + lines + [lines[1]]
        return lines
