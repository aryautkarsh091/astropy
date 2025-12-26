# Summary of Changes: Quantity Duck-Typing Support

## Problem
`Quantity.__array_ufunc__()` was raising `ValueError` when encountering duck-typed array-like objects (objects that implement the array interface but are not recognized by Quantity's internal `_condition_arg` function). This prevented interoperability with external libraries implementing Quantity-like classes.

## Root Cause
When `Quantity.__array_ufunc__()` attempted to convert inputs using unit converters, the `_condition_arg()` function would raise `ValueError` for unrecognized types instead of allowing `NotImplemented` to be returned. This violated NumPy's NEP 13 protocol, which states that `__array_ufunc__()` should return `NotImplemented` when it cannot handle an operation.

## Solution
Modified `Quantity.__array_ufunc__()` in `astropy/units/quantity.py` to catch `ValueError` and `TypeError` during converter application and return `NotImplemented` instead. This allows Python's operator mechanism to try reflected operations (`__radd__`, `__rsub__`, etc.) on the other operand.

## Changes Made

### 1. Core Fix (`astropy/units/quantity.py`)
- Added try-except block around converter application (lines 671-682)
- Returns `NotImplemented` when converter raises `ValueError` or `TypeError`
- Updated docstring to document `NotImplemented` return value
- Added detailed comments explaining the fix

### 2. Test Suite (`astropy/units/tests/test_quantity_duck_typing.py`)
- New test module with comprehensive tests for duck-typed array-like objects
- Tests cover:
  - Same units operations
  - Compatible but different units operations
  - Reflected operations (the critical case)
  - All basic arithmetic operations
  - Incompatible units still raise errors appropriately

### 3. Documentation (`docs/changes/units/xxxxx.bugfix.rst`)
- Changelog entry documenting the fix

## Behavior Changes

### Before
```python
(1 * u.m) + DuckArray(1 * u.mm)
# Raised: ValueError: Value not scalar compatible or convertible to an int, float, or complex array
```

### After
```python
(1 * u.m) + DuckArray(1 * u.mm)
# Returns: DuckArray(1.001 * u.m)  # Uses DuckArray.__radd__
```

## Impact
- **Backward Compatible**: Normal Quantity operations are unaffected
- **Standards Compliant**: Now follows NEP 13 protocol correctly
- **Improves Interoperability**: Allows external libraries to create Quantity-like classes that work with astropy.units.Quantity
- **Error Handling Preserved**: Legitimate unit errors (e.g., m + kg) still raise appropriate exceptions

## Testing
The fix has been tested with:
1. Duck-typed classes with same units
2. Duck-typed classes with compatible but different units
3. All basic arithmetic operations (+, -, *, /)
4. Incompatible units still properly raise errors
5. Normal Quantity operations remain unaffected
