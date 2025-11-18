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
    """Test RST table with header_rows parameter including units."""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable(
        {"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count}
    )
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])
    result = out.getvalue()

    # Expected output with name and unit rows
    expected = """\
==== ========
wave response
  nm       ct
==== ========
 350      0.7
 950      1.2
==== ========
"""
    assert_equal_splitlines(result, expected)


def test_rst_with_multiple_header_rows():
    """Test RST table with multiple header rows (name, unit, format)."""
    from astropy.table import Table

    tbl = Table([[1, 2], [3.14159, 2.71828]], names=("a", "b"))
    tbl["a"].unit = "m"
    tbl["b"].unit = "s"
    tbl["b"].info.format = ".2f"

    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit", "format"])
    result = out.getvalue()

    # Check that all three header rows are present
    lines = result.splitlines()
    assert len(lines) == 8  # separator + 3 header rows + separator + 2 data rows + separator
    # First line should be separator
    assert set(lines[0]) == {"=", " "}
    # Header rows should contain name, unit, and format
    assert "a" in lines[1] and "b" in lines[1]  # name row
    assert "m" in lines[2] and "s" in lines[2]  # unit row
    assert ".2f" in lines[3]  # format row


def test_rst_read_with_header_rows():
    """Test reading RST table with header_rows parameter."""
    table = """\
===== ========
 wave response
   nm       ct
===== ========
  350      0.7
  950      1.2
===== ========
"""
    dat = ascii.read(
        table, format="ascii.rst", header_rows=["name", "unit"]
    )
    assert_equal(dat.colnames, ["wave", "response"])
    assert_equal(dat["wave"][0], 350)
    assert_equal(dat["wave"][1], 950)
    # Check that units were read
    assert hasattr(dat["wave"], "unit")
    assert str(dat["wave"].unit) == "nm"
    assert str(dat["response"].unit) == "ct"


def test_rst_roundtrip_with_header_rows():
    """Test that writing and reading with header_rows preserves data and metadata."""
    from astropy.table import QTable
    import astropy.units as u

    # Create a table with units
    tbl = QTable(
        {"wavelength": [400, 500, 600] * u.nm, "flux": [1.5, 2.0, 1.8] * u.count}
    )

    # Write with header_rows
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])

    # Read it back
    out.seek(0)
    tbl_read = ascii.read(out, format="ascii.rst", header_rows=["name", "unit"])

    # Check that column names match
    assert_equal(tbl_read.colnames, tbl.colnames)

    # Check that data values match
    assert_equal(tbl_read["wavelength"], [400, 500, 600])
    assert_equal(tbl_read["flux"], [1.5, 2.0, 1.8])

    # Check that units match
    assert str(tbl_read["wavelength"].unit) == "nm"
    assert str(tbl_read["flux"].unit) == "ct"
