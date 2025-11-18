# Fix for Quantity.__array_ufunc__() Duck Array Compatibility

## Problem

When `Quantity.__array_ufunc__()` was called with duck-typed arrays that have incompatible but convertible units, it would raise a `ValueError` instead of returning `NotImplemented`. This prevented the proper fallback to reflected operations (like `__radd__`, `__rmul__`, etc.) on the duck array.

### Example of the Problem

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
        # Delegate to underlying Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)
        return NotImplemented

# This worked:
result = DuckArray(1 * u.mm) + (1 * u.m)  # OK

# This worked:
result = (1 * u.mm) + DuckArray(1 * u.mm)  # OK

# This raised ValueError:
result = (1 * u.m) + DuckArray(1 * u.mm)  # ValueError!
```

### Root Cause

The error occurred in the unit conversion process:

1. `Quantity.__array_ufunc__()` determines the converters needed to bring all inputs to compatible units
2. These converters are lambda functions that call `_condition_arg()` to validate and convert values
3. `_condition_arg()` raises `ValueError` when it encounters a duck-typed array it doesn't recognize
4. This `ValueError` propagated up and prevented `NotImplemented` from being returned

## Solution

Modified `Quantity.__array_ufunc__()` (in `astropy/units/quantity.py`) to catch `ValueError` and `TypeError` exceptions during converter application and return `NotImplemented` instead. This allows Python's operator resolution to try the reflected operation on the other operand.

### Key Implementation Details

1. **Exception Handling Location**: Added try-except block around converter application in the loop at lines 670-685

2. **Selective Exception Catching**: The fix carefully distinguishes between:
   - Errors from `_condition_arg()` for unrecognized duck arrays → return `NotImplemented`
   - Legitimate `UnitConversionError` (which inherits from `ValueError`) → re-raise
   - Legitimate `UnitTypeError` (which inherits from `TypeError`) → re-raise

3. **Preserved Behavior**: Operations between truly incompatible units (e.g., meters + seconds) still correctly raise `UnitConversionError`

### Code Changes

```python
# Same for inputs, but here also convert if necessary.
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError) as exc:
            # If the converter cannot handle the input (e.g., a duck-typed
            # array that is not recognized by the converter), return
            # NotImplemented to allow the other operand's reflected
            # operation (__radd__, __rmul__, etc.) to be tried.
            # However, we need to be careful not to suppress legitimate
            # errors like UnitConversionError which inherit from ValueError.
            if isinstance(exc, (UnitConversionError, UnitTypeError)):
                # This is a legitimate unit incompatibility, re-raise it
                raise
            # Otherwise, this is likely a duck-typed array that cannot
            # be handled by the converter
            return NotImplemented
    else:
        arrays.append(input_)
```

## Tests

Added comprehensive tests in `astropy/units/tests/test_quantity.py`:

1. `TestQuantityDuckArrayCompatibility.test_duck_array_with_different_compatible_units()`:
   - Tests operations between Quantity and duck arrays with compatible but different units
   - Verifies that the duck array's `__array_ufunc__` is properly invoked
   - Tests multiple operations (addition, multiplication)

2. `TestQuantityDuckArrayCompatibility.test_duck_array_incompatible_units_still_raise_error()`:
   - Ensures that legitimate unit incompatibilities still raise `UnitConversionError`
   - Verifies that the fix doesn't suppress real errors

## Compatibility

This change is backward compatible:
- Existing code continues to work as before
- Operations between Quantity objects are unaffected
- Only affects interaction with duck-typed arrays that previously raised ValueError

## Adherence to NumPy Protocol

This fix aligns with NumPy's `__array_ufunc__` protocol documentation, which states:

> If the requested operation is not implemented, the object should return `NotImplemented` (and may also raise an error, if so desired).

The previous behavior of raising `ValueError` without returning `NotImplemented` prevented proper operator resolution in Python.
