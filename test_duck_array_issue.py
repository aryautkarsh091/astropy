"""Test to reproduce the duck array issue with __array_ufunc__."""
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


# Test case 1: DuckArray on left with same units - works
print("Test 1: DuckArray(1 * u.mm) + (1 * u.mm)")
try:
    result = DuckArray(1 * u.mm) + (1 * u.mm)
    print(f"  Result: {result}")
    print("  ✓ PASSED")
except Exception as e:
    print(f"  ✗ FAILED: {e}")

# Test case 2: Quantity on left with same units - works
print("\nTest 2: (1 * u.mm) + DuckArray(1 * u.mm)")
try:
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"  Result: {result}")
    print("  ✓ PASSED")
except Exception as e:
    print(f"  ✗ FAILED: {e}")

# Test case 3: DuckArray on left with different but compatible units - works
print("\nTest 3: DuckArray(1 * u.mm) + (1 * u.m)")
try:
    result = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"  Result: {result}")
    print("  ✓ PASSED")
except Exception as e:
    print(f"  ✗ FAILED: {e}")

# Test case 4: Quantity on left with different but compatible units - FAILS
print("\nTest 4: (1 * u.m) + DuckArray(1 * u.mm)")
try:
    result = (1 * u.m) + DuckArray(1 * u.mm)
    print(f"  Result: {result}")
    print("  ✓ PASSED")
except Exception as e:
    print(f"  ✗ FAILED: {type(e).__name__}: {e}")
