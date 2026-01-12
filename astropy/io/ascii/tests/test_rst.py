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
    """Write a table with multiple header rows (name and unit)"""
    from astropy.table import QTable
    import astropy.units as u

    # Create a table with units
    tbl = QTable(
        {"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count}
    )

    out = StringIO()
    ascii.write(tbl, out, format="rst", header_rows=["name", "unit"])
    result = out.getvalue()

    # Check that output contains both name and unit rows
    lines = result.splitlines()

    # Should have format:
    # ===== ========
    #  wave response
    #    nm       ct
    # ===== ========
    # 350.0      0.7
    # 950.0      1.2
    # ===== ========

    assert len(lines) == 7, f"Expected 7 lines, got {len(lines)}"
    assert "wave" in lines[1] and "response" in lines[1], "Name row should contain column names"
    assert "nm" in lines[2] and "ct" in lines[2], "Unit row should contain units"
    assert "350.0" in lines[4] and "0.7" in lines[4], "First data row incorrect"
    assert "950.0" in lines[5] and "1.2" in lines[5], "Second data row incorrect"


def test_write_with_multiple_header_attributes():
    """Write a table with multiple header attributes"""
    from astropy.table import QTable
    import astropy.units as u

    # Create a table with units and descriptions
    tbl = QTable({"A": [1, 2] * u.m, "B": [3, 4] * u.s})
    tbl["A"].info.description = "Distance"
    tbl["B"].info.description = "Time"

    out = StringIO()
    ascii.write(tbl, out, format="rst", header_rows=["name", "unit", "description"])
    result = out.getvalue()
    lines = result.splitlines()

    # Should include name, unit, and description rows
    assert len(lines) == 8, f"Expected 8 lines, got {len(lines)}"
    assert "A" in lines[1] and "B" in lines[1], "Name row should contain column names"
    assert "m" in lines[2] and "s" in lines[2], "Unit row should contain units"
    assert "Distance" in lines[3] and "Time" in lines[3], "Description row should contain descriptions"


def test_rst_header_rows_parameter():
    """Test that RST class accepts header_rows parameter"""
    # This should not raise a TypeError
    reader = ascii.get_writer(Writer=ascii.RST, header_rows=["name", "unit"])
    assert reader.header.header_rows == ["name", "unit"]


def test_read_write_round_trip_with_header_rows():
    """Test that tables with header_rows can be written and read back"""
    table = """\
==== ====
Col1 Col2
==== ====
 1.2  2.3
 4.5  6.7
==== ====
"""
    # Read the table
    reader = ascii.get_reader(Reader=ascii.RST)
    dat = reader.read(table)

    # Write it back with default header_rows
    out = StringIO()
    ascii.write(dat, out, format="rst")
    result = out.getvalue()

    # Should be able to read it back
    dat2 = ascii.read(result, format="rst")
    assert_equal(dat.colnames, dat2.colnames)
    assert_almost_equal(dat["Col1"][0], dat2["Col1"][0])
    assert_almost_equal(dat["Col2"][1], dat2["Col2"][1])
