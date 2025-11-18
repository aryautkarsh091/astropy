#!/usr/bin/env python
"""
Test script to verify the duck array fix works correctly.
This can be run without installing the package by setting PYTHONPATH.
"""

import sys
import os

# Add the astropy source to the path so we can import without installing
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

# Import after path is set
from astropy import units as u


class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """A minimal duck array that wraps a Quantity."""

    def __init__(self, quantity):
        self.quantity = quantity

    @property
    def unit(self):
        return self.quantity.unit

    @property
    def value(self):
        return self.quantity.value

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to their underlying Quantity
        converted_inputs = []
        for inp in inputs:
            if isinstance(inp, DuckArray):
                converted_inputs.append(inp.quantity)
            else:
                converted_inputs.append(inp)

        # Try to delegate to Quantity's __array_ufunc__
        for inp in converted_inputs:
            if isinstance(inp, u.Quantity):
                result = inp.__array_ufunc__(function, method, *converted_inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented

    def __repr__(self):
        return f"DuckArray({self.quantity})"


def test_duck_array():
    """Test the duck array interoperability."""

    print("Testing duck array with Quantity interoperability...")
    print()

    # Test 1: Same units, DuckArray on left
    print("Test 1: DuckArray(1*u.mm) + (1*u.mm)")
    duck = DuckArray(1 * u.mm)
    q = 1 * u.mm
    result = duck + q
    print(f"  Result: {result}")
    print(f"  Type: {type(result)}")
    assert isinstance(result, DuckArray), "Result should be DuckArray"
    assert result.quantity == 2 * u.mm, f"Expected 2 mm, got {result.quantity}"
    print("  ✓ Passed")
    print()

    # Test 2: Same units, Quantity on left
    print("Test 2: (1*u.mm) + DuckArray(1*u.mm)")
    result = q + duck
    print(f"  Result: {result}")
    print(f"  Type: {type(result)}")
    assert isinstance(result, DuckArray), "Result should be DuckArray"
    assert result.quantity == 2 * u.mm, f"Expected 2 mm, got {result.quantity}"
    print("  ✓ Passed")
    print()

    # Test 3: Equivalent units, DuckArray on left
    print("Test 3: DuckArray(1*u.mm) + (1*u.m)")
    duck = DuckArray(1 * u.mm)
    q = 1 * u.m
    result = duck + q
    print(f"  Result: {result}")
    print(f"  Type: {type(result)}")
    assert isinstance(result, DuckArray), "Result should be DuckArray"
    assert result.quantity == 1001 * u.mm, f"Expected 1001 mm, got {result.quantity}"
    print("  ✓ Passed")
    print()

    # Test 4: Equivalent units, Quantity on left - THE KEY TEST CASE
    print("Test 4: (1*u.m) + DuckArray(1*u.mm) - THE KEY TEST FROM THE ISSUE")
    try:
        result = q + duck
        print(f"  Result: {result}")
        print(f"  Type: {type(result)}")
        assert isinstance(result, DuckArray), "Result should be DuckArray"
        # The result might be in meters or millimeters depending on which __array_ufunc__ handles it
        result_in_mm = result.quantity.to(u.mm).value
        assert abs(result_in_mm - 1001.0) < 1e-10, f"Expected 1001 mm, got {result_in_mm} mm"
        print("  ✓ Passed - This is the fixed behavior!")
    except ValueError as e:
        print(f"  ✗ Failed with ValueError: {e}")
        print("  This means the fix didn't work - Quantity raised ValueError instead of returning NotImplemented")
        raise
    print()

    # Test 5: Multiplication
    print("Test 5: DuckArray(2*u.m) * (3*u.s)")
    duck = DuckArray(2 * u.m)
    q = 3 * u.s
    result = duck * q
    print(f"  Result: {result}")
    assert isinstance(result, DuckArray), "Result should be DuckArray"
    assert result.quantity == 6 * u.m * u.s, f"Expected 6 m*s, got {result.quantity}"
    print("  ✓ Passed")
    print()

    print("All tests passed! ✓")


if __name__ == "__main__":
    test_duck_array()
