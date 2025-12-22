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
        # Adjust start_line for header and data based on number of header rows
        if header_rows is None:
            header_rows = ["name"]
        n_header_rows = len(header_rows)
        # Position line (separator) is at line 0
        # Header rows start at line 1
        # Data starts after position line + header rows + another separator
        self.header.position_line = 0
        self.header.start_line = 1
        self.data.start_line = 1 + n_header_rows + 1  # separator + headers + separator

    def write(self, lines):
        lines = super().write(lines)
        # Find the separator line (all '=' characters with spaces)
        # In the base FixedWidth output, the separator line is at index 0 (or after header_rows)
        header_rows = getattr(self.data, "header_rows", ["name"])
        separator_line_idx = len(header_rows)
        separator_line = lines[separator_line_idx]

        # Add separator at the top, keep all header rows, add separator after headers,
        # add all data rows, and add separator at the bottom
        lines = [separator_line] + lines + [separator_line]
        return lines
