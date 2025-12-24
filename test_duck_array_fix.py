#!/usr/bin/env python
"""Standalone test to verify the duck array fix works."""

import sys
import dataclasses


def test_duck_array_fix():
    """Test that the fix for duck array compatibility works."""
    import numpy as np

    # Add the astropy directory to path for testing
    sys.path.insert(0, '/app/.stitch-workspace/astropy')

    from astropy import units as u

    @dataclasses.dataclass
    class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
        """A minimal duck array type for testing."""

        ndarray: u.Quantity

        @property
        def unit(self):
            return self.ndarray.unit

        def __array_ufunc__(self, function, method, *inputs, **kwargs):
            # Convert DuckArray inputs to their underlying Quantity
            inputs = [
                inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs
            ]

            # Try to delegate to any ndarray-like input
            for inp in inputs:
                if isinstance(inp, np.ndarray):
                    result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                    if result is not NotImplemented:
                        return DuckArray(result)

            return NotImplemented

    print("Test 1: DuckArray + Quantity with convertible units (DuckArray is left operand)")
    result1 = DuckArray(1 * u.mm) + (1 * u.m)
    assert isinstance(result1, DuckArray), f"Expected DuckArray, got {type(result1)}"
    assert abs(result1.ndarray.value - 1001.0) < 1e-10, f"Expected 1001.0, got {result1.ndarray.value}"
    assert result1.unit == u.mm, f"Expected mm, got {result1.unit}"
    print("✓ Test 1 passed")

    print("\nTest 2: Quantity + DuckArray with same units (Quantity is left operand)")
    result2 = (1 * u.mm) + DuckArray(1 * u.mm)
    assert isinstance(result2, u.Quantity), f"Expected Quantity, got {type(result2)}"
    assert abs(result2.value - 2.0) < 1e-10, f"Expected 2.0, got {result2.value}"
    assert result2.unit == u.mm, f"Expected mm, got {result2.unit}"
    print("✓ Test 2 passed")

    print("\nTest 3: Quantity + DuckArray with different but convertible units")
    print("This is the CRITICAL TEST - it should work with the fix!")
    result3 = (1 * u.m) + DuckArray(1 * u.mm)
    assert isinstance(result3, DuckArray), f"Expected DuckArray, got {type(result3)}"
    assert abs(result3.ndarray.value - 1.001) < 1e-10, f"Expected 1.001, got {result3.ndarray.value}"
    assert result3.unit == u.m, f"Expected m, got {result3.unit}"
    print("✓ Test 3 passed - THE FIX WORKS!")

    print("\nTest 4: Similar test with subtraction")
    result4 = (1 * u.m) - DuckArray(1 * u.mm)
    assert isinstance(result4, DuckArray), f"Expected DuckArray, got {type(result4)}"
    assert abs(result4.ndarray.value - 0.999) < 1e-10, f"Expected 0.999, got {result4.ndarray.value}"
    assert result4.unit == u.m, f"Expected m, got {result4.unit}"
    print("✓ Test 4 passed")

    print("\n" + "=" * 60)
    print("ALL TESTS PASSED! The duck array fix is working correctly.")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_duck_array_fix()
    except Exception as e:
        print(f"\n✗ TEST FAILED: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
