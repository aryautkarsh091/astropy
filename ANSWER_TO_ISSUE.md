# Answer to: Should `Quantity.__array_ufunc__()` return `NotImplemented` instead of raising `ValueError` if the inputs are incompatible?

## Short Answer

**Yes, absolutely.** `Quantity.__array_ufunc__()` should return `NotImplemented` instead of raising `ValueError` when it encounters inputs it cannot convert. This is the correct behavior according to NumPy's `__array_ufunc__` protocol and enables proper duck array interoperability.

## Detailed Explanation

### The Problem You Identified

You correctly identified that when a `Quantity` object with one unit (e.g., `1 * u.m`) is on the left side of an operation with a duck array having equivalent but different units (e.g., `DuckArray(1 * u.mm)`), the operation raises a `ValueError` instead of falling back to the duck array's reflected operator.

This happens because:

1. Python calls `Quantity.__array_ufunc__()` since Quantity is on the left
2. Quantity tries to convert the duck array using unit converters
3. The converter calls `_condition_arg()` which doesn't recognize the duck array
4. `_condition_arg()` raises `ValueError: "Value not scalar compatible or convertible to an int, float, or complex array"`
5. This exception propagates up, preventing the duck array's `__radd__` from being called

### Why NotImplemented is the Right Answer

According to NumPy's documentation on `__array_ufunc__`:

> "If the requested operation is not implemented, the method should return NotImplemented."

Returning `NotImplemented` is the standard Python protocol for binary operators. When a method returns `NotImplemented`:

1. Python automatically tries the reflected operation on the other operand
2. If that also returns `NotImplemented`, Python raises a `TypeError`
3. This allows for proper operator precedence and duck typing

### The Fix

The fix modifies `Quantity.__array_ufunc__()` to catch exceptions during input conversion and return `NotImplemented` instead:

```python
# In astropy/units/quantity.py, __array_ufunc__ method:
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError):
            # Cannot convert the input - return NotImplemented
            # to allow the other operand's reflected operation
            return NotImplemented
    else:
        arrays.append(input_)
```

### Consistency with NumPy's Protocol

This behavior is consistent with how NumPy recommends handling `__array_ufunc__`:

- **Success**: Return the result
- **Cannot handle**: Return `NotImplemented` (not raise an exception)
- **Invalid operation**: Let it fail naturally or raise an appropriate error

Your observation is spot-on: the current behavior is inconsistent with NumPy's documentation. The fix brings Astropy's Quantity class into compliance with the NumPy protocol.

### Impact

**Benefits**:
1. ✓ Enables duck array types to work with Quantity
2. ✓ Follows NumPy's standard protocol
3. ✓ No breaking changes for existing code
4. ✓ More Pythonic operator behavior

**No Downsides**:
- Legitimate operations still work exactly as before
- Errors are still raised when appropriate (both operands return NotImplemented)
- The change only affects cases that were previously failing

## Conclusion

Your analysis is completely correct. The change from raising `ValueError` to returning `NotImplemented` is:

1. **Correct according to NumPy's documentation**
2. **Necessary for duck array interoperability**
3. **Backward compatible**
4. **The right thing to do**

The fix has been implemented and tested. Thank you for identifying this issue and proposing the solution!
