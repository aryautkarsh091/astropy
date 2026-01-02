# Duck Array Interoperability Fix

## Summary

Modified `Quantity.__array_ufunc__()` to return `NotImplemented` instead of raising `ValueError` when encountering incompatible inputs (such as duck-typed arrays). This change enables proper operator reflection according to NumPy's `__array_ufunc__` protocol.

## Problem

Previously, when a `Quantity` with certain units was the left operand and a duck-typed array (implementing `NDArrayOperatorsMixin`) was the right operand with different but convertible units, a `ValueError` was raised:

```python
(1 * u.m) + DuckArray(1 * u.mm)  # Raised ValueError
```

The error occurred because:
1. Python calls `Quantity.__add__()` which delegates to `__array_ufunc__()`
2. `__array_ufunc__()` attempts to convert inputs using unit converters
3. The converter calls `_condition_arg()` on the duck-typed array
4. `_condition_arg()` raises `ValueError` because it doesn't recognize the duck type
5. The exception propagates, preventing the reflected operator from being tried

## Solution

### Code Changes

**File:** `astropy/units/quantity.py`

**Location:** `Quantity.__array_ufunc__()` method, lines 666-679

**Change:** Wrapped the converter application in a try-except block:

```python
# Before:
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    arrays.append(converter(input_) if converter else input_)

# After:
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError):
            # If we cannot convert the input (e.g., it's a duck-typed array
            # that doesn't work with _condition_arg), return NotImplemented
            # to allow the other operand's reflected operation to be tried.
            return NotImplemented
    else:
        arrays.append(input_)
```

### Test Coverage

**File:** `astropy/units/tests/test_quantity.py`

**Addition:** New test class `TestQuantityDuckTypedArrays` with comprehensive tests:

1. `test_duck_array_right_operand_same_units()` - Duck array as right operand with same units
2. `test_duck_array_right_operand_convertible_units()` - **Key test:** Duck array as right operand with different but convertible units
3. `test_duck_array_left_operand()` - Duck array as left operand
4. `test_duck_array_both_operands()` - Duck arrays on both sides
5. `test_duck_array_multiplication()` - Multiplication operations
6. `test_duck_array_subtraction()` - Subtraction operations

## Behavior Change

### Before
```python
(1 * u.m) + DuckArray(1 * u.mm)
# Raised: ValueError: Value not scalar compatible or convertible to an int, float, or complex array
```

### After
```python
(1 * u.m) + DuckArray(1 * u.mm)
# Returns: DuckArray(1.001 * u.m)
# Via: Quantity.__array_ufunc__ returns NotImplemented → DuckArray.__radd__ is called
```

## Compliance with NumPy Protocol

This change brings `Quantity.__array_ufunc__()` into compliance with NumPy's documentation:

> "If the requested operation is not implemented, return `NotImplemented`."

Source: https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs

## Impact Assessment

### Backward Compatibility
- **Low Risk:** The change only affects cases that previously raised exceptions
- Operations that worked before will continue to work the same way
- Duck-typed arrays that implement `__array_ufunc__()` properly will now work correctly
- No changes to public API or existing functionality

### Exception Handling
- Catches both `ValueError` and `TypeError` to handle various conversion failures
- Only affects conversion of non-standard input types
- Standard Quantity operations remain unchanged

## Related Issues

This fix addresses the issue raised about duck-typing compatibility with `astropy.units.Quantity`, specifically when implementing array-like classes using `numpy.lib.mixins.NDArrayOperatorsMixin`.

The issue is particularly relevant for projects that create Quantity-like duck types and need proper operator reflection when units differ between operands.
