"""Test script to reproduce the duck array issue."""
import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


def test_duck_array_operations():
    """Test various operations with duck arrays and Quantity objects."""

    # Test 1: DuckArray on left, Quantity on right (same units)
    print("Test 1: DuckArray(1 * u.mm) + (1 * u.mm)")
    result = DuckArray(1 * u.mm) + (1 * u.mm)
    print(f"  Result: {result}")
    print(f"  Success: {isinstance(result, DuckArray)}")

    # Test 2: DuckArray on left, Quantity on right (equivalent units)
    print("\nTest 2: DuckArray(1 * u.mm) + (1 * u.m)")
    result = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"  Result: {result}")
    print(f"  Success: {isinstance(result, DuckArray)}")

    # Test 3: Quantity on left, DuckArray on right (same units)
    print("\nTest 3: (1 * u.mm) + DuckArray(1 * u.mm)")
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"  Result: {result}")
    print(f"  Success: {isinstance(result, DuckArray)}")

    # Test 4: Quantity on left, DuckArray on right (equivalent units) - THE PROBLEMATIC CASE
    print("\nTest 4: (1 * u.m) + DuckArray(1 * u.mm) - THE PROBLEMATIC CASE")
    try:
        result = (1 * u.m) + DuckArray(1 * u.mm)
        print(f"  Result: {result}")
        print(f"  Success: {isinstance(result, DuckArray)}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")
        print(f"  This should have returned NotImplemented and called __radd__")


if __name__ == "__main__":
    test_duck_array_operations()
