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
        # For RST format, the separator line comes after all header rows
        # Store header_rows for use in write() method
        self._header_rows = self.data.header_rows if hasattr(self.data, 'header_rows') else ["name"]
        # Update data.start_line for reading with multiple header rows
        # RST format has separators before and after header rows:
        # Line 0: separator (=====)
        # Lines 1 to 1+len(header_rows)-1: header rows
        # Line 1+len(header_rows): separator (=====)
        # Line 2+len(header_rows): data starts
        self.data.start_line = len(self._header_rows) + 2

    def write(self, lines):
        lines = super().write(lines)
        # For RST output format:
        # - lines[0:(num_header_rows)] are the header rows
        # - lines[num_header_rows] is the separator line
        # - lines[(num_header_rows+1):] are the data rows
        #
        # We need to add separator lines at the start and end
        num_header_rows = len(self._header_rows)
        sep_index = num_header_rows  # Index of the separator line after all headers
        lines = [lines[sep_index]] + lines + [lines[sep_index]]
        return lines
