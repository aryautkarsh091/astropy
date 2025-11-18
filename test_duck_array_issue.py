"""Test case for duck array with Quantity __array_ufunc__"""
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


# Test case 1: This should work (does work)
print("Test 1: DuckArray + Quantity")
result1 = DuckArray(1 * u.mm) + (1 * u.m)
print(f"Result: {result1}")

# Test case 2: This should work (does work)
print("\nTest 2: Quantity + DuckArray with same units")
result2 = (1 * u.mm) + DuckArray(1 * u.mm)
print(f"Result: {result2}")

# Test case 3: This should work but currently raises ValueError
print("\nTest 3: Quantity + DuckArray with different (but compatible) units")
try:
    result3 = (1 * u.m) + DuckArray(1 * u.mm)
    print(f"Result: {result3}")
except ValueError as e:
    print(f"ERROR: {e}")
    print("This should have returned NotImplemented and called __radd__ instead!")
