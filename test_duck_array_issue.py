"""Test to reproduce the duck array __array_ufunc__ issue."""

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


def test_duck_array_with_quantity():
    """Test DuckArray with Quantity operations."""

    # Test 1: DuckArray + Quantity with same units (should work)
    print("Test 1: DuckArray(1 * u.mm) + (1 * u.m)")
    result1 = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"Result: {result1}")
    print(f"Result unit: {result1.unit}")
    print()

    # Test 2: Quantity + DuckArray with same units (should work)
    print("Test 2: (1 * u.mm) + DuckArray(1 * u.mm)")
    result2 = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"Result: {result2}")
    print(f"Result unit: {result2.unit}")
    print()

    # Test 3: Quantity + DuckArray with different but convertible units
    # This is the problematic case - it currently raises ValueError
    # but should return NotImplemented to allow __radd__ to be called
    print("Test 3: (1 * u.m) + DuckArray(1 * u.mm)")
    try:
        result3 = (1 * u.m) + DuckArray(1 * u.mm)
        print(f"Result: {result3}")
        print(f"Result unit: {result3.unit}")
    except ValueError as e:
        print(f"ERROR: {e}")
        print("This should have returned NotImplemented and called __radd__ instead!")
    except Exception as e:
        print(f"Unexpected error: {type(e).__name__}: {e}")


if __name__ == "__main__":
    test_duck_array_with_quantity()
