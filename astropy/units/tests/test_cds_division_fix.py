# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Test for CDS format division chain parsing fix.

This test addresses the bug where units like "J/m/s/kpc2" were parsed
incorrectly due to right-associative division in the grammar.
"""
import pytest

from astropy import units as u
from astropy.units import format as u_format


class TestCDSDivisionChains:
    """Test that division chains are parsed left-to-right (left-associative)."""

    def test_simple_division_chain(self):
        """Test J/m/s parses as (J/m)/s not J/(m/s)."""
        # J/m/s should be J / (m * s)
        result = u_format.CDS.parse("J/m/s")
        expected = u.J / u.m / u.s
        assert result == expected

    def test_complex_division_chain(self):
        """Test J/m/s/kpc2 parses correctly."""
        # This should be J / (m * s * kpc^2)
        result = u_format.CDS.parse("J/m/s/kpc2")
        expected = u.J / u.m / u.s / u.kpc**2
        assert result == expected

    def test_with_scale_factor_chain(self):
        """Test 10+3J/m/s/kpc2 with scale factor."""
        # This is the actual example from the bug report
        result = u_format.CDS.parse("10+3J/m/s/kpc2")
        expected = u.Unit(1e3 * u.J / u.m / u.s / u.kpc**2)
        assert result == expected

    def test_with_negative_exponent_scale(self):
        """Test 10-7J/s/kpc2 with negative exponent scale."""
        # This is the second example from the bug report
        result = u_format.CDS.parse("10-7J/s/kpc2")
        expected = u.Unit(1e-7 * u.J / u.s / u.kpc**2)
        assert result == expected

    def test_existing_mW_m2_still_works(self):
        """Ensure existing test case mW/m2 still works."""
        # This was already in the test suite and should continue to work
        result = u_format.CDS.parse("mW/m2")
        expected = u.Unit(u.erg / u.cm**2 / u.s)
        assert result == expected

    def test_product_dot_notation(self):
        """Test that product notation with dots still works."""
        # m.s should be m * s
        result = u_format.CDS.parse("m.s")
        expected = u.m * u.s
        assert result == expected

    def test_mixed_product_division(self):
        """Test mixed product and division."""
        # J.m/s should be (J * m) / s
        result = u_format.CDS.parse("J.m/s")
        expected = u.J * u.m / u.s
        assert result == expected

    def test_leading_division(self):
        """Test leading division like /m means 1/m."""
        result = u_format.CDS.parse("/m")
        expected = u.m**-1
        assert result == expected

    def test_unit_equivalence_check(self):
        """Verify the parsed units are physically equivalent to expected."""
        # For the surface brightness example: 10+3J/m/s/kpc2
        # This should be energy per area per time per area
        # = 1000 J / (m * s * kpc^2)
        result = u_format.CDS.parse("10+3J/m/s/kpc2")

        # Check that it's physically equivalent to what we expect
        # The issue reported that it was parsing as "1e+3 J s / (kpc2 m)"
        # which would be energy * time / (area * length) - WRONG
        # It should be energy / (time * length * area) - CORRECT

        # Verify by checking dimensionality
        expected = u.Unit(1e3 * u.J / u.m / u.s / u.kpc**2)
        assert result.physical_type == expected.physical_type

        # Also verify the actual decomposition
        assert result.decompose() == expected.decompose()
