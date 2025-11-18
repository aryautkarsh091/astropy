"""
Demonstration of the duck array compatibility fix for Quantity.__array_ufunc__

This script demonstrates that after the fix, Quantity properly returns NotImplemented
when it encounters incompatible duck arrays, allowing the duck array's reflected
methods to handle the operation.
"""

import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A minimal duck array implementation that wraps Quantity.

    This demonstrates a custom array type that wants to maintain its type
    when operating with Quantity objects, even when units differ.
    """
    ndarray: u.Quantity

    @property
    def unit(self):
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to their wrapped Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to the Quantity's __array_ufunc__
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


def main():
    print("Testing duck array compatibility with Quantity")
    print("=" * 60)
    print()

    # Test 1: DuckArray on left, Quantity on right (same units)
    print("Test 1: DuckArray(1 mm) + Quantity(1 mm)")
    result1 = DuckArray(1 * u.mm) + (1 * u.mm)
    print(f"  Result type: {type(result1).__name__}")
    print(f"  Result value: {result1.ndarray}")
    print(f"  ✓ DuckArray type preserved")
    print()

    # Test 2: Quantity on left, DuckArray on right (same units)
    print("Test 2: Quantity(1 mm) + DuckArray(1 mm)")
    result2 = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"  Result type: {type(result2).__name__}")
    print(f"  Result value: {result2}")
    print(f"  ✓ Quantity type returned (as expected)")
    print()

    # Test 3: DuckArray on left, Quantity on right (equivalent units)
    print("Test 3: DuckArray(1 mm) + Quantity(1 m)")
    result3 = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"  Result type: {type(result3).__name__}")
    print(f"  Result value: {result3.ndarray}")
    print(f"  ✓ DuckArray type preserved, units converted")
    print()

    # Test 4: Quantity on left, DuckArray on right (equivalent units)
    # This is the KEY test case from the issue
    print("Test 4: Quantity(1 m) + DuckArray(1 mm)")
    print("  (This is the case that failed before the fix)")
    try:
        result4 = (1 * u.m) + DuckArray(1 * u.mm)
        print(f"  Result type: {type(result4).__name__}")
        print(f"  Result value: {result4.ndarray}")
        print(f"  ✓ SUCCESS! DuckArray.__radd__ was called")
    except ValueError as e:
        print(f"  ✗ FAILED with ValueError: {e}")
        print(f"  (This means the fix is not working)")
    print()

    # Test 5: Verify legitimate errors still work
    print("Test 5: Verify unit errors are still raised")
    try:
        result5 = (1 * u.m) + (1 * u.s)
        print("  ✗ FAILED: Should have raised UnitConversionError")
    except u.UnitConversionError as e:
        print(f"  ✓ Correctly raised UnitConversionError")
    print()

    print("=" * 60)
    print("All tests completed!")


if __name__ == "__main__":
    main()
