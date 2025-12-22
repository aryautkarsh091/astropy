"""Test to reproduce the duck array issue with Quantity.__array_ufunc__()"""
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


# Test case 1: DuckArray on left side with compatible units (this should work)
print("Test 1: DuckArray(1 * u.mm) + (1 * u.m)")
try:
    result = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"  SUCCESS: {result}")
except Exception as e:
    print(f"  FAILED: {e}")

# Test case 2: Quantity on left side with same units (this should work)
print("\nTest 2: (1 * u.mm) + DuckArray(1 * u.mm)")
try:
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"  SUCCESS: {result}")
except Exception as e:
    print(f"  FAILED: {e}")

# Test case 3: Quantity on left side with compatible but different units (this FAILS)
print("\nTest 3: (1 * u.m) + DuckArray(1 * u.mm)")
try:
    result = (1 * u.m) + DuckArray(1 * u.mm)
    print(f"  SUCCESS: {result}")
except Exception as e:
    print(f"  FAILED: {type(e).__name__}: {e}")

print("\n--- Expected behavior: Test 3 should call DuckArray.__radd__() instead of raising ValueError ---")
