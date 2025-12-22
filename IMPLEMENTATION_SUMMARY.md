# Implementation Summary: Duck Array Support for Quantity.__array_ufunc__()

## Overview

This implementation fixes an issue where `Quantity.__array_ufunc__()` raised a `ValueError` when encountering duck-typed arrays that couldn't be converted, instead of returning `NotImplemented` as required by the numpy `__array_ufunc__` protocol.

## Changes Made

### 1. Core Fix: astropy/units/quantity.py

**Location:** Lines 666-680 in `__array_ufunc__()` method

**Change:** Wrapped the converter application in a try-except block to catch `ValueError` and `TypeError`, returning `NotImplemented` when these exceptions occur.

**Before:**
```python
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    arrays.append(converter(input_) if converter else input_)
```

**After:**
```python
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError):
            # If the converter cannot handle the input (e.g., for duck-typed
            # arrays), return NotImplemented to allow other operands to
            # handle the operation via their __array_ufunc__ or reflected
            # operators.
            return NotImplemented
    else:
        arrays.append(input_)
```

### 2. Tests: astropy/units/tests/test_quantity_ufuncs.py

**Added:** New test class `TestQuantityDuckArray` with two comprehensive test methods:

1. **`test_duck_array_with_reflected_add()`**
   - Tests duck array operations with `Quantity` objects
   - Includes three scenarios:
     - DuckArray + Quantity (left operand)
     - Quantity + DuckArray with same units
     - Quantity + DuckArray with different but convertible units (the previously failing case)

2. **`test_duck_array_incompatible_type_returns_not_implemented()`**
   - Verifies that truly incompatible types receive `NotImplemented`
   - Ensures the duck array's `__array_ufunc__` is called as expected

### 3. Changelog: docs/changes/units/duck_array.bugfix.rst

Created a changelog entry following the project's towncrier format, documenting the bugfix.

## Problem Solved

### Original Issue

When using a duck-typed array implementation:
```python
(1 * u.m) + DuckArray(1 * u.mm)  # Previously raised ValueError
```

The operation failed because:
1. `Quantity.__array_ufunc__` tried to convert DuckArray from mm to m
2. The converter called `_condition_arg(DuckArray(...))`
3. `_condition_arg()` raised `ValueError` for unrecognized types
4. This prevented `DuckArray.__radd__` from being called

### After Fix

The same operation now works correctly:
```python
(1 * u.m) + DuckArray(1 * u.mm)  # Returns DuckArray(1001 * u.mm)
```

The operation succeeds because:
1. `Quantity.__array_ufunc__` tries to convert DuckArray
2. The converter raises `ValueError`
3. `__array_ufunc__` catches it and returns `NotImplemented`
4. Python tries `DuckArray.__radd__`, which succeeds

## Benefits

1. **Numpy Protocol Compliance**: Follows numpy's specification that `__array_ufunc__` should return `NotImplemented` for unsupported operations
2. **Duck Array Support**: Enables third-party duck array implementations to work with Quantity
3. **Backward Compatibility**: Only affects cases that previously raised exceptions
4. **Better Interoperability**: Allows custom array types to work seamlessly with astropy Quantities

## Testing

The implementation includes comprehensive tests that verify:
- Duck arrays can use reflected operators with Quantity
- Unit conversion works correctly when duck arrays are involved
- Incompatible types properly trigger the NotImplemented return
- All three operator positions work correctly (left, right, with same/different units)

## Files Modified

1. `astropy/units/quantity.py` - Core fix
2. `astropy/units/tests/test_quantity_ufuncs.py` - Tests
3. `docs/changes/units/duck_array.bugfix.rst` - Changelog entry

## Compatibility

- **Breaking Changes:** None. Only affects error cases.
- **Existing Tests:** No existing tests should be affected, as they test different error scenarios.
- **Python/Numpy Versions:** Compatible with all supported versions.

## References

- [Numpy __array_ufunc__ protocol](https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs)
- [numpy.lib.mixins.NDArrayOperatorsMixin](https://numpy.org/doc/stable/reference/generated/numpy.lib.mixins.NDArrayOperatorsMixin.html)
