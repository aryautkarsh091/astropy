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

    Parameters
    ----------
    header_rows : list, optional
        List of header row attributes to include in the output table.
        Each attribute corresponds to a column attribute like 'name', 'unit',
        'dtype', 'format', 'description', etc. Default is ['name'].

        Example::

            >>> from astropy.table import QTable
            >>> import astropy.units as u
            >>> tbl = QTable({'wave': [350, 950]*u.nm, 'response': [0.7, 1.2]*u.count})
            >>> tbl.write(sys.stdout, format='ascii.rst', header_rows=['name', 'unit'])
            ===== ========
             wave response
               nm       ct
            ===== ========
            350.0      0.7
            950.0      1.2
            ===== ========

    """

    _format_name = "rst"
    _description = "reStructuredText simple table"
    data_class = SimpleRSTData
    header_class = SimpleRSTHeader

    def __init__(self, header_rows=None):
        super().__init__(delimiter_pad=None, bookend=False, header_rows=header_rows)

    def write(self, lines):
        lines = super().write(lines)
        # Find the position line (separator line with "===")
        # The position line is added after all header rows by FixedWidthData.write()
        header_rows = getattr(self.data, "header_rows", ["name"])
        position_line_index = len(header_rows)
        # Add separator line at top and bottom
        lines = [lines[position_line_index]] + lines + [lines[position_line_index]]
        return lines
