# Technical Note: NotImplemented Return in Quantity.__array_ufunc__()

## Background: NEP 13 and __array_ufunc__

NumPy Enhancement Proposal 13 (NEP 13) defines the `__array_ufunc__` protocol for controlling how NumPy ufuncs interact with custom array-like objects. According to NEP 13:

> If one of the arguments implements `__array_ufunc__`, it is executed instead of the ufunc. If more than one argument implements `__array_ufunc__`, they are tried in order: subclasses before superclasses, otherwise left to right. **The first routine returning something other than `NotImplemented` determines the result.**

This means `__array_ufunc__` should return `NotImplemented` when it cannot handle an operation, allowing other operands to try.

## The Bug

Prior to this fix, `Quantity.__array_ufunc__()` would raise `ValueError` when encountering objects it couldn't convert, rather than returning `NotImplemented`. This violated the NEP 13 protocol and prevented duck-typed classes from interoperating with Quantity.

### Call Stack Leading to the Bug

```
1. (1 * u.m) + DuckArray(1 * u.mm)
   ↓
2. Quantity.__array_ufunc__(np.add, '__call__', 1*u.m, DuckArray)
   ↓
3. converters_and_unit(np.add, '__call__', 1*u.m, DuckArray)
   → Returns converters=[None, lambda val: 1000 * _condition_arg(val)], unit=m
   ↓
4. Loop through inputs and apply converters:
   - input_[0] = 1 (value of 1*u.m), converter=None → arrays.append(1)
   - input_[1] = DuckArray, converter=lambda → converter(DuckArray)
   ↓
5. lambda(DuckArray) = 1000 * _condition_arg(DuckArray)
   ↓
6. _condition_arg(DuckArray)
   → Checks: not isinstance(DuckArray, (np.ndarray, float, int, complex, np.void))
   → Tries: np.array(DuckArray)
   → Result has dtype.kind not in ['i', 'f', 'c']
   → Raises: ValueError("Value not scalar compatible...")
```

The `ValueError` from step 6 propagated up and prevented the operation.

## The Fix

The fix wraps the converter application in a try-except block:

```python
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError):
            return NotImplemented
    else:
        arrays.append(input_)
```

### Why This Location?

The try-except is placed specifically around converter application (not around `converters_and_unit`) because:

1. **Unit validation should still fail**: If units are truly incompatible (e.g., m + kg), `converters_and_unit` raises `UnitConversionError`, which should propagate.

2. **Converter application is where duck types fail**: The converters use `_condition_arg`, which validates that values are numeric types. Duck-typed objects fail this check.

3. **Precise error handling**: Only errors from conversion are caught, not errors from unit logic.

### Why ValueError and TypeError?

- **ValueError**: Raised by `_condition_arg` when it encounters unrecognized types
- **TypeError**: May be raised by other conversion operations or type mismatches

Both indicate "I can't handle this input" rather than "this operation is invalid", making them appropriate to convert to `NotImplemented`.

## Behavior After Fix

### Example 1: Duck-Typed Object with Compatible Units
```python
(1 * u.m) + DuckArray(1 * u.mm)
```

**Before:**
- Quantity.__array_ufunc__ tries to convert DuckArray → ValueError
- Operation fails

**After:**
- Quantity.__array_ufunc__ tries to convert DuckArray → ValueError
- Catches ValueError, returns NotImplemented
- Python tries DuckArray.__radd__(1 * u.m)
- DuckArray handles the operation successfully

### Example 2: Incompatible Units (Should Still Fail)
```python
(1 * u.m) + DuckArray(1 * u.kg)
```

**Before and After:**
- converters_and_unit raises UnitConversionError
- Error propagates (not caught by our try-except)
- Operation fails with appropriate error ✓

### Example 3: Normal Quantity Operation (Should Still Work)
```python
(1 * u.m) + (1 * u.mm)
```

**Before and After:**
- Converter applied to numeric array → succeeds
- No exception raised
- Operation completes normally ✓

## Why This Is Correct

1. **Standards Compliant**: Follows NEP 13 protocol by returning `NotImplemented`

2. **Preserves Error Semantics**: Legitimate errors (incompatible units) still raise exceptions

3. **Enables Duck Typing**: Allows external libraries to implement Quantity-like classes

4. **Backward Compatible**: Normal Quantity operations are unaffected

5. **Minimal Change**: Only affects the error path for unrecognized types

## Testing Strategy

Tests verify:
1. Duck-typed objects with same units work
2. Duck-typed objects with compatible but different units work (the bug case)
3. Reflected operations are properly invoked
4. Incompatible units still raise UnitConversionError
5. All arithmetic operations work
6. Normal Quantity operations remain unaffected

## References

- NEP 13: https://numpy.org/neps/nep-0013-ufunc-overrides.html
- Python Data Model (operator overloading): https://docs.python.org/3/reference/datamodel.html#emulating-numeric-types
- Original Issue: User reported inability to implement duck-typed Quantity classes due to ValueError

## Future Considerations

This fix enables a new pattern for extending Quantity functionality. The astropy project may want to:

1. Document the duck-typing pattern in the Quantity documentation
2. Provide a base class or mixin for implementing Quantity-like classes
3. Define a formal protocol for Quantity duck types
4. Add more examples of duck-typed classes to the test suite
