"""Test for CDS format division parsing bug fix.

This tests the fix for GitHub issue where units like '10+3J/m/s/kpc2'
were incorrectly parsed with wrong associativity.
"""

import pytest
from astropy import units as u


class TestCDSDivisionFix:
    """Test that multiple divisions in CDS format are parsed left-to-right."""

    def test_triple_division_simple(self):
        """Test J/m/s is parsed as (J/m)/s not J/(m/s)."""
        unit = u.Unit("J/m/s", format="cds")
        # Should be J / (m * s) not J * s / m
        expected = u.J / u.m / u.s
        assert unit == expected
        # Double check the decomposition
        decomposed = unit.decompose()
        expected_decomp = expected.decompose()
        assert decomposed == expected_decomp

    def test_triple_division_with_power(self):
        """Test m/s/kpc2 is parsed as (m/s)/kpc2 not m/(s/kpc2)."""
        unit = u.Unit("m/s/kpc2", format="cds")
        # Should be m / (s * kpc**2) not m * kpc**2 / s
        expected = u.m / u.s / u.kpc**2
        assert unit == expected

    def test_surface_brightness_continuum(self):
        """Test the original bug report: 10+3J/m/s/kpc2."""
        unit = u.Unit("10+3J/m/s/kpc2", format="cds")
        # Should be 1000 * J / (m * s * kpc**2)
        expected = 1000 * u.J / u.m / u.s / u.kpc**2
        assert unit == expected

    def test_surface_brightness_line(self):
        """Test the original bug report: 10-7J/s/kpc2."""
        unit = u.Unit("10-7J/s/kpc2", format="cds")
        # Should be 1e-7 * J / (s * kpc**2)
        expected = 1e-7 * u.J / u.s / u.kpc**2
        assert unit == expected

    def test_quadruple_division(self):
        """Test even longer division chains."""
        unit = u.Unit("J/m/s/kg", format="cds")
        expected = u.J / u.m / u.s / u.kg
        assert unit == expected

    def test_division_with_leading_slash(self):
        """Test /m gives 1/m."""
        unit = u.Unit("/m", format="cds")
        expected = u.m**-1
        assert unit == expected

    def test_division_with_double_leading_slash(self):
        """Test /m/s gives 1/(m*s)."""
        unit = u.Unit("/m/s", format="cds")
        expected = u.m**-1 / u.s
        assert unit == expected
