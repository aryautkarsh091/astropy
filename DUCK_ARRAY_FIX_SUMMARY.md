# Fix for Quantity.__array_ufunc__() to Return NotImplemented for Duck Arrays

## Issue Summary

When `astropy.units.Quantity` encounters incompatible duck array types in `__array_ufunc__()`, it was raising `ValueError` instead of returning `NotImplemented`. This violated the NumPy duck array protocol and prevented duck arrays from using their reflected arithmetic methods (`__radd__`, `__rsub__`, etc.).

### Example Problem

```python
import astropy.units as u

# Custom duck array type
class DuckArray:
    def __init__(self, quantity):
        self.quantity = quantity

    def __radd__(self, other):
        # Handle addition with Quantity
        ...

# This worked:
DuckArray(1 * u.mm) + (1 * u.m)  # ✓

# This also worked:
(1 * u.mm) + DuckArray(1 * u.mm)  # ✓

# But this raised ValueError instead of calling DuckArray.__radd__:
(1 * u.m) + DuckArray(1 * u.mm)  # ✗ ValueError!
```

## Root Cause

The issue occurred in two places within `Quantity.__array_ufunc__()`:

1. **During converter determination** (`converters_and_unit()`):
   - When checking if non-quantity arguments can have arbitrary units, a `TypeError` was raised for duck arrays that couldn't be compared with zero or checked for finiteness.
   - This `TypeError` propagated up instead of returning `NotImplemented`.

2. **During converter application** (applying unit conversion functions):
   - The `_condition_arg()` function validated that values are convertible to numpy arrays.
   - For duck arrays, it raised `ValueError: "Value not scalar compatible or convertible to an int, float, or complex array"`.
   - This `ValueError` propagated up instead of returning `NotImplemented`.

## Solution

Modified `astropy/units/quantity.py` to catch `ValueError` and `TypeError` in `__array_ufunc__()` and return `NotImplemented`, following the NumPy duck array protocol:

### Change 1: Catch TypeError from converters_and_unit()

```python
try:
    converters, unit = converters_and_unit(function, method, *inputs)
except TypeError as exc:
    # If we cannot determine how to convert the inputs because the types
    # are incompatible (e.g., duck arrays), return NotImplemented to allow
    # other operands to handle the operation (duck array protocol).
    # However, let UnitTypeError (which is a subclass of TypeError) and
    # other specific UnitsError exceptions propagate as they indicate
    # real unit incompatibilities.
    if isinstance(exc, UnitsError):
        raise
    return NotImplemented
```

### Change 2: Catch ValueError/TypeError during converter application

```python
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    try:
        arrays.append(converter(input_) if converter else input_)
    except (ValueError, TypeError) as exc:
        # If we cannot convert an input (e.g., because it's an incompatible
        # duck array type), return NotImplemented to allow other operands
        # to handle the operation. However, let any UnitsError propagate.
        if isinstance(exc, UnitsError):
            raise
        return NotImplemented
```

## Important Design Decisions

1. **Let UnitsError exceptions propagate**: `UnitTypeError`, `UnitConversionError`, and other `UnitsError` subclasses indicate real unit incompatibilities (like adding meters to seconds) and should be raised, not suppressed.

2. **Catch both ValueError and TypeError**: Duck arrays can fail in multiple ways:
   - `ValueError` from `_condition_arg()` when the value can't be converted to a numpy array
   - `TypeError` from operations like comparing with zero or checking finiteness

3. **Follow NumPy's duck array protocol**: According to [NumPy documentation](https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs), `__array_ufunc__` should return `NotImplemented` when it cannot handle the operation, allowing Python to try reflected methods on other operands.

## Testing

Created comprehensive test suite in `astropy/units/tests/test_quantity_duck_arrays.py`:

### Test Coverage

1. **DuckArray as right operand**: Tests that duck arrays work correctly when on the right side of operations with both same and compatible units.

2. **DuckArray as left operand**: Verifies that when Quantity is on the left and cannot handle conversion, the duck array's reflected method is called.

3. **Arithmetic operations**: Tests addition, subtraction, multiplication, and division with duck arrays.

4. **Incompatible units**: Ensures that truly incompatible units (like meters + seconds) still raise appropriate errors.

5. **Multiple duck array types**: Tests with both compatible duck arrays (that wrap Quantities) and incompatible duck arrays (that don't know about units).

## Behavior Changes

### Before

```python
(1 * u.m) + DuckArray(1 * u.mm)
# Raised: ValueError: Value not scalar compatible or convertible to an int, float, or complex array
```

### After

```python
(1 * u.m) + DuckArray(1 * u.mm)
# Returns: DuckArray(1001 * u.mm)  # via DuckArray.__radd__
```

## Backward Compatibility

This change is **backward compatible**:

- Operations that previously worked continue to work the same way
- Operations that previously raised `ValueError` or `TypeError` for incompatible duck arrays now return `NotImplemented`, which allows duck arrays to handle them
- Legitimate unit errors (`UnitConversionError`, `UnitTypeError`, etc.) continue to be raised as before

## Benefits

1. **Duck array compatibility**: Custom quantity-like types can now properly interoperate with `astropy.units.Quantity`.

2. **NumPy protocol compliance**: Follows NumPy's documented behavior for `__array_ufunc__`.

3. **Better error messages**: When duck arrays handle operations, they can provide more context-specific error messages.

4. **Extensibility**: Makes it easier for other libraries to create Quantity-compatible types without monkey-patching or workarounds.

## Files Modified

- `astropy/units/quantity.py`: Modified `__array_ufunc__` method to return `NotImplemented` for incompatible types

## Files Added

- `astropy/units/tests/test_quantity_duck_arrays.py`: Comprehensive test suite for duck array compatibility

## References

- [NumPy duck array protocol documentation](https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs)
- [NEP 18 — A dispatch mechanism for NumPy's high level array functions](https://numpy.org/neps/nep-0018-array-function-protocol.html)
- [NEP 13 — A Mechanism for Overriding Ufuncs](https://numpy.org/neps/nep-0013-ufunc-overrides.html)
