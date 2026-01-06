# Duck Array Compatibility Fix for Quantity.__array_ufunc__()

## Problem Summary

The issue was reported in GitHub where users trying to implement duck types of `astropy.units.Quantity` encountered a `ValueError` when using reflected arithmetic operators with quantities that have equivalent but different units.

### Example of the Problem

```python
import numpy as np
import astropy.units as u

class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    def __init__(self, quantity):
        self.ndarray = quantity

    @property
    def unit(self):
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Duck array implementation...
        pass

# This worked:
DuckArray(1 * u.mm) + (1 * u.m)  # ✓

# This worked:
(1 * u.mm) + DuckArray(1 * u.mm)  # ✓

# This FAILED with ValueError:
(1 * u.m) + DuckArray(1 * u.mm)  # ✗ ValueError!
```

The error occurred because when `Quantity.__array_ufunc__()` tried to convert the duck array's value to compatible units, the `_condition_arg()` function raised a `ValueError` for unrecognized types.

## Root Cause

1. When `(1 * u.m) + DuckArray(1 * u.mm)` is evaluated, Python calls `Quantity.__add__()`, which uses `__array_ufunc__`
2. `Quantity.__array_ufunc__()` determines that the units (m and mm) are compatible and creates a converter function
3. The converter tries to scale the duck array's value, calling `_condition_arg()` on it
4. `_condition_arg()` doesn't recognize the duck array type and raises `ValueError`
5. This prevents the duck array's `__radd__()` method from being called

## Solution

Modified `Quantity.__array_ufunc__()` in `astropy/units/quantity.py` to catch `ValueError` and `TypeError` exceptions when applying converters and return `NotImplemented` instead. This follows the NumPy `__array_ufunc__` protocol (NEP 13), which states:

> If the requested operation is not implemented, the method should return `NotImplemented`

### Changes Made

**File: `astropy/units/quantity.py` (lines 666-680)**

```python
# Same for inputs, but here also convert if necessary.
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError) as exc:
            # If we cannot convert the input (e.g., it's an incompatible
            # duck array), return NotImplemented so that other operands
            # get a chance to handle the operation via their reflected
            # operators (__radd__, __rmul__, etc.).
            return NotImplemented
    else:
        arrays.append(input_)
```

**File: `astropy/units/tests/test_quantity_ufuncs.py` (lines 1409-1487)**

Added comprehensive test class `TestDuckArrayCompatibility` with two test methods:
1. `test_quantity_ufunc_with_incompatible_duck_array()`: Tests that `__array_ufunc__` returns `NotImplemented` for incompatible duck arrays
2. `test_quantity_addition_with_duck_array_returns_notimplemented()`: Tests the full operation flow with duck arrays

**File: `docs/changes/units/XXXXX.bugfix.rst`**

Added changelog entry describing the fix.

## Impact Analysis

### Positive Impact
- Duck array types can now properly implement their own unit handling
- Follows NumPy's `__array_ufunc__` protocol correctly
- Enables reflected operators to work as expected

### No Breaking Changes
The fix does NOT affect existing behavior because:

1. **Regular Quantity operations**: When two `Quantity` objects with incompatible units are used, `converters_and_unit()` raises `UnitConversionError` BEFORE the converter application loop. This behavior is unchanged.

2. **Compatible units**: When units are compatible (even if different), the converter successfully converts the value. This behavior is unchanged.

3. **Only affects duck arrays**: The `ValueError`/`TypeError` from `_condition_arg()` only occurs when processing types that `_condition_arg()` doesn't recognize (i.e., duck arrays or other exotic types). For these cases, returning `NotImplemented` is the correct behavior.

## Testing

New tests verify:
1. Direct `__array_ufunc__` calls with incompatible types return `NotImplemented`
2. Arithmetic operations between `Quantity` and duck arrays work correctly:
   - Same units (worked before, still works)
   - Different but compatible units (broken before, now works)
3. Duck arrays can implement their own unit handling via reflected operators

## References

- NumPy Enhancement Proposal 13 (NEP 13): A Mechanism for Overriding Ufuncs
- NumPy documentation on `__array_ufunc__`: https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs
- GitHub Issue: [Link to issue when available]

## Files Modified

1. `astropy/units/quantity.py` - Modified `__array_ufunc__()` method
2. `astropy/units/tests/test_quantity_ufuncs.py` - Added test class
3. `docs/changes/units/XXXXX.bugfix.rst` - Added changelog entry
