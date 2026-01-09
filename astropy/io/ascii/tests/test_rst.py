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


def test_write_header_rows():
    """Write a table as a SimpleRST Table with header_rows"""
    from astropy.table import Table

    # Create a simple table with units
    t = Table([[1, 2], [3.0, 4.0]], names=["a", "b"])
    t["a"].unit = "m"
    t["b"].unit = "s"

    out = StringIO()
    ascii.write(t, out, format="rst", header_rows=["name", "unit"])
    output = out.getvalue()

    # Check that output contains both name and unit rows
    lines = output.splitlines()
    assert len(lines) >= 6  # separator + name + unit + separator + 2 data + separator
    # First line should be separator
    assert set(lines[0]) == {"=", " "}
    # Should have name row
    assert "a" in lines[1] and "b" in lines[1]
    # Should have unit row
    assert "m" in lines[2] and "s" in lines[2]
    # Third line should be separator
    assert set(lines[3]) == {"=", " "}


def test_write_header_rows_qnames_units():
    """Test the example from the issue with QTable"""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable({"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count})
    out = StringIO()
    ascii.write(tbl, out, format="rst", header_rows=["name", "unit"])
    output = out.getvalue()

    # Check that output is formatted correctly
    lines = output.splitlines()
    # Should have structure: sep, name, unit, sep, data1, data2, sep
    assert len(lines) == 7
    # First and last lines should be separators
    assert set(lines[0]) == {"=", " "}
    assert set(lines[6]) == {"=", " "}
    # Name row
    assert "wave" in lines[1] and "response" in lines[1]
    # Unit row
    assert "nm" in lines[2] and "ct" in lines[2]
    # Separator after headers
    assert set(lines[3]) == {"=", " "}
    # Data rows
    assert "350" in lines[4] or "350.0" in lines[4]
    assert "950" in lines[5] or "950.0" in lines[5]


def test_read_write_roundtrip_header_rows():
    """Test that tables with header_rows can be written and read back"""
    from astropy.table import Table

    # Create a table with units
    t = Table([[1, 2, 3], [4.0, 5.0, 6.0]], names=["a", "b"])
    t["a"].unit = "m"
    t["b"].unit = "s"

    # Write with header_rows
    out = StringIO()
    ascii.write(t, out, format="rst", header_rows=["name", "unit"])
    output = out.getvalue()

    # Read back
    t2 = ascii.read(output, format="rst", header_rows=["name", "unit"])

    # Check that column names are preserved
    assert t2.colnames == ["a", "b"]
    # Check that units are preserved
    assert str(t2["a"].unit) == "m"
    assert str(t2["b"].unit) == "s"
    # Check data values
    assert list(t2["a"]) == [1, 2, 3]
    assert list(t2["b"]) == [4.0, 5.0, 6.0]
