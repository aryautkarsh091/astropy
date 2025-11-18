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
    start_line = None  # Will be set dynamically based on header_rows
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

    The ``header_rows`` parameter can be used to specify multiple header rows
    (e.g., ``['name', 'unit']``) for writing tables with units and other metadata::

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

    """

    _format_name = "rst"
    _description = "reStructuredText simple table"
    data_class = SimpleRSTData
    header_class = SimpleRSTHeader

    def __init__(self, header_rows=None):
        super().__init__(delimiter_pad=None, bookend=False, header_rows=header_rows)
        # For RST tables, position line is at 0, header rows start at 1,
        # then position line repeats, then data starts.
        # Data starts at: 1 (position line) + len(header_rows) + 1 (position line)
        if header_rows is not None:
            self.data.start_line = 1 + len(header_rows) + 1
        else:
            self.data.start_line = 3  # Default: position + name + position + data

    def write(self, lines):
        lines = super().write(lines)
        # Position line is always at index len(header_rows) after super().write()
        # Add position line at the beginning and end
        header_rows = self.header.header_rows
        position_line_index = len(header_rows)
        lines = [lines[position_line_index]] + lines + [lines[position_line_index]]
        return lines
