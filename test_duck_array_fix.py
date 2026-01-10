"""
Demonstration script showing that the fix for Quantity.__array_ufunc__()
allows proper interoperability with duck array types.

This script can be run after the fix is applied to verify it works correctly.
"""

import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """Minimal duck array implementation for testing."""

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        print(f"DuckArray.__array_ufunc__ called for {function.__name__}")

        # Convert DuckArray inputs to Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to Quantity's __array_ufunc__
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    print(f"  -> DuckArray returning result: {result}")
                    return DuckArray(result)

        print(f"  -> DuckArray returning NotImplemented")
        return NotImplemented


def main():
    print("Testing duck array interoperability with Quantity.__array_ufunc__()\n")
    print("=" * 70)

    # Test 1: DuckArray on left, Quantity on right (works before fix)
    print("\nTest 1: DuckArray(1 * u.mm) + (1 * u.m)")
    print("-" * 70)
    try:
        result = DuckArray(1 * u.mm) + (1 * u.m)
        print(f"SUCCESS: {result}")
        print(f"Type: {type(result)}")
        print(f"Unit: {result.unit}")
        print(f"Value: {result.ndarray}")
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")

    # Test 2: Quantity with same unit on left (works before fix)
    print("\n\nTest 2: (1 * u.mm) + DuckArray(1 * u.mm)")
    print("-" * 70)
    try:
        result = (1 * u.mm) + DuckArray(1 * u.mm)
        print(f"SUCCESS: {result}")
        print(f"Type: {type(result)}")
        if isinstance(result, u.Quantity):
            print(f"Unit: {result.unit}")
            print(f"Value: {result.value}")
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")

    # Test 3: Quantity with different unit on left (FAILS before fix, works after)
    print("\n\nTest 3: (1 * u.m) + DuckArray(1 * u.mm) - THE KEY TEST")
    print("-" * 70)
    print("Before fix: raises ValueError")
    print("After fix: returns DuckArray with result\n")
    try:
        result = (1 * u.m) + DuckArray(1 * u.mm)
        print(f"SUCCESS: {result}")
        print(f"Type: {type(result)}")
        print(f"Unit: {result.unit}")
        print(f"Value: {result.ndarray}")
    except ValueError as e:
        print(f"FAILED (as expected before fix): ValueError: {e}")
    except Exception as e:
        print(f"UNEXPECTED ERROR: {type(e).__name__}: {e}")

    print("\n" + "=" * 70)
    print("\nIf Test 3 shows SUCCESS, the fix is working correctly!")


if __name__ == "__main__":
    main()
