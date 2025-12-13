"""
Test case for the CDS unit division parsing fix.

This tests that units like "J/m/s/kpc2" are parsed correctly as
left-associative (J/(m*s*kpc2)) rather than right-associative.
"""

import pytest


def test_cds_multiple_divisions():
    """Test that multiple divisions in CDS format are left-associative."""
    from astropy import units as u

    # Test case from issue: surface brightness units
    # "10+3J/m/s/kpc2" should be parsed as 1000 * J / (m * s * kpc^2)
    unit1 = u.Unit("10+3J/m/s/kpc2", format="cds")

    # Expected: 1000 J / (m s kpc^2)
    # This is equivalent to: 1000 * erg / (angstrom * s * kpc^2)
    # The scale should be 1000
    assert unit1.scale == 1000.0

    # Check the bases and powers
    # The unit should have J in numerator and m, s, kpc^2 in denominator
    from astropy.units import J, m, s
    from astropy.units import cds as cds_units

    # Build expected unit manually
    expected1 = 1000.0 * J / (m * s * cds_units.kpc**2)
    assert unit1.is_equivalent(expected1)

    # Test case 2: "10-7J/s/kpc2"
    unit2 = u.Unit("10-7J/s/kpc2", format="cds")

    # Expected: 1e-7 J / (s * kpc^2)
    assert unit2.scale == 1e-7
    expected2 = 1e-7 * J / (s * cds_units.kpc**2)
    assert unit2.is_equivalent(expected2)

    # Test case 3: Simple three-way division "J/m/s"
    unit3 = u.Unit("J/m/s", format="cds")
    expected3 = J / (m * s)
    assert unit3.is_equivalent(expected3)

    # Test case 4: "m/s/kpc2"
    unit4 = u.Unit("m/s/kpc2", format="cds")
    expected4 = m / (s * cds_units.kpc**2)
    assert unit4.is_equivalent(expected4)


def test_cds_division_not_right_associative():
    """Verify that the old (buggy) right-associative behavior is fixed."""
    from astropy import units as u
    from astropy.units import J, m, s
    from astropy.units import cds as cds_units

    # Parse "J/m/s"
    unit = u.Unit("J/m/s", format="cds")

    # OLD BUGGY BEHAVIOR (right-associative): J/(m/s) = J*s/m
    # This would have J and s in numerator, m in denominator
    wrong_unit = J * s / m

    # NEW CORRECT BEHAVIOR (left-associative): (J/m)/s = J/(m*s)
    # This should have J in numerator, m and s in denominator
    correct_unit = J / (m * s)

    # The parsed unit should match the correct behavior, not the wrong one
    assert unit.is_equivalent(correct_unit)
    assert not unit.is_equivalent(wrong_unit)


def test_cds_division_with_powers():
    """Test division with powers like kpc2 (kpc^2)."""
    from astropy import units as u
    from astropy.units import J, s
    from astropy.units import cds as cds_units

    # Test "J/s/kpc2" where kpc2 means kpc^2
    unit = u.Unit("J/s/kpc2", format="cds")

    # Should be J / (s * kpc^2), not J * kpc^2 / s
    expected = J / (s * cds_units.kpc**2)
    assert unit.is_equivalent(expected)

    # Make sure it's NOT the wrong (right-associative) interpretation
    wrong = J * cds_units.kpc**2 / s
    assert not unit.is_equivalent(wrong)


if __name__ == "__main__":
    # Run tests
    print("Running CDS division tests...")
    try:
        test_cds_multiple_divisions()
        print("✓ test_cds_multiple_divisions passed")
    except Exception as e:
        print(f"✗ test_cds_multiple_divisions failed: {e}")
        import traceback
        traceback.print_exc()

    try:
        test_cds_division_not_right_associative()
        print("✓ test_cds_division_not_right_associative passed")
    except Exception as e:
        print(f"✗ test_cds_division_not_right_associative failed: {e}")
        import traceback
        traceback.print_exc()

    try:
        test_cds_division_with_powers()
        print("✓ test_cds_division_with_powers passed")
    except Exception as e:
        print(f"✗ test_cds_division_with_powers failed: {e}")
        import traceback
        traceback.print_exc()
