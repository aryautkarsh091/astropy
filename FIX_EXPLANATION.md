# Fix for Quantity.__array_ufunc__() Duck-Typed Array Compatibility

## Problem
When a duck-typed array was used as the right operand with a `Quantity` on the left (e.g., `(1 * u.m) + DuckArray(1 * u.mm)`), and they had equivalent but different units, `Quantity.__array_ufunc__()` would raise a `ValueError` instead of returning `NotImplemented`. This prevented the duck array's reflected operator (`__radd__`) from being called, breaking proper operator dispatch.

## Root Cause
In `Quantity.__array_ufunc__()`, when converters are applied to inputs (line 672), if the input is a duck-typed array that's not recognized by `_condition_arg()`, it raises a `ValueError`:

```python
arrays.append(converter(input_) if converter else input_)
```

The converter calls `_condition_arg(duck_array)`, which does:
1. `np.array(duck_array)` - creates an object array
2. Checks if `dtype.kind in ['i', 'f', 'c']`
3. Raises `ValueError` if not

## Solution
Wrap the converter application in a try-except block to catch `ValueError` and `TypeError`, and return `NotImplemented` instead. This follows NumPy's `__array_ufunc__` protocol specification, which states that `NotImplemented` should be returned when the operation is not implemented for the given inputs.

```python
if converter:
    try:
        arrays.append(converter(input_))
    except (ValueError, TypeError):
        # Cannot convert the input - return NotImplemented to allow
        # other operands to handle via reflected methods
        return NotImplemented
else:
    arrays.append(input_)
```

## Changes Made

1. **astropy/units/quantity.py** (lines 666-682):
   - Added try-except around converter application
   - Returns `NotImplemented` on `ValueError` or `TypeError`
   - Added explanatory comment

2. **astropy/units/quantity.py** (lines 636-640):
   - Updated `__array_ufunc__` docstring to document that it can return `NotImplemented`

3. **astropy/units/tests/test_quantity_ufuncs.py** (lines 1409-1503):
   - Added `TestDuckArrayInteraction` class with comprehensive tests:
     * Duck array with equivalent but different units
     * Incompatible duck arrays (proper error handling)
     * Operations with invalid types (strings)
     * Normal Quantity operations still work

4. **docs/changes/units/XXXXX.bugfix.rst**:
   - Created changelog entry documenting the fix

## Behavior Changes

### Before Fix
```python
(1 * u.m) + DuckArray(1 * u.mm)  # Raises ValueError
```

### After Fix
```python
(1 * u.m) + DuckArray(1 * u.mm)  # Returns NotImplemented, allows DuckArray.__radd__()
```

### Impact on Error Messages
Operations with truly incompatible types now raise `TypeError` (more appropriate) instead of `ValueError`:

**Before**: `(1 * u.m) + "invalid"` → `ValueError: Value not scalar compatible...`
**After**: `(1 * u.m) + "invalid"` → `TypeError: unsupported operand type(s) for +: 'Quantity' and 'str'`

## Backward Compatibility
- Normal Quantity operations are completely unaffected
- Operations with incompatible units still raise `UnitConversionError` as expected
- Only change is for duck-typed arrays and invalid types, where behavior is now more correct per NumPy protocol

## Testing
All new tests pass and verify:
1. Duck arrays can now properly use reflected operators
2. Normal Quantity arithmetic works as before
3. Incompatible operations still raise appropriate errors
4. Edge cases (strings, incompatible types) are handled correctly
