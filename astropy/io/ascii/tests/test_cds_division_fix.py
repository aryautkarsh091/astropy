"""
Test for CDS/MRT table reading with composite units containing multiple divisions.

Regression test for issue where units like "10+3J/m/s/kpc2" in MRT files
were parsed incorrectly.
"""

from io import StringIO

import pytest

from astropy import units as u
from astropy.io import ascii
from astropy.table import Table


def test_mrt_composite_units_multiple_divisions():
    """Test reading MRT files with composite units containing multiple divisions.

    This is a regression test for the issue where units like "10+3J/m/s/kpc2"
    (surface brightness) were parsed incorrectly due to right-associative
    division instead of left-associative.
    """
    # MRT file content from the issue report
    mrt_content = """Title:
Authors:
Table:
================================================================================
Byte-by-byte Description of file: tab.txt
--------------------------------------------------------------------------------
   Bytes Format Units          		Label      Explanations
--------------------------------------------------------------------------------
   1- 10 A10    ---            		ID         ID
  12- 21 F10.5  10+3J/m/s/kpc2    	SBCONT     Cont surface brightness
  23- 32 F10.5  10-7J/s/kpc2 		SBLINE     Line surface brightness
--------------------------------------------------------------------------------
ID0001     70.99200   38.51040
ID0001     13.05120   28.19240
ID0001     3.83610    10.98370
ID0001     1.99101    6.78822
ID0001     1.31142    5.01932
"""

    # Read the table
    table = Table.read(StringIO(mrt_content), format="ascii.cds")

    # Verify the table was read
    assert len(table) == 5
    assert "SBCONT" in table.colnames
    assert "SBLINE" in table.colnames

    # Check SBCONT units: should be 1000 J / (m s kpc^2)
    # Not the buggy: 1000 J s / (kpc^2 m)
    from astropy.units import cds as cds_units

    sbcont_unit = table["SBCONT"].unit
    assert sbcont_unit is not None

    # The unit should have a scale of 1000
    assert sbcont_unit.scale == 1000.0

    # Build expected unit: 1000 * J / (m * s * kpc^2)
    expected_sbcont = 1000.0 * u.J / (u.m * u.s * cds_units.kpc**2)
    assert sbcont_unit.is_equivalent(expected_sbcont)

    # Make sure it's NOT the buggy interpretation: 1000 * J * s / (kpc^2 * m)
    # which would be equivalent to 1000 * J * s / (m * kpc^2)
    buggy_sbcont = 1000.0 * u.J * u.s / (u.m * cds_units.kpc**2)
    assert not sbcont_unit.is_equivalent(buggy_sbcont)

    # Check SBLINE units: should be 1e-7 J / (s kpc^2)
    # Not the buggy: 1e-7 J kpc^2 / s
    sbline_unit = table["SBLINE"].unit
    assert sbline_unit is not None

    # The unit should have a scale of 1e-7
    assert sbline_unit.scale == 1e-7

    # Build expected unit: 1e-7 * J / (s * kpc^2)
    expected_sbline = 1e-7 * u.J / (u.s * cds_units.kpc**2)
    assert sbline_unit.is_equivalent(expected_sbline)

    # Make sure it's NOT the buggy interpretation: 1e-7 * J * kpc^2 / s
    buggy_sbline = 1e-7 * u.J * cds_units.kpc**2 / u.s
    assert not sbline_unit.is_equivalent(buggy_sbline)

    # Verify the actual data values
    assert table["SBCONT"][0] == pytest.approx(70.99200, rel=1e-6)
    assert table["SBLINE"][0] == pytest.approx(38.51040, rel=1e-6)
