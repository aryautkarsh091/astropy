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
    """Test RST table with multiple header rows (name and unit)"""
    from astropy.table import Table
    from astropy import units as u

    # Create a table with units
    t = Table()
    t["wave"] = [350.0, 950.0] * u.nm
    t["response"] = [0.7, 1.2] * u.count

    # Write with header_rows
    out = StringIO()
    ascii.write(t, out, format="rst", header_rows=["name", "unit"])
    result = out.getvalue()

    # Expected output should have:
    # 1. Top separator line with ===
    # 2. Column names (wave, response)
    # 3. Column units (nm, ct)
    # 4. Separator line with ===
    # 5. Data rows
    # 6. Bottom separator line with ===
    assert "wave" in result
    assert "response" in result
    assert "nm" in result
    assert "ct" in result
    assert "350.0" in result
    assert "950.0" in result
    assert "0.7" in result
    assert "1.2" in result

    # Count the separator lines (should be 3: top, middle, bottom)
    lines = result.strip().split("\n")
    separator_lines = [line for line in lines if set(line.strip()) == {"=", " "}]
    assert len(separator_lines) == 3

    # Verify structure: first and last lines should be identical separators
    assert lines[0] == lines[-1]


def test_rst_with_multiple_header_rows():
    """Test RST table with multiple header rows (name, unit, format)"""
    from astropy.table import Table
    from astropy import units as u

    # Create a table with units and formats
    t = Table()
    t["a"] = [1, 2, 3]
    t["b"] = [1.0, 2.0, 3.0]
    t["a"].unit = u.m
    t["b"].unit = u.m / u.s
    t["b"].info.format = ".2f"

    # Write with header_rows
    out = StringIO()
    ascii.write(t, out, format="rst", header_rows=["name", "unit", "format"])
    result = out.getvalue()

    # Check that all header rows are present
    assert "a" in result and "b" in result  # names
    assert "m" in result and "m / s" in result  # units
    assert ".2f" in result  # format

    # Count separator lines (should be 3: top, middle, bottom)
    lines = result.strip().split("\n")
    separator_lines = [line for line in lines if set(line.strip()) == {"=", " "}]
    assert len(separator_lines) == 3


def test_rst_read_with_header_rows():
    """Test reading an RST table with multiple header rows"""
    # Note: Reading tables with multiple header rows is more complex
    # and may require specifying the header structure explicitly
    table = """\
===== ========
 wave response
   nm       ct
===== ========
350.0      0.7
950.0      1.2
===== ========
"""
    # Read with header_rows specification
    reader = ascii.get_reader(Reader=ascii.RST, header_rows=["name", "unit"])
    dat = reader.read(table)

    # Verify column names
    assert_equal(dat.colnames, ["wave", "response"])

    # Verify that units were read (they should be in column info)
    assert dat["wave"].unit is not None
    assert dat["response"].unit is not None


def test_rst_header_rows_only_name():
    """Test RST table with only name header row (default behavior)"""
    from astropy.table import Table

    t = Table()
    t["col1"] = [1, 2]
    t["col2"] = [3, 4]

    # Write with explicit header_rows=["name"] (should be same as default)
    out = StringIO()
    ascii.write(t, out, format="rst", header_rows=["name"])
    result = out.getvalue()

    # Should look like standard RST table
    lines = result.strip().split("\n")
    assert len(lines) == 5  # separator, names, separator, 2 data rows, separator

    # First and last lines should be identical
    assert lines[0] == lines[-1]
