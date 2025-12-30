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
    """Write RST table with multiple header rows including name and unit"""
    from astropy.table import QTable
    import astropy.units as u

    # Create a table with units
    tbl = QTable(
        {"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count}
    )
    out = StringIO()
    ascii.write(tbl, out, format="rst", header_rows=["name", "unit"])

    output_lines = out.getvalue().splitlines()

    # Check that we have the expected structure:
    # - separator line
    # - name row
    # - unit row
    # - separator line
    # - data rows
    # - separator line
    assert len(output_lines) == 7
    # All separator lines should be the same
    assert output_lines[0] == output_lines[3] == output_lines[6]
    # Check that name row contains column names
    assert "wave" in output_lines[1]
    assert "response" in output_lines[1]
    # Check that unit row contains units
    assert "nm" in output_lines[2]
    assert "ct" in output_lines[2]


def test_write_with_multiple_header_rows():
    """Write RST table with multiple header attributes"""
    from astropy.table import Table

    # Create a table with various attributes
    tbl = Table({"a": [1, 2, 3], "b": [4, 5, 6]})
    tbl["a"].unit = "m"
    tbl["b"].unit = "s"
    tbl["a"].format = ".2f"
    tbl["b"].description = "Time"

    out = StringIO()
    ascii.write(
        tbl, out, format="rst", header_rows=["name", "unit", "format", "description"]
    )

    output_lines = out.getvalue().splitlines()

    # Check that we have separator + 4 header rows + separator + 3 data rows + separator
    assert len(output_lines) == 10

    # Verify structure: separator at positions 0, 5, 9
    assert output_lines[0] == output_lines[5] == output_lines[9]

    # Check header rows contain expected content
    assert "a" in output_lines[1] and "b" in output_lines[1]  # name row
    assert "m" in output_lines[2] and "s" in output_lines[2]  # unit row
    assert ".2f" in output_lines[3]  # format row
    assert "Time" in output_lines[4]  # description row


def test_read_rst_with_header_rows():
    """Test reading RST table with multiple header rows"""
    table = """\
==== ==== ====
   a    b    c
   m    s   kg
==== ==== ====
   1    4    7
   2    5    8
   3    6    9
==== ==== ====
"""
    dat = ascii.read(
        table, format="rst", header_rows=["name", "unit"]
    )

    # Check column names
    assert_equal(dat.colnames, ["a", "b", "c"])

    # Check units were properly assigned
    assert str(dat["a"].unit) == "m"
    assert str(dat["b"].unit) == "s"
    assert str(dat["c"].unit) == "kg"

    # Check data values
    assert_equal(dat["a"].tolist(), [1, 2, 3])
    assert_equal(dat["b"].tolist(), [4, 5, 6])
    assert_equal(dat["c"].tolist(), [7, 8, 9])
