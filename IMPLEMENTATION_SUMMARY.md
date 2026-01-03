# Implementation Summary: Return NotImplemented from Quantity.__array_ufunc__() for Incompatible Inputs

## Problem Statement

When `Quantity.__array_ufunc__()` encounters incompatible inputs (e.g., duck-typed arrays that cannot be converted to the required units), it raises a `ValueError` instead of returning `NotImplemented`. This prevents the operation from being delegated to the other operand's reflected method (e.g., `__radd__` instead of `__add__`), which is inconsistent with NumPy's array protocol documentation.

### Original Issue

The user is implementing a duck type of `astropy.units.Quantity`. When performing an operation like:
```python
(1 * u.m) + DuckArray(1 * u.mm)
```

They get a `ValueError: Value not scalar compatible or convertible to an int, float, or complex array` from `_condition_arg()` in `astropy/units/core.py`.

According to NumPy's documentation, `__array_ufunc__` should return `NotImplemented` when it cannot handle the operation, allowing Python to try the reflected operation (`__radd__` in this case).

## Solution

### Changes Made

1. **Modified `Quantity.__array_ufunc__()` in `astropy/units/quantity.py`** (lines 666-680):
   - Wrapped the input conversion loop in a try-except block
   - Catch `ValueError` and `TypeError` exceptions that occur during unit conversion
   - Return `NotImplemented` to allow the other operand to handle the operation
   - **Important**: Re-raise `TypeError` exceptions that contain "Unsupported operand type" since these are intentionally raised by `converters_and_unit()` with specific error messages

### Code Changes

```python
# Same for inputs, but here also convert if necessary.
arrays = []
try:
    for input_, converter in zip(inputs, converters):
        input_ = getattr(input_, "value", input_)
        arrays.append(converter(input_) if converter else input_)
except (ValueError, TypeError) as exc:
    # If we cannot convert the inputs (e.g., a duck-typed array that
    # cannot be converted to the right units), return NotImplemented
    # to give the other operand a chance to handle the operation.
    # However, we re-raise TypeError that was explicitly raised by
    # converters_and_unit with a specific "Unsupported operand type" message.
    if isinstance(exc, TypeError) and "Unsupported operand type" in str(exc):
        raise
    return NotImplemented
```

2. **Added comprehensive tests in `astropy/units/tests/test_quantity.py`**:
   - Created new test class `TestQuantityDuckTyping` with two test methods
   - `test_duck_array_incompatible_units()`: Tests the main issue case
   - `test_duck_array_with_subtraction()`: Tests that other operations work correctly

### Tests Added

The tests use a simple `DuckArray` class that wraps a `Quantity` and implements `__array_ufunc__()`. They verify that:
1. Operations with same units still work (backward compatibility)
2. Operations with different but compatible units now work via reflected operations
3. Both addition and subtraction operations are handled correctly
4. The duck-typed array can be on either side of the operation

## Why This Fix is Correct

### Follows NumPy's Documentation

From NumPy's docs on [Array ufunc for ufuncs](https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs):

> "If the requested operation is not implemented, `__array_ufunc__` should return `NotImplemented`."

### Maintains Backward Compatibility

- Successful conversions continue to work as before
- Intentional TypeErrors are still raised (e.g., when converters_and_unit explicitly rejects certain operand combinations)
- Only affects cases that previously raised ValueError/TypeError during conversion

### Enables Duck Typing

This change enables proper duck typing support for Quantity, allowing users to create their own array-like classes that:
- Wrap Quantity objects
- Implement their own `__array_ufunc__()` method
- Can participate in operations with Quantity objects
- Handle unit conversions in their own way

## Testing Strategy

### Manual Verification

Created `verify_fix.py` to verify the code changes are in place correctly.

### Unit Tests

Added `TestQuantityDuckTyping` class with comprehensive tests covering:
- Addition with same units
- Addition with different but compatible units
- Subtraction with different but compatible units
- Duck array as left operand
- Duck array as right operand

### What Still Needs Testing

Once the environment is properly set up, should run:
- Full unit test suite for `astropy.units` to ensure no regressions
- Specifically test error cases to ensure intentional errors are still raised
- Test with various ufuncs (add, subtract, multiply, divide, etc.)

## Files Modified

1. `astropy/units/quantity.py` - Modified `__array_ufunc__()` method
2. `astropy/units/tests/test_quantity.py` - Added `TestQuantityDuckTyping` class

## Files Created (for verification)

1. `test_duck_typing_fix.py` - Standalone test script
2. `verify_fix.py` - Code verification script
3. `IMPLEMENTATION_SUMMARY.md` - This document

## Future Considerations

### Changelog Entry

When this is ready for a PR, create a changelog entry:
```
docs/changes/units/<PR_NUMBER>.bugfix.rst
```

Content:
```
``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it cannot convert inputs with incompatible units. This allows
duck-typed arrays to handle the operation via their reflected methods, enabling
better interoperability with custom array types.
```

### Performance Considerations

The try-except block adds minimal overhead since:
- It only catches exceptions during conversion, not during normal execution
- The common case (successful conversion) has no performance impact
- Exceptions are only caught for incompatible inputs that would have failed anyway

### Edge Cases to Consider

1. What if the converter raises a different exception type?
   - Currently only catching ValueError and TypeError
   - Other exceptions will propagate as before

2. What if the duck-typed array also returns NotImplemented?
   - Python will raise a TypeError with a message like "unsupported operand type(s)"
   - This is the correct behavior per Python's data model

## Conclusion

This fix enables proper duck typing support for `Quantity` by following NumPy's array protocol and returning `NotImplemented` when operations cannot be handled. The implementation is minimal, maintains backward compatibility, and enables the use case described in the original issue.
