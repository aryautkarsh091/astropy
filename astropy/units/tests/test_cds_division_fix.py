"""
Test for CDS unit format division associativity fix.

This tests that multiple consecutive divisions are parsed left-to-right,
not right-to-left.
"""

import pytest

from astropy import units as u


class TestCDSDivisionAssociativity:
    """Test that CDS format correctly handles multiple divisions."""

    def test_triple_division(self):
        """Test J/m/s is parsed as (J/m)/s not J/(m/s)."""
        unit = u.Unit("J/m/s", format="cds")

        # Should be J / (m * s), not (J * s) / m
        assert unit.bases == (u.J.bases[0], u.m, u.s)
        assert unit.powers == (1.0, -1.0, -1.0)

    def test_quadruple_division(self):
        """Test J/m/s/kpc2 is parsed correctly."""
        unit = u.Unit("J/m/s/kpc2", format="cds")

        # Should be J / (m * s * kpc^2)
        # Check that J has positive power and m, s, kpc have negative powers
        j_power = unit.powers[list(unit.bases).index(u.J.bases[0])]
        m_power = unit.powers[list(unit.bases).index(u.m)]
        s_power = unit.powers[list(unit.bases).index(u.s)]

        assert j_power == 1.0
        assert m_power == -1.0
        assert s_power == -1.0
        # kpc is a scaled unit, check it's in denominator

    def test_double_division_same_unit(self):
        """Test m/s/s is m/s^2."""
        unit = u.Unit("m/s/s", format="cds")

        # Should be m / (s * s) = m / s^2
        assert unit.bases == (u.m, u.s)
        assert unit.powers == (1.0, -2.0)

    def test_with_scale_factor(self):
        """Test that scale factors work with multiple divisions."""
        unit = u.Unit("10+3J/m/s/kpc2", format="cds")

        # Should be 1000 * J / (m * s * kpc^2)
        assert unit.scale == 1000.0

        # Check the unit structure
        j_idx = list(unit.bases).index(u.J.bases[0])
        m_idx = list(unit.bases).index(u.m)
        s_idx = list(unit.bases).index(u.s)

        assert unit.powers[j_idx] == 1.0
        assert unit.powers[m_idx] == -1.0
        assert unit.powers[s_idx] == -1.0

    def test_negative_scale_factor(self):
        """Test negative exponent scale factors with multiple divisions."""
        unit = u.Unit("10-7J/s/kpc2", format="cds")

        # Should be 1e-7 * J / (s * kpc^2)
        assert unit.scale == 1e-7

        # Check the unit structure
        j_idx = list(unit.bases).index(u.J.bases[0])
        s_idx = list(unit.bases).index(u.s)

        assert unit.powers[j_idx] == 1.0
        assert unit.powers[s_idx] == -1.0

    def test_product_then_division(self):
        """Test that products followed by divisions work correctly."""
        unit = u.Unit("J.m/s/s", format="cds")

        # Should be (J * m) / (s * s) = J * m / s^2
        assert u.m in unit.bases
        assert u.s in unit.bases

        m_idx = list(unit.bases).index(u.m)
        s_idx = list(unit.bases).index(u.s)

        assert unit.powers[m_idx] == 1.0  # m in numerator
        assert unit.powers[s_idx] == -2.0  # s^2 in denominator

    def test_division_with_parentheses(self):
        """Test that parentheses can override associativity."""
        unit = u.Unit("J/(m/s)", format="cds")

        # Should be J / (m/s) = J * s / m
        # This is the opposite of J/m/s
        j_idx = list(unit.bases).index(u.J.bases[0])
        m_idx = list(unit.bases).index(u.m)
        s_idx = list(unit.bases).index(u.s)

        assert unit.powers[j_idx] == 1.0   # J in numerator
        assert unit.powers[m_idx] == -1.0  # m in denominator
        assert unit.powers[s_idx] == 1.0   # s in numerator (from double division)

    def test_simple_division(self):
        """Test that simple division still works."""
        unit = u.Unit("J/s", format="cds")
        assert unit == u.J / u.s

    def test_reciprocal(self):
        """Test that leading division (reciprocal) still works."""
        unit = u.Unit("/s", format="cds")
        assert unit == u.s**-1
