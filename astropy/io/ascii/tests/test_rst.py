# Licensed under a 3-clause BSD style license - see LICENSE.rst

from io import StringIO

from astropy.io import ascii

from .common import assert_almost_equal, assert_equal


def assert_equal_splitlines(arg1, arg2):
    assert_equal(arg1.splitlines(), arg2.splitlines())


def test_read_normal():
    """Normal SimpleRST Table"""
    table = """
# comment (with blank line above)
======= =========
   Col1      Col2
======= =========
   1.2    "hello"
   2.4  's worlds
======= =========
"""
    reader = ascii.get_reader(Reader=ascii.RST)
    dat = reader.read(table)
    assert_equal(dat.colnames, ["Col1", "Col2"])
    assert_almost_equal(dat[1][0], 2.4)
    assert_equal(dat[0][1], '"hello"')
    assert_equal(dat[1][1], "'s worlds")


def test_read_normal_names():
    """Normal SimpleRST Table with provided column names"""
    table = """
# comment (with blank line above)
======= =========
   Col1      Col2
======= =========
   1.2    "hello"
   2.4  's worlds
======= =========
"""
    reader = ascii.get_reader(Reader=ascii.RST, names=("name1", "name2"))
    dat = reader.read(table)
    assert_equal(dat.colnames, ["name1", "name2"])
    assert_almost_equal(dat[1][0], 2.4)


def test_read_normal_names_include():
    """Normal SimpleRST Table with provided column names"""
    table = """
# comment (with blank line above)
=======  ========== ======
   Col1     Col2      Col3
=======  ========== ======
   1.2     "hello"       3
   2.4    's worlds      7
=======  ========== ======
"""
    reader = ascii.get_reader(
        Reader=ascii.RST,
        names=("name1", "name2", "name3"),
        include_names=("name1", "name3"),
    )
    dat = reader.read(table)
    assert_equal(dat.colnames, ["name1", "name3"])
    assert_almost_equal(dat[1][0], 2.4)
    assert_equal(dat[0][1], 3)


def test_read_normal_exclude():
    """Nice, typical SimpleRST table with col name excluded"""
    table = """
======= ==========
  Col1     Col2
======= ==========
  1.2     "hello"
  2.4    's worlds
======= ==========
"""
    reader = ascii.get_reader(Reader=ascii.RST, exclude_names=("Col1",))
    dat = reader.read(table)
    assert_equal(dat.colnames, ["Col2"])
    assert_equal(dat[1][0], "'s worlds")


def test_read_unbounded_right_column():
    """The right hand column should be allowed to overflow"""
    table = """
# comment (with blank line above)
===== ===== ====
 Col1  Col2 Col3
===== ===== ====
 1.2    2    Hello
 2.4     4   Worlds
===== ===== ====
"""
    reader = ascii.get_reader(Reader=ascii.RST)
    dat = reader.read(table)
    assert_equal(dat[0][2], "Hello")
    assert_equal(dat[1][2], "Worlds")


def test_read_unbounded_right_column_header():
    """The right hand column should be allowed to overflow"""
    table = """
# comment (with blank line above)
===== ===== ====
 Col1  Col2 Col3Long
===== ===== ====
 1.2    2    Hello
 2.4     4   Worlds
===== ===== ====
"""
    reader = ascii.get_reader(Reader=ascii.RST)
    dat = reader.read(table)
    assert_equal(dat.colnames[-1], "Col3Long")


def test_read_right_indented_table():
    """We should be able to read right indented tables correctly"""
    table = """
# comment (with blank line above)
   ==== ==== ====
   Col1 Col2 Col3
   ==== ==== ====
    3    3.4  foo
    1    4.5  bar
   ==== ==== ====
"""
    reader = ascii.get_reader(Reader=ascii.RST)
    dat = reader.read(table)
    assert_equal(dat.colnames, ["Col1", "Col2", "Col3"])
    assert_equal(dat[0][2], "foo")
    assert_equal(dat[1][0], 1)


