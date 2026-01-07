# Implementation Notes: Quantity Duck Array Compatibility Fix

## Question from User
> Should `Quantity.__array_ufunc__()` return `NotImplemented` instead of raising `ValueError` if the inputs are incompatible?

## Answer: YES

The user is correct. According to NumPy's array protocol documentation and Python's data model for operators, `__array_ufunc__()` should return `NotImplemented` when it cannot handle an operation, not raise an exception. This allows the protocol to try other operands' methods via operator reflection.

## What Was Wrong

The issue occurred in `Quantity.__array_ufunc__()` at line 670 (original code):

```python
# Same for inputs, but here also convert if necessary.
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    arrays.append(converter(input_) if converter else input_)
```

When the converter function was applied to a duck array input, it internally called `_condition_arg()` which raised `ValueError` if the input couldn't be converted to a numeric array. This error propagated up and prevented `NotImplemented` from being returned.

## What Was Fixed

Added exception handling around the converter application:

```python
# Same for inputs, but here also convert if necessary.
arrays = []
try:
    for input_, converter in zip(inputs, converters):
        input_ = getattr(input_, "value", input_)
        arrays.append(converter(input_) if converter else input_)
except (ValueError, TypeError) as e:
    # If we cannot convert the inputs (e.g., because one of them is
    # an incompatible type that the converter cannot handle), return
    # NotImplemented to allow other operands to handle the operation.
    # This typically happens when the input is a duck array that cannot
    # be converted to a numeric array by _condition_arg().
    return NotImplemented
```

## Why This Is The Right Solution

1. **Follows NumPy Protocol**: The NumPy documentation for `__array_ufunc__` explicitly states that `NotImplemented` should be returned when the operation is not implemented.

2. **Enables Operator Reflection**: When `NotImplemented` is returned, Python's data model tries the reflected operator on the other operand (e.g., `__radd__` instead of `__add__`).

3. **Duck Array Compatibility**: This allows duck array types that wrap Quantities to properly implement their own operation logic.

4. **No Breaking Changes**: Legitimate errors (like incompatible units) still propagate via `UnitConversionError`. Only conversion failures that indicate an incompatible type are converted to `NotImplemented`.

5. **Consistent with `__array_function__`**: The `__array_function__` method already uses similar error handling patterns with `NotImplementedError` being caught and converted to `NotImplemented`.

## Testing Strategy

Added comprehensive tests in `TestQuantityDuckArrayCompatibility`:

1. **Same unit operations**: Verify basic duck array + Quantity works
2. **Reflected operations with same units**: Verify Quantity + duck array works
3. **Different but equivalent units**: The key test case - Quantity with different units + duck array
4. **Multiplication**: Test other operations work correctly
5. **Truly incompatible types**: Verify NotImplemented is returned for types that can't be handled

## Edge Cases Considered

1. **Legitimate conversion errors**: These still raise `UnitConversionError` as expected, because they're raised by `converters_and_unit()` before we reach the try-except block.

2. **Other exceptions**: Only `ValueError` and `TypeError` are caught, which are the exceptions raised by `_condition_arg()`. Other exceptions propagate normally.

3. **Multiple inputs**: The loop handles all inputs, and any conversion failure in any input triggers the `NotImplemented` return.

## References

- NumPy array protocol: https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs
- Python data model: https://docs.python.org/3/reference/datamodel.html#object.__radd__
- NEP 13 (NumPy array protocol): https://numpy.org/neps/nep-0013-ufunc-overrides.html
- NEP 18 (array function protocol): https://numpy.org/neps/nep-0018-array-function-protocol.html
