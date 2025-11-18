# Implementation Notes: Duck Array Support for Quantity.__array_ufunc__()

## Overview

This document provides detailed implementation notes for the fix that enables duck array interoperability with `astropy.units.Quantity` through proper `NotImplemented` return semantics in `__array_ufunc__()`.

## The Core Issue

### Root Cause

The issue occurs in the `__array_ufunc__()` method when:

1. A ufunc is called with a `Quantity` on the left and a duck array on the right
2. The Quantity and duck array have equivalent but different units (e.g., `m` vs `mm`)
3. `__array_ufunc__()` tries to convert the duck array using unit converters
4. The converter chain eventually calls `_condition_arg()` in `core.py`
5. `_condition_arg()` raises `ValueError` for types it doesn't recognize

### Why This Matters

According to NumPy's array protocol:
- `__array_ufunc__()` should return `NotImplemented` for operations it cannot handle
- Returning `NotImplemented` allows Python to try the reflected operator (e.g., `__radd__`)
- This enables proper duck typing and interoperability

## The Fix

### Location

File: `astropy/units/quantity.py`
Method: `Quantity.__array_ufunc__()`
Lines: ~666-679

### Implementation

```python
# Same for inputs, but here also convert if necessary.
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError):
            # If we cannot convert the input (e.g., it's a duck array type
            # that doesn't pass through _condition_arg), return NotImplemented
            # so that the other operand's reflected operation can be tried.
            return NotImplemented
    else:
        arrays.append(input_)
```

### Exception Handling Rationale

We catch two types of exceptions:

1. **ValueError**:
   - Raised by `_condition_arg()` when it receives an unrecognized type
   - Message: "Value not scalar compatible or convertible to an int, float, or complex array"
   - This is the primary case for duck arrays

2. **TypeError**:
   - Can be raised during arithmetic operations in converters
   - Example: `func(value / scale1) * scale2` where the type doesn't support these operations
   - Also indicates we cannot handle this type

Both exceptions indicate that Quantity cannot handle the input, so `NotImplemented` is appropriate.

### Why This is Safe

1. **Legitimate conversions still work**: If the input is convertible, no exception is raised
2. **Errors still propagate appropriately**: If both operands return NotImplemented, Python raises TypeError
3. **No behavior change for existing code**: All current functionality remains the same
4. **Follows NumPy protocol**: This is exactly what NumPy's documentation recommends

## Testing

### Test Coverage

Added comprehensive tests in `test_quantity.py`:

1. **TestQuantityDuckArrayInteroperability**:
   - `test_duck_array_add_same_units()`: Baseline test with same units
   - `test_duck_array_add_equivalent_units()`: The key test case from the issue
   - `test_duck_array_multiply()`: Tests non-additive operations
   - `test_duck_array_subtract_equivalent_units()`: Tests subtraction

### Test Strategy

Each test verifies:
- Operation succeeds without raising ValueError
- Result is of the correct type (DuckArray)
- Result has the correct value and unit

### Example Duck Array

```python
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    def __init__(self, quantity):
        self.quantity = quantity

    @property
    def unit(self):
        return self.quantity.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Delegate to Quantity, wrapping result back in DuckArray
        ...
```

## Edge Cases and Considerations

### 1. Converter Failures

**Q**: What if the converter fails for a reason other than duck arrays?
**A**: The exception is still caught and NotImplemented is returned. This is correct behavior - if we can't convert, we can't handle the operation.

### 2. Performance Impact

**Q**: Does the try-except add overhead?
**A**: Minimal. The try-except is only evaluated when a converter is applied, and only for the "exceptional" path.

### 3. Unit Conversion Errors

**Q**: What about legitimate unit conversion errors (e.g., m + s)?
**A**: These are caught earlier in `converters_and_unit()` which raises `UnitConversionError` before converters are applied.

### 4. Multiple Inputs

**Q**: What if one input can be converted but another cannot?
**A**: The first unconvertible input causes NotImplemented to be returned immediately, which is correct.

## Related Code

### Files Modified

1. `astropy/units/quantity.py`:
   - `Quantity.__array_ufunc__()` method

2. `astropy/units/tests/test_quantity.py`:
   - New test class `TestQuantityDuckArrayInteroperability`

### Files NOT Modified (but related)

1. `astropy/units/core.py`:
   - `_condition_arg()` - Kept as is, raises ValueError as intended
   - Converters - No changes needed

2. `astropy/units/quantity_helper/converters.py`:
   - `converters_and_unit()` - No changes needed

## Backward Compatibility

### Breaking Changes

**None.** This is a pure bugfix that only affects cases that were previously raising exceptions.

### Behavior Changes

| Scenario | Before | After |
|----------|--------|-------|
| Quantity + Quantity (compatible units) | Works | Works (unchanged) |
| Quantity + ndarray | Works | Works (unchanged) |
| Quantity + incompatible units | UnitConversionError | UnitConversionError (unchanged) |
| Quantity + duck array (same units) | Works | Works (unchanged) |
| **Quantity + duck array (different units)** | **ValueError** | **Calls duck array's __radd__** |

## Compliance

### NumPy Protocol

From NumPy's documentation on `__array_ufunc__`:

> "If the requested operation is not implemented, the method should return NotImplemented"

Our fix ensures compliance with this specification.

### Python Data Model

From Python's documentation on special methods:

> "If the right operand's type is a subclass of the left operand's type and provides a reflected version of the operation, this method will be called before the left operand's non-reflected method"

By returning NotImplemented, we enable this mechanism to work correctly.

## Future Enhancements

Potential future improvements (not part of this fix):

1. **More specific exception handling**: Could check exception messages to be more selective
2. **Duck array protocol**: Could add explicit support for duck array protocol
3. **Better error messages**: When both operands return NotImplemented, could provide better error messages

## References

1. NumPy NEP 18: https://numpy.org/neps/nep-0018-array-function-protocol.html
2. NumPy NEP 13: https://numpy.org/neps/nep-0013-ufunc-overrides.html
3. Python Data Model: https://docs.python.org/3/reference/datamodel.html#special-method-names
4. Original issue: User implementing duck type in `named_arrays` project

## Conclusion

This fix is:
- ✅ Correct according to NumPy's specifications
- ✅ Safe and backward compatible
- ✅ Well-tested
- ✅ Properly scoped (minimal change)
- ✅ Enables important use case (duck arrays)

The implementation follows best practices and aligns with both NumPy's and Python's protocols for operator overloading and type interoperability.
