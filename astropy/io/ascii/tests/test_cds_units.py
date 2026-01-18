"""
Test for reading CDS format tables with composite units containing multiple divisions.

This is a regression test for the issue where units like "10+3J/m/s/kpc2" were
parsed incorrectly due to right-associative division in the CDS grammar.
"""

from io import StringIO

import pytest

from astropy import units as u
from astropy.io import ascii


def test_cds_multiple_divisions():
    """
    Test that multiple consecutive divisions in CDS units are parsed correctly.

    The CDS format should parse a/b/c as (a/b)/c = a/(b*c), not as a/(b/c).
    This is a regression test for the issue reported in GitHub.
    """
    table_text = """\
Title:
Authors:
Table:
================================================================================
Byte-by-byte Description of file: tab.txt
--------------------------------------------------------------------------------
   Bytes Format Units          Label      Explanations
--------------------------------------------------------------------------------
   1- 10 A10    ---            ID         ID
  12- 21 F10.5  10+3J/m/s/kpc2 SBCONT     Cont surface brightness
  23- 32 F10.5  10-7J/s/kpc2   SBLINE     Line surface brightness
  34- 43 F10.5  erg/s/kpc2     SBLINE2    Another surface brightness
--------------------------------------------------------------------------------
ID0001     70.99200   38.51040   1.23456
ID0001     13.05120   28.19240   2.34567
ID0001     3.83610    10.98370   3.45678
ID0001     1.99101    6.78822    4.56789
ID0001     1.31142    5.01932    5.67890
"""

    # Read the table
    dat = ascii.read(table_text, format="ascii.cds")

    # Check that the units are parsed correctly
    # SBCONT should be 1000 J / (m * s * kpc^2), not 1000 J * s / (m * kpc^2)
    expected_sbcont = u.Unit(1e3 * u.J / u.m / u.s / u.kpc**2)
    assert dat["SBCONT"].unit == expected_sbcont, (
        f"SBCONT unit incorrect: expected {expected_sbcont}, "
        f"got {dat['SBCONT'].unit}"
    )

    # SBLINE should be 1e-7 J / (s * kpc^2), not 1e-7 J * kpc^2 / s
    expected_sbline = u.Unit(1e-7 * u.J / u.s / u.kpc**2)
    assert dat["SBLINE"].unit == expected_sbline, (
        f"SBLINE unit incorrect: expected {expected_sbline}, "
        f"got {dat['SBLINE'].unit}"
    )

    # SBLINE2 should be erg / (s * kpc^2)
    expected_sbline2 = u.Unit(u.erg / u.s / u.kpc**2)
    assert dat["SBLINE2"].unit == expected_sbline2, (
        f"SBLINE2 unit incorrect: expected {expected_sbline2}, "
        f"got {dat['SBLINE2'].unit}"
    )

    # Verify the data values are read correctly
    assert len(dat) == 5
    assert dat["SBCONT"][0] == pytest.approx(70.992)
    assert dat["SBLINE"][0] == pytest.approx(38.5104)
    assert dat["SBLINE2"][0] == pytest.approx(1.23456)


def test_cds_simple_divisions():
    """
    Test that simple divisions still work correctly after the grammar fix.
    """
    table_text = """\
Title:
Table:
================================================================================
Byte-by-byte Description of file: tab.txt
--------------------------------------------------------------------------------
   Bytes Format Units  Label  Explanations
--------------------------------------------------------------------------------
   1- 5  F5.2   m/s    vel    Velocity
   7-11  F5.2   J/m    energy Energy per length
--------------------------------------------------------------------------------
10.50 20.30
11.60 21.40
"""

    dat = ascii.read(table_text, format="ascii.cds")

    # Check units
    assert dat["vel"].unit == u.m / u.s
    assert dat["energy"].unit == u.J / u.m

    # Verify data
    assert len(dat) == 2
    assert dat["vel"][0] == pytest.approx(10.50)
    assert dat["energy"][0] == pytest.approx(20.30)
