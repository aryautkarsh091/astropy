# Implementation Notes: Duck Array Compatibility Fix

## Overview

This document explains the implementation details of the fix to make `Quantity.__array_ufunc__()` return `NotImplemented` for incompatible inputs, enabling duck array compatibility.

## The Problem in Detail

### Call Stack When Issue Occurs

```
(1 * u.m) + DuckArray(1 * u.mm)
    ↓
np.add.reduce() dispatches to Quantity.__array_ufunc__()
    ↓
Quantity.__array_ufunc__() calls converters_and_unit()
    ↓
converters_and_unit() returns converter functions
    ↓
Quantity.__array_ufunc__() applies converter to DuckArray
    ↓
converter() calls scale * _condition_arg(DuckArray)
    ↓
_condition_arg(DuckArray) raises ValueError
    ↓
ValueError propagates, operation fails ✗
```

### Expected Behavior

```
(1 * u.m) + DuckArray(1 * u.mm)
    ↓
np.add.reduce() dispatches to Quantity.__array_ufunc__()
    ↓
Quantity.__array_ufunc__() tries to apply converter
    ↓
Converter fails, Quantity.__array_ufunc__() returns NotImplemented
    ↓
Python tries reflected operation: DuckArray.__radd__(1 * u.m)
    ↓
DuckArray.__radd__() delegates to DuckArray.__array_ufunc__()
    ↓
DuckArray.__array_ufunc__() handles the operation ✓
```

## Implementation Details

### Why Catch ValueError and TypeError?

1. **ValueError**: Raised by `_condition_arg()` when the input is not convertible to a numeric array
2. **TypeError**: Could be raised during the multiplication `scale * value` if the value doesn't support multiplication

Both exceptions indicate that the input is not compatible with the converter, which is exactly when we should return `NotImplemented`.

### Why This is Safe

The try-except block only wraps the `converter(input_)` call, not any other logic. This means:

1. **Legitimate errors in other code are still raised**: Only converter application is wrapped
2. **Unit conversion errors are still detected**: The converters are already created by `converters_and_unit()`, so unit compatibility is checked there
3. **Normal operations are unaffected**: Plain ndarrays, lists, scalars all work through the converter without raising exceptions

### Edge Cases Considered

1. **Normal Quantity operations**: Still work because converters don't raise exceptions for compatible types
2. **Incompatible units**: Still raise `UnitConversionError` because that's raised during converter creation, not application
3. **Multiple operands**: Each operand is checked independently, so if one fails, we return `NotImplemented` for all
4. **Output arrays**: Not affected because converter application happens before checking outputs

## Testing Strategy

The test class `TestQuantityDuckArrayCompatibility` covers:

1. **Same units**: Verify basic duck array operations work
2. **Equivalent units**: Verify unit conversion works
3. **Reflected operators**: The key test - verify that when Quantity is the left operand, the reflected operator is called
4. **Different operations**: Test addition, subtraction, multiplication
5. **Error cases**: Verify that truly incompatible operations still raise errors

## Performance Implications

The change adds a try-except block to the hot path of ufunc evaluation. However:

1. **No overhead in success case**: Modern Python (3.5+) has negligible try-except overhead when no exception is raised
2. **Only affects edge cases**: Duck arrays are relatively uncommon compared to normal operations
3. **Already in slow path**: Unit conversion and validation already add overhead; the try-except is insignificant

## Alternative Approaches Considered

### 1. Modify `_condition_arg()` to return NotImplemented

**Rejected because**: This function is used in many places, and changing its behavior could break other parts of the codebase.

### 2. Check input type before applying converter

**Rejected because**:
- Hard to determine all valid types (would need isinstance checks for many types)
- Doesn't follow NumPy's protocol (try the operation, return NotImplemented if it fails)

### 3. Have converters return NotImplemented instead of raising

**Rejected because**:
- Converters are lambda functions created dynamically
- Would require significant refactoring of converter creation logic
- Current approach is more localized and easier to understand

## NumPy Protocol Compliance

This change makes Quantity fully compliant with NumPy's `__array_ufunc__` protocol:

> "If the requested operation is not implemented, return `NotImplemented`"
> — [NumPy Documentation](https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs)

The protocol states that `__array_ufunc__` should return `NotImplemented` when:
- The operation is not supported for the given inputs
- The implementation cannot handle the input types

Our change implements this correctly: when the converter cannot handle the input (duck array), we return `NotImplemented`.

## Future Considerations

1. **More sophisticated duck array support**: Could add explicit duck array protocol support
2. **Performance optimization**: Could add fast path for common duck array types
3. **Better error messages**: Could provide hints when duck arrays are detected but operation fails

## References

- NumPy `__array_ufunc__` documentation: https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs
- NEP 18 (Array Function Protocol): https://numpy.org/neps/nep-0018-array-function-protocol.html
- NEP 13 (Duck Array Protocol): https://numpy.org/neps/nep-0013-ufunc-overrides.html
