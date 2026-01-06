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


def test_write_with_header_rows():
    """Write a table as SimpleRST Table with header_rows for name and unit"""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable(
        {"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count}
    )
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])
    expected = """\
======== ========
    wave response
      nm       ct
======== ========
   350.0      0.7
   950.0      1.2
======== ========
"""
    assert_equal_splitlines(out.getvalue(), expected)


def test_write_with_multiple_header_rows():
    """Write a table as SimpleRST Table with multiple header rows"""
    from astropy.table import Table

    tbl = Table(
        {"a": [1, 2, 3], "b": [4, 5, 6]},
        dtype=["int32", "int32"],
    )
    tbl["a"].unit = "m"
    tbl["b"].unit = "s"
    tbl["a"].format = ".1f"
    tbl["b"].description = "Time"

    out = StringIO()
    ascii.write(
        tbl, out, format="ascii.rst", header_rows=["name", "unit", "format", "description"]
    )
    lines = out.getvalue().splitlines()

    # Check that we have the correct number of lines
    # separator, name, unit, format, description, separator, 3 data rows, separator
    assert len(lines) == 9

    # Check that all lines start and end with the same separator pattern
    assert lines[0] == lines[5] == lines[8]

    # Check that the separator uses '=' characters
    assert set(lines[0].replace(" ", "")) == {"="}

    # Check that header rows contain expected values
    assert "a" in lines[1] and "b" in lines[1]  # name row
    assert "m" in lines[2] and "s" in lines[2]  # unit row
    assert ".1f" in lines[3]  # format row
    assert "Time" in lines[4]  # description row


def test_read_with_header_rows():
    """Read a table with multiple header rows"""
    table = """\
======= =======
   Col1    Col2
      m       s
======= =======
    1.2     2.4
    3.5     4.6
======= =======
"""
    dat = ascii.read(table, format="ascii.rst", header_rows=["name", "unit"])
    assert_equal(dat.colnames, ["Col1", "Col2"])
    assert_almost_equal(dat[0][0], 1.2)
    assert_almost_equal(dat[1][1], 4.6)
    # Check that units were read
    assert dat["Col1"].unit.to_string() == "m"
    assert dat["Col2"].unit.to_string() == "s"


def test_round_trip_with_header_rows():
    """Test that we can write and read back a table with header_rows"""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable(
        {"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count}
    )

    # Write the table
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])

    # Read it back
    dat = ascii.read(out.getvalue(), format="ascii.rst", header_rows=["name", "unit"])

    # Check that data is preserved
    assert_equal(dat.colnames, ["wave", "response"])
    assert_almost_equal(dat["wave"][0], 350.0)
    assert_almost_equal(dat["response"][1], 1.2)
    # Check that units are preserved
    assert dat["wave"].unit == u.nm
    assert dat["response"].unit == u.count
