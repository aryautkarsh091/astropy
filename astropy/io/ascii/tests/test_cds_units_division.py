"""
Test for CDS/MRT reader with composite units involving multiple divisions.

This is a regression test for the issue where units like "10+3J/m/s/kpc2"
were incorrectly parsed due to right-associative division.
"""

from io import StringIO

import pytest

from astropy import units as u
from astropy.io import ascii
from astropy.table import Table


def test_mrt_composite_units_division():
    """
    Test that MRT files with composite units using multiple divisions
    are parsed correctly.

    This is a regression test for the issue reported at:
    https://github.com/astropy/astropy/issues/xxxxx
    """
    # MRT content with composite units from the bug report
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
    dat = Table.read(StringIO(mrt_content), format="ascii.cds")

    # Check column names
    assert "ID" in dat.colnames
    assert "SBCONT" in dat.colnames
    assert "SBLINE" in dat.colnames

    # Check SBCONT unit: should be 10^3 J / (m * s * kpc^2)
    sbcont_unit = dat["SBCONT"].unit
    assert sbcont_unit.scale == 1000.0

    # The unit should have J in numerator and m, s, kpc in denominator
    # Check that all the bases are present
    assert u.J.bases[0] in sbcont_unit.bases
    assert u.m in sbcont_unit.bases
    assert u.s in sbcont_unit.bases

    # Check powers: J should be positive, m and s should be negative
    j_idx = list(sbcont_unit.bases).index(u.J.bases[0])
    m_idx = list(sbcont_unit.bases).index(u.m)
    s_idx = list(sbcont_unit.bases).index(u.s)

    assert sbcont_unit.powers[j_idx] == 1.0
    assert sbcont_unit.powers[m_idx] == -1.0
    assert sbcont_unit.powers[s_idx] == -1.0

    # Check SBLINE unit: should be 10^-7 J / (s * kpc^2)
    sbline_unit = dat["SBLINE"].unit
    assert sbline_unit.scale == 1e-7

    # Check that the units are correct
    assert u.J.bases[0] in sbline_unit.bases
    assert u.s in sbline_unit.bases

    # Check powers
    j_idx = list(sbline_unit.bases).index(u.J.bases[0])
    s_idx = list(sbline_unit.bases).index(u.s)

    assert sbline_unit.powers[j_idx] == 1.0
    assert sbline_unit.powers[s_idx] == -1.0

    # Check that data was read correctly
    assert len(dat) == 5
    assert dat["SBCONT"][0] == pytest.approx(70.99200)
    assert dat["SBLINE"][0] == pytest.approx(38.51040)


def test_cds_composite_units_simple():
    """Test simpler cases of multiple divisions in CDS format."""
    # Test with a simpler MRT content
    mrt_content = """Title: Test
Authors: Test
Table: Test
================================================================================
Byte-by-byte Description of file: test.txt
--------------------------------------------------------------------------------
   Bytes Format Units  Label Explanations
--------------------------------------------------------------------------------
   1-  5 F5.2  m/s/s   acc   Acceleration
   7- 11 F5.2  J/m/s   flux  Flux
--------------------------------------------------------------------------------
  1.23  4.56
  7.89  0.12
"""

    dat = Table.read(StringIO(mrt_content), format="ascii.cds")

    # Check acc unit: m/s/s should be m/s^2
    acc_unit = dat["acc"].unit
    assert u.m in acc_unit.bases
    assert u.s in acc_unit.bases

    m_idx = list(acc_unit.bases).index(u.m)
    s_idx = list(acc_unit.bases).index(u.s)

    assert acc_unit.powers[m_idx] == 1.0
    assert acc_unit.powers[s_idx] == -2.0

    # Check flux unit: J/m/s should be J/(m*s)
    flux_unit = dat["flux"].unit
    assert u.J.bases[0] in flux_unit.bases
    assert u.m in flux_unit.bases
    assert u.s in flux_unit.bases

    j_idx = list(flux_unit.bases).index(u.J.bases[0])
    m_idx = list(flux_unit.bases).index(u.m)
    s_idx = list(flux_unit.bases).index(u.s)

    assert flux_unit.powers[j_idx] == 1.0
    assert flux_unit.powers[m_idx] == -1.0
    assert flux_unit.powers[s_idx] == -1.0
