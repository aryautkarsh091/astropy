"""
Test script to verify the duck type fix for Quantity.__array_ufunc__()

This script demonstrates the fix for the issue where Quantity.__array_ufunc__()
was raising ValueError instead of returning NotImplemented when encountering
incompatible inputs (e.g., duck-typed arrays).
"""

import dataclasses
import sys
sys.path.insert(0, '/app/.stitch-workspace/astropy')

import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """A minimal duck-typed array that wraps a Quantity."""

    ndarray: u.Quantity

    @property
    def unit(self):
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to their underlying Quantity
        converted_inputs = [
            inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs
        ]

        # Try to delegate to the underlying array types
        for inp in converted_inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *converted_inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


def test_duck_type_operations():
    """Test duck type operations with Quantity."""

    print("=" * 70)
    print("Testing duck type array operations with Quantity")
    print("=" * 70)

    # Test 1: DuckArray as left operand with same units
    print("\nTest 1: DuckArray(1*mm) + (1*mm)")
    try:
        result = DuckArray(1 * u.mm) + (1 * u.mm)
        print(f"  ✓ Success: {result.ndarray} (type: {type(result).__name__})")
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 2
        assert result.ndarray.unit == u.mm
    except Exception as e:
        print(f"  ✗ Failed: {type(e).__name__}: {e}")
        return False

    # Test 2: Quantity as left operand with same units
    print("\nTest 2: (1*mm) + DuckArray(1*mm)")
    try:
        result = (1 * u.mm) + DuckArray(1 * u.mm)
        print(f"  ✓ Success: {result.ndarray} (type: {type(result).__name__})")
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 2
        assert result.ndarray.unit == u.mm
    except Exception as e:
        print(f"  ✗ Failed: {type(e).__name__}: {e}")
        return False

    # Test 3: Quantity as left operand with different but compatible units
    # This is the critical test - Quantity.__array_ufunc__ should return
    # NotImplemented, allowing DuckArray.__radd__ to be called
    print("\nTest 3: (1*m) + DuckArray(1*mm) [CRITICAL TEST]")
    try:
        result = (1 * u.m) + DuckArray(1 * u.mm)
        print(f"  ✓ Success: {result.ndarray} (type: {type(result).__name__})")
        assert isinstance(result, DuckArray)
        assert abs(result.ndarray.value - 1.001) < 1e-10
        assert result.ndarray.unit == u.m
    except Exception as e:
        print(f"  ✗ Failed: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False

    # Test 4: Same as test 3 but with different order
    print("\nTest 4: DuckArray(1*mm) + (1*m)")
    try:
        result = DuckArray(1 * u.mm) + (1 * u.m)
        print(f"  ✓ Success: {result.ndarray} (type: {type(result).__name__})")
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 1001
        assert result.ndarray.unit == u.mm
    except Exception as e:
        print(f"  ✗ Failed: {type(e).__name__}: {e}")
        return False

    print("\n" + "=" * 70)
    print("All tests passed! ✓")
    print("=" * 70)
    return True


if __name__ == "__main__":
    success = test_duck_type_operations()
    sys.exit(0 if success else 1)
