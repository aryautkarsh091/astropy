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
    """Test RST table with multiple header rows including units"""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable(
        {"wave": [350, 950] * u.nm, "response": [0.7, 1.2] * u.count}
    )
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])
    result = out.getvalue()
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


def test_rst_header_rows_read_write():
    """Test reading and writing RST tables with multiple header rows"""
    tbl_lines = [
        "===== ======= ====== =====",
        " Col1    Col2   Col3  Col4",
        "    m                m / s",
        "===== ======= ====== =====",
        "    1     2.0      c     4",
        "    2     3.0      d     5",
        "===== ======= ====== =====",
    ]
    tbl = "\n".join(tbl_lines)
    header_rows = ["name", "unit"]
    dat = ascii.read(tbl, format="rst", header_rows=header_rows)

    # Check that units were read correctly
    assert dat["Col1"].unit.to_string() == "m"
    assert dat["Col4"].unit.to_string() == "m / s"

    # Write it back and verify
    out = StringIO()
    ascii.write(dat, out, format="rst", header_rows=header_rows)
    assert_equal_splitlines(out.getvalue(), tbl)


def test_rst_header_rows_full():
    """Test RST with all standard header row attributes"""
    tbl_lines = [
        "===== ======= ====== =====",
        "int32 float32   <U10 int64",
        " Col1    Col2   Col3  Col4",
        "    m                m / s",
        "  .0f     .1f              ",
        "===== ======= ====== =====",
        "    1     2.0      c     4",
        "    2     3.0      d     5",
        "===== ======= ====== =====",
    ]
    tbl = "\n".join(tbl_lines)
    header_rows = ["dtype", "name", "unit", "format"]
    dat = ascii.read(tbl, format="rst", header_rows=header_rows)

    # Check column names
    assert dat.colnames == ["Col1", "Col2", "Col3", "Col4"]

    # Check units
    assert dat["Col1"].unit.to_string() == "m"
    assert dat["Col4"].unit.to_string() == "m / s"

    # Write it back
    out = StringIO()
    ascii.write(dat, out, format="rst", header_rows=header_rows)
    assert_equal_splitlines(out.getvalue(), tbl)
