"""Test for duck typing with Quantity."""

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
        print(f"DuckArray.__array_ufunc__ called with function={function.__name__}")

        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


# Test 1: DuckArray on left with mm, Quantity on right with m
print("Test 1: DuckArray(1 * u.mm) + (1 * u.m)")
try:
    result = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"  Success: {result}")
except Exception as e:
    print(f"  Error: {e}")

# Test 2: Quantity on left with mm, DuckArray on right with mm (same units)
print("\nTest 2: (1 * u.mm) + DuckArray(1 * u.mm)")
try:
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"  Success: {result}")
except Exception as e:
    print(f"  Error: {e}")

# Test 3: Quantity on left with m, DuckArray on right with mm (different but compatible units)
print("\nTest 3: (1 * u.m) + DuckArray(1 * u.mm)")
try:
    result = (1 * u.m) + DuckArray(1 * u.mm)
    print(f"  Success: {result}")
except Exception as e:
    print(f"  Error: {e}")