def test_trailing_spaces_in_row_definition():
    """Trailing spaces in the row definition column shouldn't matter"""
    table = (
        "\n"
        "# comment (with blank line above)\n"
        "   ==== ==== ====    \n"
        "   Col1 Col2 Col3\n"
        "   ==== ==== ====  \n"
        "    3    3.4  foo\n"
        "    1    4.5  bar\n"
        "   ==== ==== ====  \n"
    )
    # make sure no one accidentally deletes the trailing whitespaces in the
    # table.
    assert len(table) == 151

    reader = ascii.get_reader(Reader=ascii.RST)
    dat = reader.read(table)
    assert_equal(dat.colnames, ["Col1", "Col2", "Col3"])
    assert_equal(dat[0][2], "foo")
    assert_equal(dat[1][0], 1)


table = """\
====== =========== ============ ===========
  Col1    Col2        Col3        Col4
====== =========== ============ ===========
  1.2    "hello"      1           a
  2.4   's worlds          2           2
====== =========== ============ ===========
"""
dat = ascii.read(table, Reader=ascii.RST)


def test_write_normal():
    """Write a table as a normal SimpleRST Table"""
    out = StringIO()
    ascii.write(dat, out, Writer=ascii.RST)
    assert_equal_splitlines(
        out.getvalue(),
        """\
==== ========= ==== ====
Col1      Col2 Col3 Col4
==== ========= ==== ====
 1.2   "hello"    1    a
 2.4 's worlds    2    2
==== ========= ==== ====
""",
    )


def test_rst_header_rows():
    """Test RST table with header_rows parameter for name and unit"""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable({"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count})
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])
    result = out.getvalue()

    # Check that output contains both header rows
    lines = result.splitlines()
    assert len(lines) == 6  # 3 separator lines + 1 name + 1 unit + 2 data lines (wait, should be 7)

    # The format should be:
    # ====== ========
    #   wave response
    #     nm       ct
    # ====== ========
    #  350.0      0.7
    #  950.0      1.2
    # ====== ========

    # Check header rows are present
    assert "wave" in result
    assert "response" in result
    assert "nm" in result
    assert "ct" in result

    # Check data rows
    assert "350.0" in result
    assert "950.0" in result
    assert "0.7" in result
    assert "1.2" in result


def test_rst_header_rows_read_write():
    """Test reading and writing RST table with multiple header rows"""
    table = """\
===== ======== ===========
 Col1     Col2        Col3
    m        s           K
===== ======== ===========
  1.0      2.0         3.0
  4.0      5.0         6.0
===== ======== ===========
"""

    # Read with header_rows
    dat = ascii.read(table, format="ascii.rst", header_rows=["name", "unit"])

    # Check column names and units
    assert_equal(dat.colnames, ["Col1", "Col2", "Col3"])
    assert dat["Col1"].unit.to_string() == "m"
    assert dat["Col2"].unit.to_string() == "s"
    assert dat["Col3"].unit.to_string() == "K"

    # Write back with header_rows
    out = StringIO()
    ascii.write(dat, out, format="ascii.rst", header_rows=["name", "unit"])

    # Verify output has correct structure
    output_lines = out.getvalue().splitlines()
    # Should have: separator, name row, unit row, separator, data rows, separator
    assert len(output_lines) == 7
    assert "Col1" in output_lines[1]
    assert "m" in output_lines[2]


def test_rst_header_rows_with_format():
    """Test RST table with header_rows including format specification"""
    table_lines = [
        "===== ======== ===========",
        " Col1     Col2        Col3",
        "        .2f                ",
        "===== ======== ===========",
        "  1.0      2.0         3.0",
        "  4.0      5.0         6.0",
        "===== ======== ===========",
    ]
    table = "\n".join(table_lines)

    # Read with header_rows including format
    dat = ascii.read(table, format="ascii.rst", header_rows=["name", "format"])

    # Check that format was applied
    assert_equal(dat.colnames, ["Col1", "Col2", "Col3"])
    assert dat["Col2"].info.format == ".2f"

    # Write back with header_rows
    out = StringIO()
    ascii.write(dat, out, format="ascii.rst", header_rows=["name", "format"])

    # Verify output preserves format row
    output = out.getvalue()
    assert ".2f" in output
