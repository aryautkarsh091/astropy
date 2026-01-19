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
    """Test writing RST table with header_rows parameter"""
    from astropy.table import QTable
    import astropy.units as u

    tbl = QTable({'wave': [350, 950]*u.nm, 'response': [0.7, 1.2]*u.count})
    out = StringIO()
    ascii.write(tbl, out, format="ascii.rst", header_rows=["name", "unit"])

    result = out.getvalue()
    lines = result.splitlines()

    # Should have format:
    # ===== ========
    #  wave response
    #    nm       ct
    # ===== ========
    # 350.0      0.7
    # 950.0      1.2
    # ===== ========

    assert len(lines) == 7
    # First and last lines should be position lines (all '=' characters and spaces)
    assert set(lines[0].replace(' ', '')) == {'='}
    assert set(lines[3].replace(' ', '')) == {'='}
    assert set(lines[6].replace(' ', '')) == {'='}

    # Check header content
    assert 'wave' in lines[1]
    assert 'response' in lines[1]
    assert 'nm' in lines[2]
    assert 'ct' in lines[2]

    # Check data content
    assert '350.0' in lines[4]
    assert '0.7' in lines[4]
    assert '950.0' in lines[5]
    assert '1.2' in lines[5]


def test_rst_header_rows_read_write():
    """Test round-trip read/write with header_rows parameter"""
    tbl = [
        "===== ======== ========",
        " Col1     Col2     Col3",
        "    m        s        m",
        "===== ======== ========",
        "  1.0      2.0      3.0",
        "  4.0      5.0      6.0",
        "===== ======== ========",
    ]
    header_rows = ["name", "unit"]

    # Read the table
    dat = ascii.read(tbl, format="rst", header_rows=header_rows)

    # Verify units were read correctly
    assert dat['Col1'].unit.to_string() == 'm'
    assert dat['Col2'].unit.to_string() == 's'
    assert dat['Col3'].unit.to_string() == 'm'

    # Write it back
    out = StringIO()
    ascii.write(dat, out, format="rst", header_rows=header_rows)

    # Compare the output (allowing for spacing differences)
    output_lines = out.getvalue().splitlines()
    assert len(output_lines) == 7

    # Verify structure
    assert set(output_lines[0].replace(' ', '')) == {'='}
    assert 'Col1' in output_lines[1]
    assert 'Col2' in output_lines[1]
    assert 'Col3' in output_lines[1]
    assert 'm' in output_lines[2]
    assert 's' in output_lines[2]


def test_rst_header_rows_multiple_attributes():
    """Test RST table with multiple header row attributes"""
    from astropy.table import QTable
    import astropy.units as u

    # Create a table with multiple attributes
    tbl = QTable({
        'a': [1, 2]*u.m,
        'b': [3.0, 4.0]*u.s,
    })
    tbl['a'].info.format = '.1f'
    tbl['b'].info.format = '.2f'
    tbl['a'].info.description = 'Distance'
    tbl['b'].info.description = 'Time'

    # Write with multiple header rows
    out = StringIO()
    header_rows = ["name", "unit", "format", "description"]
    ascii.write(tbl, out, format="rst", header_rows=header_rows)

    result = out.getvalue()
    lines = result.splitlines()

    # Should have:
    # ==========  ============
    # name        name
    # unit        unit
    # format      format
    # description description
    # ==========  ============
    # data        data
    # data        data
    # ==========  ============

    # First line should be position line
    assert set(lines[0].replace(' ', '')) == {'='}

    # Check all header rows are present
    assert 'a' in lines[1] and 'b' in lines[1]  # names
    assert 'm' in lines[2] and 's' in lines[2]  # units
    assert '.1f' in lines[3] and '.2f' in lines[3]  # formats
    assert 'Distance' in lines[4] and 'Time' in lines[4]  # descriptions

    # Position line after headers
    assert set(lines[5].replace(' ', '')) == {'='}

    # Data lines
    assert '1.0' in lines[6] and '3.00' in lines[6]
    assert '2.0' in lines[7] and '4.00' in lines[7]

    # Final position line
    assert set(lines[8].replace(' ', '')) == {'='}
