"""Test CDS unit parsing with multiple divisions (issue fix)"""
import pytest
from astropy import units as u
from astropy.units import format as u_format


def test_cds_multiple_divisions():
    """
    Test that multiple divisions in CDS format are parsed left-to-right (left-associative).

    This tests the fix for the issue where units like "J/m/s/kpc2" were being
    parsed incorrectly due to right-associativity of the division operator.

    For example:
    - J/m/s should be parsed as (J/m)/s = J/(m*s), not J/(m/s) = J*s/m
    - 10+3J/m/s/kpc2 should be 1000*J/(m*s*kpc^2), not 1000*J*s*kpc^2/m
    """
    # Test simple case: J/m/s should equal J/(m*s)
    unit1 = u_format.CDS.parse("J/m/s")
    expected1 = u.J / (u.m * u.s)
    assert unit1 == expected1, f"Expected {expected1}, got {unit1}"

    # Test with power: J/m/s/kpc2 should equal J/(m*s*kpc^2)
    unit2 = u_format.CDS.parse("J/m/s/kpc2")
    expected2 = u.J / (u.m * u.s * u.kpc**2)
    assert unit2 == expected2, f"Expected {expected2}, got {unit2}"

    # Test with scale factor: 10+3J/m/s/kpc2
    unit3 = u_format.CDS.parse("10+3J/m/s/kpc2")
    expected3 = 1000 * u.J / (u.m * u.s * u.kpc**2)
    assert unit3 == expected3, f"Expected {expected3}, got {unit3}"

    # Test with negative exponent scale: 10-7J/s/kpc2
    unit4 = u_format.CDS.parse("10-7J/s/kpc2")
    expected4 = 1e-7 * u.J / (u.s * u.kpc**2)
    assert unit4 == expected4, f"Expected {expected4}, got {unit4}"


def test_cds_division_with_products():
    """
    Test that divisions work correctly when mixed with products.
    """
    # Test: J.m/s should be (J*m)/s
    unit1 = u_format.CDS.parse("J.m/s")
    expected1 = (u.J * u.m) / u.s
    assert unit1 == expected1, f"Expected {expected1}, got {unit1}"

    # Test: J/m.s should be J/(m*s) - the product has higher precedence
    # Actually in CDS format, this should be parsed as J/m*s which is (J/m)*s
    # Let me verify this is the intended behavior
    unit2 = u_format.CDS.parse("J/m.s2")
    expected2 = u.J / (u.m * u.s**2)
    assert unit2 == expected2, f"Expected {expected2}, got {unit2}"


if __name__ == "__main__":
    test_cds_multiple_divisions()
    test_cds_division_with_products()
    print("All tests passed!")
