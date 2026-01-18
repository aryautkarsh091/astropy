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


def test_write_multiple_header_rows():
    """Write a table with multiple header rows"""
    from astropy.table import Table
    import astropy.units as u

    tbl = Table({"wave": [350.0, 950.0], "response": [0.7, 1.2]})
    tbl["wave"].unit = u.nm
    tbl["response"].unit = u.ct

    out = StringIO()
    ascii.write(tbl, out, format="rst", header_rows=["name", "unit"])
    assert_equal_splitlines(
        out.getvalue(),
        """\
===== ========
 wave response
   nm       ct
===== ========
350.0      0.7
950.0      1.2
===== ========
""",
    )


def test_write_header_rows_with_description():
    """Write a table with name, unit, and description header rows"""
    from astropy.table import Table
    import astropy.units as u

    tbl = Table({"a": [1, 2], "b": [3, 4]})
    tbl["a"].unit = u.m
    tbl["a"].info.description = "First"
    tbl["b"].unit = u.s
    tbl["b"].info.description = "Second"

    out = StringIO()
    ascii.write(tbl, out, format="rst", header_rows=["name", "unit", "description"])
    result = out.getvalue()
    lines = result.splitlines()

    # Check structure: separator, name, unit, description, separator, data, data, separator
    assert len(lines) == 7
    assert set(lines[0]) == {"=", " "}  # separator line
    assert "a" in lines[1] and "b" in lines[1]  # name row
    assert "m" in lines[2] and "s" in lines[2]  # unit row
    assert "First" in lines[3] and "Second" in lines[3]  # description row
    assert set(lines[4]) == {"=", " "}  # separator line


def test_read_multiple_header_rows():
    """Read a table with multiple header rows"""
    table = """\
===== ========
 wave response
   nm       ct
===== ========
350.0      0.7
950.0      1.2
===== ========
"""
    dat = ascii.read(table, format="rst", header_rows=["name", "unit"])
    assert_equal(dat.colnames, ["wave", "response"])
    assert_equal(dat["wave"].unit.to_string(), "nm")
    assert_equal(dat["response"].unit.to_string(), "ct")
    assert_almost_equal(dat["wave"][0], 350.0)
    assert_almost_equal(dat["response"][1], 1.2)


def test_read_write_roundtrip_multiple_headers():
    """Test that reading and writing with multiple headers roundtrips correctly"""
    from astropy.table import Table
    import astropy.units as u

    # Create original table
    original = Table({"col1": [1.5, 2.5], "col2": [10, 20]})
    original["col1"].unit = u.m
    original["col2"].unit = u.s

    # Write to string
    out = StringIO()
    ascii.write(original, out, format="rst", header_rows=["name", "unit"])

    # Read it back
    result = ascii.read(out.getvalue(), format="rst", header_rows=["name", "unit"])

    # Verify
    assert_equal(result.colnames, original.colnames)
    assert_equal(result["col1"].unit.to_string(), "m")
    assert_equal(result["col2"].unit.to_string(), "s")
    assert_almost_equal(result["col1"][0], original["col1"][0])
    assert_almost_equal(result["col2"][1], original["col2"][1])
