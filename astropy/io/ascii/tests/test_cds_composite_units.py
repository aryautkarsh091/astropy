# Licensed under a 3-clause BSD style license - see LICENSE.rst

"""
Test for reading MRT files with composite units.
This addresses the bug where units like "10+3J/m/s/kpc2" were incorrectly parsed.
"""

from io import StringIO

import pytest

from astropy import units as u
from astropy.io import ascii


def test_cds_composite_units():
    """Test reading CDS/MRT table with composite units that have multiple divisions."""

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

    dat = ascii.read(StringIO(mrt_content), format='ascii.cds')

    # Check that the table was read
    assert len(dat) == 5
    assert 'ID' in dat.colnames
    assert 'SBCONT' in dat.colnames
    assert 'SBLINE' in dat.colnames

    # Check that units are parsed correctly
    # SBCONT should be 1000 J / (m * s * kpc^2)
    expected_sbcont = 1000 * u.J / u.m / u.s / (u.kpc**2)
    assert dat['SBCONT'].unit == expected_sbcont, \
        f"Expected {expected_sbcont}, got {dat['SBCONT'].unit}"

    # SBLINE should be 1e-7 J / (s * kpc^2)
    expected_sbline = 1e-7 * u.J / u.s / (u.kpc**2)
    assert dat['SBLINE'].unit == expected_sbline, \
        f"Expected {expected_sbline}, got {dat['SBLINE'].unit}"


def test_cds_multiple_division_order():
    """Test that divisions in CDS format are left-associative."""

    # Create a simple table with a unit that has multiple divisions
    mrt_content = """Title:
Authors:
Table:
================================================================================
Byte-by-byte Description of file: test.txt
--------------------------------------------------------------------------------
   Bytes Format Units    Label  Explanations
--------------------------------------------------------------------------------
   1-  5 F5.2   J/m/s    flux   Test flux
--------------------------------------------------------------------------------
 10.50
 20.30
"""

    dat = ascii.read(StringIO(mrt_content), format='ascii.cds')

    # J/m/s should be parsed as (J/m)/s = J/(m*s), not J/(m/s)
    expected_unit = u.J / u.m / u.s
    assert dat['flux'].unit == expected_unit, \
        f"Expected {expected_unit}, got {dat['flux'].unit}"
