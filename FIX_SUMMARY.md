# Fix for NDDataRef Mask Propagation Issue in v5.3

## Problem Description

In Astropy v5.3, mask propagation fails when performing arithmetic operations with `handle_mask=np.bitwise_or` and one of the operands does not have a mask. This results in a `TypeError: unsupported operand type(s) for |: 'int' and 'NoneType'`.

### Example of Failing Code (v5.3)

```python
import numpy as np
from astropy.nddata import NDDataRef

array = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
mask = np.array([[0, 1, 64], [8, 0, 1], [2, 1, 0]])

nref_nomask = NDDataRef(array)
nref_mask = NDDataRef(array, mask=mask)

# These fail with TypeError in v5.3:
nref_mask.multiply(1., handle_mask=np.bitwise_or)  # mask * no mask
nref_mask.multiply(nref_nomask, handle_mask=np.bitwise_or)  # mask * no mask
```

## Root Cause

The issue is in the `_arithmetic_mask` method in `astropy/nddata/mixins/ndarithmetic.py`. The method has several conditional branches to handle different mask scenarios:

1. Both masks are `None` → return `None`
2. Only `self.mask` is `None` → return a copy of `operand.mask`
3. `operand` is `None` (collapse operation) → return a copy of `self.mask`
4. **Missing case**: `operand.mask` is `None` but `self.mask` is not
5. Both have masks → call `handle_mask(self.mask, operand.mask)`

When case 4 occurs (e.g., multiplying a masked NDDataRef by a scalar), the code falls through to case 5 and tries to call `np.bitwise_or(mask_array, None)`, which fails because `np.bitwise_or` cannot operate on `None`.

## Solution

Add an explicit check for the case where `operand` exists but `operand.mask` is `None`. In this case, return a copy of `self.mask` since it's the only mask present.

### Code Changes

**File**: `astropy/nddata/mixins/ndarithmetic.py`

**Location**: Lines 525-527 in the `_arithmetic_mask` method

**Change**: Add a new `elif` clause before the final `else`:

```python
elif operand is not None and operand.mask is None:
    # Only self has a mask, so return a copy of it
    return deepcopy(self.mask)
```

This ensures that when only `self` has a mask, it is properly propagated to the result, consistent with the method's docstring: "If only one mask was present this mask is returned."

## Test Coverage

A comprehensive test case has been added to `astropy/nddata/mixins/tests/test_ndarithmetic.py`:

```python
def test_arithmetics_mask_propagation_with_bitwise_or():
    """Test mask propagation with bitwise_or when one operand lacks a mask"""
```

The test covers:
1. No mask × constant (no mask) → result has no mask
2. No mask × no mask → result has no mask
3. Mask × constant (no mask) → result has the mask (was failing in v5.3)
4. Mask × mask → result has combined mask
5. Mask × no mask → result has the mask (was failing in v5.3)
6. No mask × mask → result has the mask
7. Tests with all arithmetic operations (add, subtract, multiply, divide)

## Logic Flow After Fix

| self.mask | operand | operand.mask | Result         | Condition                                    |
|-----------|---------|--------------|----------------|----------------------------------------------|
| None      | not None| None         | None           | Lines 516-519: Both masks are None           |
| None      | not None| value        | operand.mask   | Lines 520-522: Only operand has mask         |
| value     | None    | N/A          | self.mask      | Lines 523-524: Collapse operation            |
| value     | not None| None         | self.mask      | Lines 525-527: Only self has mask (NEW FIX)  |
| value     | not None| value        | handle_mask()  | Lines 528-530: Both have masks               |

## Expected Behavior

After this fix, when one operand does not have a mask, the mask that exists is properly copied to the output, which matches the behavior in v5.2 and the documented behavior in the docstring.

## Files Modified

1. `astropy/nddata/mixins/ndarithmetic.py` - Added check for `operand.mask is None`
2. `astropy/nddata/mixins/tests/test_ndarithmetic.py` - Added regression test

## Backward Compatibility

This fix is fully backward compatible. It restores the behavior from v5.2 and doesn't change any existing working functionality. All existing tests should continue to pass.
