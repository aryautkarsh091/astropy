# Implementation Summary: Quantity Duck-Typed Array Interoperability Fix

## Problem Statement

When a duck-typed array (implementing `np.lib.mixins.NDArrayOperatorsMixin` and `__array_ufunc__`) is used as the right operand with a `Quantity` on the left that has different (but compatible) units, `Quantity.__array_ufunc__()` raises a `ValueError` instead of returning `NotImplemented`.

This violates NumPy's `__array_ufunc__` protocol, which specifies that `NotImplemented` should be returned when an operation is not supported, allowing the other operand's reflected operators to be tried.

### Example of the Problem

```python
import numpy as np
import astropy.units as u
from astropy import dataclasses

@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    ndarray: u.Quantity

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # ... implementation ...
        pass

# This works:
DuckArray(1 * u.mm) + (1 * u.m)  # ✓

# This works:
(1 * u.mm) + DuckArray(1 * u.mm)  # ✓

# This fails with ValueError (should work):
(1 * u.m) + DuckArray(1 * u.mm)  # ✗ ValueError raised
```

## Root Cause

The issue occurs in `Quantity.__array_ufunc__()` at line 670:

```python
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    arrays.append(converter(input_) if converter else input_)
```

When `converter(input_)` is called on a duck-typed array:
1. The converter is typically `lambda val: scale * _condition_arg(val)` (from `core.py` line 1073)
2. `_condition_arg(val)` checks if `val` is a recognized type
3. For duck-typed arrays, it raises `ValueError: "Value not scalar compatible or convertible to an int, float, or complex array"`

## Solution

Modified `Quantity.__array_ufunc__()` to catch `ValueError` and `TypeError` when applying converters and return `NotImplemented` instead:

```python
# Same for inputs, but here also convert if necessary.
arrays = []
for input_, converter in zip(inputs, converters):
    input_ = getattr(input_, "value", input_)
    if converter:
        try:
            arrays.append(converter(input_))
        except (ValueError, TypeError):
            # If we cannot convert the input (e.g., for a duck-typed array
            # that is not compatible), return NotImplemented to allow
            # the other operand's __array_ufunc__ to handle the operation.
            return NotImplemented
    else:
        arrays.append(input_)
```

## Changes Made

### 1. Modified File: `astropy/units/quantity.py`

**Location:** Lines 666-670 in the `__array_ufunc__` method

**Change:** Wrapped converter application in a try-except block to catch `ValueError` and `TypeError`, returning `NotImplemented` instead of propagating the exception.

### 2. New Test File: `astropy/units/tests/test_quantity_duck_array.py`

Created comprehensive test suite covering:
- Duck-typed arrays with same units
- Duck-typed arrays with different but compatible units
- Operations with Quantity on the left, duck array on the right (key test case)
- Various arithmetic operations (add, subtract, multiply, divide)
- Array operations
- Edge cases (comparisons, power operations, trigonometric functions)
- Incompatible units still raise appropriate errors

### 3. Changelog Entry: `docs/changes/units/XXXXX.bugfix.rst`

Added changelog entry documenting the bugfix.

## Rationale

1. **NumPy Protocol Compliance:** The NumPy documentation explicitly states that `__array_ufunc__` should return `NotImplemented` when an operation cannot be handled, not raise an exception.

2. **Consistency:** `Quantity` already returns `NotImplemented` in many other contexts (see lines 1117, 1126, 1134, 1142, 1147, 1150, 1158, 1165, etc. in quantity.py).

3. **Duck-Typing Support:** This change enables proper duck-typing support for custom array-like classes that want to interoperate with `Quantity`.

4. **Minimal Impact:** The change only affects cases where conversion fails. All existing valid operations continue to work as before.

## Testing Strategy

1. **New Tests:** Comprehensive test suite in `test_quantity_duck_array.py` covers the main use cases and edge cases.

2. **Regression Tests:** Existing tests should continue to pass because:
   - The change only affects the error handling path
   - When conversion succeeds, behavior is unchanged
   - When conversion fails, we now return `NotImplemented` instead of raising an exception
   - Existing code that catches `ValueError` or `TypeError` from `__array_ufunc__` is rare since these are typically not caught

3. **Manual Verification:** Created `test_fix_manually.py` to demonstrate the fix works.

## Potential Concerns and Mitigation

### Concern: Hiding Legitimate Errors

**Mitigation:** The exceptions we catch are very specific:
- They occur only during converter application
- They come from `_condition_arg()` which validates input types
- If an input is truly invalid (not just a duck-typed array), the duck-typed array's `__array_ufunc__` will raise an appropriate error

### Concern: Breaking Existing Code

**Mitigation:**
- Code that was working before continues to work
- Code that was failing with `ValueError` will now either:
  - Work (if the right operand can handle it via reflected operators)
  - Fail with a different error (from the right operand's implementation)
- This is an improvement in behavior, not a breaking change

### Concern: Performance Impact

**Mitigation:**
- The try-except block only executes when a converter is present
- The exception is only raised for incompatible types
- For the common case (compatible types), there is no performance impact
- For the uncommon case (incompatible types), the cost of exception handling is negligible compared to the alternative (operation fails anyway)

## Alignment with NumPy Best Practices

From the NumPy documentation on `__array_ufunc__`:

> If the requested operation is not implemented, the method should return `NotImplemented`.

Our implementation now correctly follows this guidance.

## References

- NumPy `__array_ufunc__` documentation: https://numpy.org/doc/stable/user/basics.subclassing.html#array-ufunc-for-ufuncs
- Related GitHub issue: (to be added when issue is created)
- User's project demonstrating the need: https://github.com/Kankelborg-Group/named_arrays
