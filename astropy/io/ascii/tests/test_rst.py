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
    """Test RST format with header_rows parameter for units"""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable(
        {"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count}
    )
    out = StringIO()
    ascii.write(tbl, out, format="rst", header_rows=["name", "unit"])
    result = out.getvalue()
    # Verify structure is correct
    lines = result.strip().split('\n')
    assert len(lines) == 7
    # Check that position lines are at correct positions
    assert all(c in '= ' for c in lines[0])
    assert all(c in '= ' for c in lines[3])
    assert all(c in '= ' for c in lines[6])
    # Check that header rows are present
    assert 'wave' in lines[1] and 'response' in lines[1]
    assert 'nm' in lines[2] and 'ct' in lines[2]
    # Check data rows
    assert '350' in lines[4] and '0.7' in lines[4]
    assert '950' in lines[5] and '1.2' in lines[5]


def test_rst_header_rows_multiple():
    """Test RST format with multiple header rows including name, unit, format, description"""
    from astropy.table import Table

    tbl = Table(
        {"a": [1, 2], "b": [3.0, 4.0], "c": ["x", "y"]},
        dtype=[int, float, str],
    )
    tbl["a"].unit = "m"
    tbl["b"].unit = "s"
    tbl["a"].format = "d"
    tbl["b"].format = ".1f"
    tbl["a"].description = "Distance"
    tbl["b"].description = "Time"
    tbl["c"].description = "Label"

    out = StringIO()
    header_rows = ["name", "unit", "format", "description"]
    ascii.write(tbl, out, format="rst", header_rows=header_rows)
    result = out.getvalue()

    # Read it back and verify
    tbl_read = ascii.read(
        result, format="rst", header_rows=header_rows
    )
    assert_equal(tbl_read.colnames, ["a", "b", "c"])
    assert tbl_read["a"].unit.to_string() == "m"
    assert tbl_read["b"].unit.to_string() == "s"
    assert tbl_read["a"].format == "d"
    assert tbl_read["b"].format == ".1f"
    assert tbl_read["a"].description == "Distance"
    assert tbl_read["b"].description == "Time"
    assert tbl_read["c"].description == "Label"


def test_rst_header_rows_read():
    """Test reading RST format with header_rows parameter"""
    table = """\
===== ========
 wave response
   nm       ct
===== ========
  350      0.7
  950      1.2
===== ========
"""
    dat = ascii.read(table, format="rst", header_rows=["name", "unit"])
    assert_equal(dat.colnames, ["wave", "response"])
    assert dat["wave"].unit.to_string() == "nm"
    assert dat["response"].unit.to_string() == "ct"
    assert_almost_equal(dat["wave"][0], 350)
    assert_almost_equal(dat["response"][1], 1.2)


def test_rst_header_rows_order():
    """Test RST format with different header_rows order"""
    from astropy.table import Table

    tbl = Table(
        {"x": [1, 2], "y": [3.0, 4.0]},
    )
    tbl["x"].unit = "km"
    tbl["y"].unit = "s"  # Use 's' instead of 'hr' to avoid normalization

    out = StringIO()
    # Test with unit before name
    header_rows = ["unit", "name"]
    ascii.write(tbl, out, format="rst", header_rows=header_rows)
    result = out.getvalue()

    # Read it back and verify
    tbl_read = ascii.read(
        result, format="rst", header_rows=header_rows
    )
    assert_equal(tbl_read.colnames, ["x", "y"])
    assert tbl_read["x"].unit.to_string() == "km"
    assert tbl_read["y"].unit.to_string() == "s"
