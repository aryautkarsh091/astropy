# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Test for MRT (CDS format) unit parsing fix.

This test addresses the GitHub issue where units like "10+3J/m/s/kpc2"
were parsed incorrectly when reading MRT files.
"""
import pytest

from astropy import units as u
from astropy.io import ascii
from astropy.table import Table


class TestMRTUnitParsing:
    """Test that MRT files with complex unit chains are parsed correctly."""

    def test_mrt_surface_brightness_units(self):
        """Test the exact example from the GitHub issue report."""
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
        dat = Table.read(mrt_content, format='ascii.cds')

        # Check SBCONT unit: should be 1000 J / (m * s * kpc^2)
        # NOT "1e+3 J s / (kpc2 m)" as the bug report showed
        expected_sbcont = u.Unit(1e3 * u.J / u.m / u.s / u.kpc**2)
        assert dat['SBCONT'].unit == expected_sbcont

        # Check SBLINE unit: should be 1e-7 J / (s * kpc^2)
        # NOT "1e-7 J kpc2 / s" as the bug report showed
        expected_sbline = u.Unit(1e-7 * u.J / u.s / u.kpc**2)
        assert dat['SBLINE'].unit == expected_sbline

        # Verify the data values are correct
        assert len(dat) == 5
        assert dat['ID'][0] == 'ID0001'
        assert abs(dat['SBCONT'][0] - 70.992) < 1e-6
        assert abs(dat['SBLINE'][0] - 38.5104) < 1e-6

    def test_mrt_simple_division_chain(self):
        """Test a simpler MRT file with division chains."""
        mrt_content = """Title:
Authors:
Table:
================================================================================
Byte-by-byte Description of file: test.txt
--------------------------------------------------------------------------------
   Bytes Format Units    Label    Explanations
--------------------------------------------------------------------------------
   1- 10 F10.5  J/m/s    Flux     Energy flux
--------------------------------------------------------------------------------
   1.23456
"""
        dat = Table.read(mrt_content, format='ascii.cds')

        # Should be J / (m * s), not J / (m / s)
        expected = u.J / u.m / u.s
        assert dat['Flux'].unit == expected

    def test_mrt_with_scale_and_power(self):
        """Test MRT with scale factor and power in unit."""
        mrt_content = """Title:
Authors:
Table:
================================================================================
Byte-by-byte Description of file: test.txt
--------------------------------------------------------------------------------
   Bytes Format Units         Label    Explanations
--------------------------------------------------------------------------------
   1- 10 F10.5  10-3J/m2/s    Value    Some value
--------------------------------------------------------------------------------
   5.67890
"""
        dat = Table.read(mrt_content, format='ascii.cds')

        # Should be 0.001 J / (m^2 * s)
        expected = u.Unit(1e-3 * u.J / u.m**2 / u.s)
        assert dat['Value'].unit == expected
