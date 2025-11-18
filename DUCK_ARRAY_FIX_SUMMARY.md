# Duck Array Compatibility Fix for Quantity.__array_ufunc__

## Problem

When using duck-typed arrays (custom array-like objects) with `astropy.units.Quantity`, operations could fail with a `ValueError` instead of properly delegating to the duck array's reflected operations.

### Example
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
        # ... implementation ...
        return NotImplemented

# This worked:
DuckArray(1 * u.mm) + (1 * u.m)  # ✓

# But this raised ValueError:
(1 * u.m) + DuckArray(1 * u.mm)  # ✗ ValueError
```

### Root Cause

In `Quantity.__array_ufunc__()`, when converters tried to process incompatible duck arrays:

1. The converter function called `_condition_arg()` to validate the input
2. `_condition_arg()` raised `ValueError` for unrecognized types
3. This exception propagated up, preventing the duck array's `__radd__` from being called

According to NumPy's `__array_ufunc__` protocol, when an implementation cannot handle an operation, it should return `NotImplemented` to allow other operands to try their reflected methods.

## Solution

Modified `Quantity.__array_ufunc__()` to catch exceptions during converter application and return `NotImplemented`:

### Changes Made

**File: `astropy/units/quantity.py`**

In the `__array_ufunc__` method (around line 666-679), wrapped converter application in try-except:

```python
# Same for inputs, but here also convert if necessary.
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError):
            # If we cannot convert the input (e.g., it's an incompatible
            # duck array), return NotImplemented to allow the other
            # operand to handle the operation via its reflected method.
            return NotImplemented
    else:
        arrays.append(input_)
```

### Why This Fix is Safe

1. **Unit errors still propagate**: Unit incompatibility errors (`UnitConversionError`, `TypeError`) are raised by `converters_and_unit()` *before* converter application, so they're not affected.

2. **Only affects converter application**: The exceptions caught are specifically from the converter lambda `lambda val: scale * _condition_arg(val)`, which only fails for truly incompatible types.

3. **Consistent with NumPy protocol**: Returning `NotImplemented` is the correct behavior per NumPy's `__array_ufunc__` documentation.

## Testing

### New Tests Added

**File: `astropy/units/tests/test_quantity_ufuncs.py`**

Added `TestDuckArrayCompatibility` class with three tests:

1. `test_quantity_with_duck_array_same_units`: Verifies basic duck array operations work
2. `test_quantity_with_duck_array_equivalent_units`: Tests the key issue case (Quantity on left, duck array on right with equivalent units)
3. `test_quantity_preserves_unit_errors`: Ensures legitimate unit errors are still raised

### Demonstration Script

Created `demo_duck_array.py` to demonstrate the fix works correctly.

## Changelog

**File: `docs/changes/units/XXXXX.bugfix.rst`**

Added changelog entry documenting the behavior change.

## Impact

### Benefits
- Enables proper duck typing compatibility for custom array implementations
- Aligns with NumPy's array protocol conventions
- Allows libraries like `named_arrays` to create Quantity-compatible types

### Backwards Compatibility
- No breaking changes for existing code
- Only affects edge cases where operations previously raised `ValueError`
- Legitimate unit errors still raise appropriate exceptions

## References

- NumPy `__array_ufunc__` documentation: https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs
- Original issue discussion: (GitHub issue link would go here)
- Related project: https://github.com/Kankelborg-Group/named_arrays
