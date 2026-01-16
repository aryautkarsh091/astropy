# Demonstration: Duck Type Array Compatibility Fix

## The Issue

Before the fix, attempting to use a duck-typed array with `Quantity` would fail when the units differed but were compatible:

```python
import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    ndarray: u.Quantity

    @property
    def unit(self):
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)
        return NotImplemented


# These work in both old and new versions:
result1 = DuckArray(1 * u.mm) + (1 * u.mm)  # ✓ Works
result2 = (1 * u.mm) + DuckArray(1 * u.mm)  # ✓ Works

# This ONLY works after the fix:
result3 = (1 * u.m) + DuckArray(1 * u.mm)   # ✗ ValueError (before) → ✓ Works (after)
```

## What Happens Under the Hood

### Before the Fix

1. Python calls `(1 * u.m).__add__(DuckArray(1 * u.mm))`
2. This delegates to `Quantity.__array_ufunc__(np.add, '__call__', 1*u.m, DuckArray(1*u.mm))`
3. `converters_and_unit` creates a converter to convert meters to millimeters
4. The converter lambda tries to call `_condition_arg(DuckArray(1*u.mm))`
5. `_condition_arg` raises `ValueError` because `DuckArray` is not a recognized numeric type
6. **The ValueError propagates, preventing `DuckArray.__radd__()` from being called**
7. User sees: `ValueError: Value not scalar compatible or convertible to an int, float, or complex array`

### After the Fix

1. Python calls `(1 * u.m).__add__(DuckArray(1 * u.mm))`
2. This delegates to `Quantity.__array_ufunc__(np.add, '__call__', 1*u.m, DuckArray(1*u.mm))`
3. `converters_and_unit` creates a converter to convert meters to millimeters
4. The converter lambda tries to call `_condition_arg(DuckArray(1*u.mm))`
5. `_condition_arg` raises `ValueError` because `DuckArray` is not a recognized numeric type
6. **The try-except in `__array_ufunc__` catches the ValueError and returns `NotImplemented`**
7. Python's dispatch mechanism then calls `DuckArray.__radd__(1 * u.m)`
8. `DuckArray.__radd__` delegates to its wrapped `Quantity`, which handles the unit conversion
9. Result: `DuckArray(1.001 * u.m)` ✓

## NEP 13 Compliance

From [NumPy NEP 13](https://numpy.org/neps/nep-0013-ufunc-overrides.html):

> If the requested operation is not implemented, the `__array_ufunc__` method should return `NotImplemented`. This allows other types to implement the operation.

Our fix ensures Astropy's `Quantity` follows this protocol, enabling better interoperability with the broader NumPy ecosystem.

## Use Cases Enabled

This fix enables several important use cases:

1. **Named Arrays**: Libraries like [named_arrays](https://github.com/Kankelborg-Group/named_arrays) that add dimension names to quantities
2. **Lazy Evaluation**: Wrappers that defer computation until necessary
3. **Distributed Arrays**: Quantities distributed across multiple machines (like Dask)
4. **Custom Storage**: Quantities backed by databases or memory-mapped files
5. **Enhanced Metadata**: Arrays with additional metadata beyond units

All of these can now properly interoperate with `Quantity` objects in arithmetic operations.
