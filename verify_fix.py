"""Verify the fix for duck array compatibility"""
import sys
sys.path.insert(0, '/app/.stitch-workspace/astropy')

import dataclasses
import numpy as np
from astropy import units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    ndarray: u.Quantity

    @property
    def unit(self):
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to their underlying Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to any ndarray-like input
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


# Test case 1: This should work
print("Test 1: DuckArray + Quantity (both mm)")
try:
    result = DuckArray(1 * u.mm) + (1 * u.mm)
    print(f"  ✓ Result: {result.ndarray}")
except Exception as e:
    print(f"  ✗ Error: {e}")

# Test case 2: This should work
print("\nTest 2: Quantity + DuckArray (same units)")
try:
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"  ✓ Result: {result.ndarray}")
except Exception as e:
    print(f"  ✗ Error: {e}")

# Test case 3: This is the problematic case - should work after fix
print("\nTest 3: Quantity(m) + DuckArray(mm) - different but compatible units")
try:
    result = (1 * u.m) + DuckArray(1 * u.mm)
    print(f"  ✓ Result: {result.ndarray}")
    print(f"  ✓ Result type: {type(result)}")
except Exception as e:
    print(f"  ✗ Error: {e}")

# Test case 4: Verify that legitimate unit errors are still raised
print("\nTest 4: Quantity(m) + DuckArray(s) - incompatible units")
try:
    result = (1 * u.m) + DuckArray(1 * u.s)
    print(f"  ✗ Should have raised an error but got: {result}")
except u.UnitConversionError as e:
    print(f"  ✓ Correctly raised UnitConversionError: {e}")
except Exception as e:
    print(f"  ? Raised unexpected error: {e}")

print("\n" + "="*60)
print("All tests completed!")
