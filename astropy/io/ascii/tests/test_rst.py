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
    """Write a table as RST with multiple header rows including units"""
    from astropy.table import QTable
    import astropy.units as u

    # Create a simple table with units
    tbl = QTable(
        {
            "wave": [350, 950] * u.nm,
            "response": [0.7, 1.2] * u.count,
        }
    )
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])
    result = out.getvalue()

    # Check that the output has the expected structure
    lines = result.splitlines()
    assert len(lines) == 6, f"Expected 6 lines, got {len(lines)}: {lines}"

    # First line should be separator
    assert lines[0].startswith("===="), f"Line 0 should be separator: {lines[0]}"
    # Second line should be column names
    assert "wave" in lines[1], f"Line 1 should contain column names: {lines[1]}"
    assert "response" in lines[1], f"Line 1 should contain column names: {lines[1]}"
    # Third line should be units
    assert "nm" in lines[2], f"Line 2 should contain units: {lines[2]}"
    assert "ct" in lines[2], f"Line 2 should contain units: {lines[2]}"
    # Fourth line should be separator
    assert lines[3].startswith("===="), f"Line 3 should be separator: {lines[3]}"
    # Lines 4-5 should be data
    assert "350" in lines[4], f"Line 4 should contain data: {lines[4]}"
    assert "950" in lines[5], f"Line 5 should contain data: {lines[5]}"


def test_write_with_multiple_header_rows():
    """Write a table as RST with multiple metadata header rows"""
    from astropy.table import Table

    # Create a simple table
    tbl = Table({"col1": [1, 2, 3], "col2": [4.0, 5.0, 6.0]})

    # Set metadata on columns
    tbl["col1"].info.dtype = "int32"
    tbl["col1"].info.format = "d"
    tbl["col2"].info.dtype = "float32"
    tbl["col2"].info.format = ".1f"

    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["dtype", "name", "format"])
    result = out.getvalue()

    # Check that the output has the expected structure
    lines = result.splitlines()
    assert len(lines) >= 6, f"Expected at least 6 lines, got {len(lines)}"

    # First line should be separator
    assert lines[0].startswith("===="), f"Line 0 should be separator: {lines[0]}"
    # Dtype row
    assert "int32" in lines[1], f"Line 1 should contain dtype: {lines[1]}"
    # Name row
    assert "col1" in lines[2], f"Line 2 should contain column names: {lines[2]}"
    assert "col2" in lines[2], f"Line 2 should contain column names: {lines[2]}"
    # Format row
    assert "d" in lines[3], f"Line 3 should contain format: {lines[3]}"
    # Separator
    assert lines[4].startswith("===="), f"Line 4 should be separator: {lines[4]}"
    # Data rows
    assert "1" in lines[5], f"Line 5 should contain data: {lines[5]}"


def test_read_write_with_header_rows():
    """Test round-trip read/write with header_rows"""
    from astropy.table import Table

    # Create a table with metadata
    tbl = Table({"col1": [1, 2], "col2": [4.0, 5.0]})
    tbl["col1"].info.dtype = "int32"
    tbl["col2"].info.dtype = "float32"

    # Write with header_rows
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["dtype", "name"])
    written = out.getvalue()

    # Read it back with the same header_rows
    dat = ascii.read(written, format="ascii.rst", header_rows=["dtype", "name"])

    # Check that the round-trip preserves the data
    assert_equal(dat.colnames, ["col1", "col2"])
    assert_equal(dat["col1"][0], 1)
    assert_equal(dat["col1"][1], 2)
    assert_equal(dat["col2"][0], 4.0)
    assert_equal(dat["col2"][1], 5.0)

    # Check that metadata is preserved
    assert_equal(dat["col1"].info.dtype, "int32")
    assert_equal(dat["col2"].info.dtype, "float32")
