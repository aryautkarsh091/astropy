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


# Test cases
print("Test 1: DuckArray(1 * u.mm) + (1 * u.m)")
try:
    result = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"  Success: {result}")
except Exception as e:
    print(f"  Error: {e}")

print("\nTest 2: (1 * u.mm) + DuckArray(1 * u.mm)")
try:
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"  Success: {result}")
except Exception as e:
    print(f"  Error: {e}")

print("\nTest 3: (1 * u.m) + DuckArray(1 * u.mm) - SHOULD USE REFLECTED OPERATION")
try:
    result = (1 * u.m) + DuckArray(1 * u.mm)
    print(f"  Success: {result}")
except Exception as e:
    print(f"  Error: {e}")

print("\nTest 4: DuckArray(1 * u.m) + (1 * u.mm)")
try:
    result = DuckArray(1 * u.m) + (1 * u.mm)
    print(f"  Success: {result}")
except Exception as e:
    print(f"  Error: {e}")
