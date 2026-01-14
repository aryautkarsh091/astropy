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


def test_rst_with_header_rows():
    """Test RST table with header_rows parameter for name and unit"""
    from astropy.table import QTable
    import astropy.units as u

    # Create a table with units
    tbl = QTable({'wave': [350, 950]*u.nm, 'response': [0.7, 1.2]*u.count})

    # Write with header_rows including name and unit
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])
    result = out.getvalue()

    # Verify the output has the expected structure
    lines = result.splitlines()
    assert len(lines) == 6  # separator + name + unit + separator + 2 data + separator

    # First line should be separator
    assert set(lines[0]) == {"=", " "}

    # Second line should contain column names
    assert "wave" in lines[1]
    assert "response" in lines[1]

    # Third line should contain units
    assert "nm" in lines[2]
    assert "ct" in lines[2]

    # Fourth line should be separator (same as first)
    assert lines[3] == lines[0]

    # Fifth and sixth lines should contain data
    assert "350.0" in lines[4] or "350" in lines[4]
    assert "0.7" in lines[4]
    assert "950.0" in lines[5] or "950" in lines[5]
    assert "1.2" in lines[5]

    # Last line should be separator (same as first)
    assert lines[6] == lines[0]


def test_rst_header_rows_read_write():
    """Test reading and writing RST tables with multiple header rows"""
    table = """\
==== ==== ====
   a    b    c
   m        m/s
==== ==== ====
   1    2    3
   4    5    6
==== ==== ====
"""
    # Read with header_rows
    dat = ascii.read(table, format="ascii.rst", header_rows=["name", "unit"])

    # Verify column names
    assert_equal(dat.colnames, ["a", "b", "c"])

    # Verify units were read
    assert str(dat["a"].unit) == "m"
    assert str(dat["c"].unit) == "m / s"

    # Write back with header_rows
    out = StringIO()
    ascii.write(dat, out, format="ascii.rst", header_rows=["name", "unit"])

    # Verify the output is similar to input
    result_lines = out.getvalue().splitlines()
    assert len(result_lines) == 7  # separator + name + unit + separator + 2 data + separator

    # Check that units are present in output
    assert "m" in result_lines[2]
    assert "m / s" in result_lines[2] or "m/s" in result_lines[2]


def test_rst_header_rows_multiple_attributes():
    """Test RST with multiple header row attributes"""
    from astropy.table import Table

    # Create a table with multiple metadata attributes
    tbl = Table([[1, 2], [3.0, 4.0]], names=["a", "b"])
    tbl["a"].unit = "m"
    tbl["b"].unit = "s"
    tbl["a"].format = "d"
    tbl["b"].format = ".1f"
    tbl["a"].description = "distance"
    tbl["b"].description = "time"

    # Write with multiple header_rows
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst",
                header_rows=["name", "unit", "format", "description"])
    result = out.getvalue()
    lines = result.splitlines()

    # Verify structure
    # separator + name + unit + format + description + separator + 2 data + separator
    assert len(lines) == 9

    # Check that all attributes are present
    assert "a" in lines[1] and "b" in lines[1]  # names
    assert "m" in lines[2] and "s" in lines[2]  # units
    assert "d" in lines[3] and ".1f" in lines[3]  # formats
    assert "distance" in lines[4] and "time" in lines[4]  # descriptions
