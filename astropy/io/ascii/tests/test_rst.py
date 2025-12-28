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
    """Test RST format with header_rows parameter for units"""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable({"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count})
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])
    output = out.getvalue()

    # Check that the output has the expected structure with unit row
    lines = output.splitlines()
    assert len(lines) >= 5  # separator, name, unit, separator, data rows, separator
    assert "wave" in lines[1]  # name row
    assert "response" in lines[1]
    assert "nm" in lines[2]  # unit row
    assert "ct" in lines[2]
    assert "350.0" in output  # data
    assert "950.0" in output


def test_rst_read_write_with_header_rows():
    """Test that RST can round-trip with header_rows"""
    tbl = [
        "===== ======== ===",
        " wave response foo",
        "   nm       ct   m",
        "===== ======== ===",
        "350.0      0.7   1",
        "950.0      1.2   2",
        "===== ======== ===",
    ]
    header_rows = ["name", "unit"]
    dat = ascii.read(tbl, format="ascii.rst", header_rows=header_rows)

    # Check that columns have correct names
    assert dat.colnames == ["wave", "response", "foo"]

    # Check that units were read
    assert dat["wave"].unit.to_string() == "nm"
    assert dat["response"].unit.to_string() == "ct"
    assert dat["foo"].unit.to_string() == "m"

    # Now write it back
    out = StringIO()
    ascii.write(dat, out, format="ascii.rst", header_rows=header_rows)
    output_lines = out.getvalue().splitlines()

    # Verify the structure
    assert "wave" in output_lines[1]
    assert "nm" in output_lines[2]
    assert "350.0" in output_lines[4] or "350.0" in output_lines[3]


def test_rst_header_rows_name_only():
    """Test that RST still works with default single header row"""
    from astropy.table import Table

    tbl = Table({"col1": [1, 2, 3], "col2": [4, 5, 6]})
    out = StringIO()

    # Default behavior (no header_rows specified)
    ascii.write(tbl, out, format="ascii.rst")
    output = out.getvalue()
    lines = output.splitlines()

    # Should have separator, name, separator, data, separator
    assert "col1" in lines[1]
    assert "col2" in lines[1]
    assert "1" in output


def test_rst_multiple_header_rows():
    """Test RST with multiple header attributes"""
    tbl = [
        "===== ======== ===",
        "int32  float64 str",
        " wave response foo",
        "   nm       ct   m",
        "===== ======== ===",
        "  350      0.7   a",
        "  950      1.2   b",
        "===== ======== ===",
    ]
    header_rows = ["dtype", "name", "unit"]
    dat = ascii.read(tbl, format="ascii.rst", header_rows=header_rows)

    # Check columns
    assert dat.colnames == ["wave", "response", "foo"]
    assert dat["wave"].unit.to_string() == "nm"
    assert dat["response"].unit.to_string() == "ct"
