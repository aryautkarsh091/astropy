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

    When writing tables, you can specify multiple header rows using the ``header_rows``
    parameter. For example, to include both column names and units::

        ======== ========
            wave response
              nm       ct
        ======== ========
           350.0      0.7
           950.0      1.2
        ======== ========

    Currently there is no support for reading tables which utilize continuation lines,
    or for ones which define column spans through the use of an additional
    line of dashes in the header.

    Parameters
    ----------
    header_rows : list of str, optional
        List of table attributes (e.g., ['name', 'unit', 'format', 'description'])
        to include as header rows in the output table. Default is ['name'].

    """

    _format_name = "rst"
    _description = "reStructuredText simple table"
    data_class = SimpleRSTData
    header_class = SimpleRSTHeader

    def __init__(self, header_rows=None):
        super().__init__(delimiter_pad=None, bookend=False, header_rows=header_rows)
        # Adjust data start line based on number of header rows
        # RST format: position_line (0), header_rows (1..N), position_line, data (N+2)
        if header_rows is not None:
            self.data.start_line = len(header_rows) + 2
        else:
            self.data.start_line = 3

    def write(self, lines):
        lines = super().write(lines)
        # The position line is always after all header rows
        # With header_rows=["name", "unit"], we get:
        # lines[0] = name row, lines[1] = unit row, lines[2] = position line
        # We need: position line, name row, unit row, position line, data..., position line
        header_rows = self.data.header_rows if hasattr(self.data, 'header_rows') else ["name"]
        position_line_index = len(header_rows)
        lines = [lines[position_line_index]] + lines + [lines[position_line_index]]
        return lines
