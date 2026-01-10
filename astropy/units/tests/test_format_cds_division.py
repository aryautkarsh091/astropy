# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for CDS unit format parsing of chained divisions.

This tests the fix for https://github.com/astropy/astropy/issues/XXXXX
where units like "J/m/s/kpc2" were being parsed incorrectly due to
right-associative division in the grammar.
"""

import pytest

from astropy import units as u
from astropy.units.format import cds


class TestCDSChainedDivision:
    """Test that chained divisions are parsed with correct left-associativity."""

    def test_triple_division(self):
        """Test a unit with three divisions: J/m/s"""
        # Parse the CDS format string
        result = cds.CDS.parse("J/m/s")

        # Expected: J / (m * s), NOT J * s / m
        expected = u.J / (u.m * u.s)

        assert result.is_equivalent(expected)
        assert result == expected

    def test_quadruple_division(self):
        """Test a unit with four divisions: J/m/s/kpc2"""
        # Parse the CDS format string
        result = cds.CDS.parse("J/m/s/kpc2")

        # Expected: J / (m * s * kpc^2)
        # NOT: J * s / (m * kpc^2) (which was the bug)
        expected = u.J / (u.m * u.s * u.kpc**2)

        assert result.is_equivalent(expected)
        assert result == expected

    def test_with_scale_factor_positive(self):
        """Test chained division with positive scale factor: 10+3J/m/s/kpc2"""
        # Parse the CDS format string
        result = cds.CDS.parse("10+3J/m/s/kpc2")

        # Expected: 1000 * J / (m * s * kpc^2)
        # This tests surface brightness units as mentioned in the issue
        expected = 1000 * u.J / (u.m * u.s * u.kpc**2)

        assert result.is_equivalent(expected)
        assert result == expected

    def test_with_scale_factor_negative(self):
        """Test chained division with negative scale factor: 10-7J/s/kpc2"""
        # Parse the CDS format string
        result = cds.CDS.parse("10-7J/s/kpc2")

        # Expected: 1e-7 * J / (s * kpc^2)
        expected = 1e-7 * u.J / (u.s * u.kpc**2)

        assert result.is_equivalent(expected)
        assert result == expected

    def test_simple_division_unchanged(self):
        """Test that simple divisions still work correctly: m/s"""
        result = cds.CDS.parse("m/s")
        expected = u.m / u.s

        assert result.is_equivalent(expected)
        assert result == expected

    def test_leading_division_unchanged(self):
        """Test that leading divisions still work correctly: /s"""
        result = cds.CDS.parse("/s")
        expected = u.s ** -1

        assert result.is_equivalent(expected)
        assert result == expected

    def test_mixed_product_and_division(self):
        """Test that mixed products and divisions work correctly: J.m/s/kg"""
        result = cds.CDS.parse("J.m/s/kg")

        # Expected: (J * m) / (s * kg)
        expected = (u.J * u.m) / (u.s * u.kg)

        assert result.is_equivalent(expected)
        assert result == expected

    def test_roundtrip_format(self):
        """Test that parsing and formatting preserves the unit."""
        # Start with a known unit
        original = 1000 * u.J / (u.m * u.s * u.kpc**2)

        # Convert to CDS format
        cds_string = original.to_string(format='cds')

        # Parse it back
        parsed = cds.CDS.parse(cds_string)

        # Should be equivalent to original
        assert parsed.is_equivalent(original)
