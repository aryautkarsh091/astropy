#!/usr/bin/env python
"""
Regression tests to ensure the duck array fix doesn't break existing functionality.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from astropy import units as u


def test_basic_quantity_operations():
    """Test that basic Quantity operations still work."""
    print("Testing basic Quantity operations...")

    # Addition with same units
    q1 = 1 * u.m
    q2 = 2 * u.m
    result = q1 + q2
    assert result == 3 * u.m, f"Expected 3 m, got {result}"
    print("  ✓ Addition with same units")

    # Addition with equivalent units
    q1 = 1 * u.m
    q2 = 100 * u.cm
    result = q1 + q2
    assert result == 2 * u.m, f"Expected 2 m, got {result}"
    print("  ✓ Addition with equivalent units")

    # Multiplication
    q1 = 2 * u.m
    q2 = 3 * u.s
    result = q1 * q2
    assert result == 6 * u.m * u.s, f"Expected 6 m*s, got {result}"
    print("  ✓ Multiplication")

    # Division
    q1 = 6 * u.m
    q2 = 2 * u.s
    result = q1 / q2
    assert result == 3 * u.m / u.s, f"Expected 3 m/s, got {result}"
    print("  ✓ Division")

    # Power
    q1 = 2 * u.m
    result = q1 ** 2
    assert result == 4 * u.m ** 2, f"Expected 4 m^2, got {result}"
    print("  ✓ Power")

    print("All basic operations work correctly ✓")


def test_quantity_with_arrays():
    """Test that Quantity operations with numpy arrays still work."""
    print("\nTesting Quantity operations with numpy arrays...")

    # Quantity + array (dimensionless)
    q = 1 * u.dimensionless_unscaled
    arr = np.array([1, 2, 3])
    result = q + arr
    assert np.array_equal(result.value, [2, 3, 4])
    print("  ✓ Quantity + dimensionless array")

    # Quantity * array
    q = 2 * u.m
    arr = np.array([1, 2, 3])
    result = q * arr
    assert np.array_equal(result.value, [2, 4, 6])
    assert result.unit == u.m
    print("  ✓ Quantity * array")

    print("Operations with arrays work correctly ✓")


def test_incompatible_units():
    """Test that incompatible unit operations still raise appropriate errors."""
    print("\nTesting that incompatible unit operations still raise errors...")

    q1 = 1 * u.m
    q2 = 1 * u.s

    try:
        result = q1 + q2
        print("  ✗ Should have raised an error for m + s")
        assert False, "Should have raised UnitConversionError"
    except u.UnitConversionError:
        print("  ✓ Correctly raised UnitConversionError for incompatible units")

    print("Error handling works correctly ✓")


def test_ufunc_operations():
    """Test that various ufunc operations still work."""
    print("\nTesting ufunc operations...")

    # Trigonometric functions
    q = 45 * u.deg
    result = np.sin(q)
    expected = np.sin(np.pi / 4)
    assert abs(result.value - expected) < 1e-10, f"Expected {expected}, got {result.value}"
    print("  ✓ np.sin with angles")

    # sqrt
    q = 4 * u.m ** 2
    result = np.sqrt(q)
    assert result == 2 * u.m, f"Expected 2 m, got {result}"
    print("  ✓ np.sqrt")

    # abs
    q = -5 * u.m
    result = np.abs(q)
    assert result == 5 * u.m, f"Expected 5 m, got {result}"
    print("  ✓ np.abs")

    # maximum
    q1 = 1 * u.m
    q2 = 2 * u.m
    result = np.maximum(q1, q2)
    assert result == 2 * u.m, f"Expected 2 m, got {result}"
    print("  ✓ np.maximum")

    print("Ufunc operations work correctly ✓")


def test_comparison_operations():
    """Test that comparison operations still work."""
    print("\nTesting comparison operations...")

    q1 = 1 * u.m
    q2 = 100 * u.cm
    q3 = 2 * u.m

    assert q1 == q2, "1 m should equal 100 cm"
    print("  ✓ Equality with equivalent units")

    assert q1 < q3, "1 m should be less than 2 m"
    print("  ✓ Less than comparison")

    assert q3 > q1, "2 m should be greater than 1 m"
    print("  ✓ Greater than comparison")

    print("Comparison operations work correctly ✓")


if __name__ == "__main__":
    test_basic_quantity_operations()
    test_quantity_with_arrays()
    test_incompatible_units()
    test_ufunc_operations()
    test_comparison_operations()

    print("\n" + "=" * 50)
    print("All regression tests passed! ✓✓✓")
    print("=" * 50)
