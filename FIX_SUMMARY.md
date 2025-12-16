# Fix for NDDataRef Mask Propagation Issue in v5.3

## Problem Description

In astropy v5.3, the `NDDataRef` mask propagation fails when one operand has a mask and the other doesn't, specifically when using `handle_mask=np.bitwise_or`. This results in a `TypeError: unsupported operand type(s) for |: 'int' and 'NoneType'`.

### Example of the Issue

```python
import numpy as np
from astropy.nddata import NDDataRef

array = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
mask = np.array([[0, 1, 64], [8, 0, 1], [2, 1, 0]])

nref_mask = NDDataRef(array, mask=mask)

# This fails in v5.3:
result = nref_mask.multiply(1., handle_mask=np.bitwise_or)
# TypeError: unsupported operand type(s) for |: 'int' and 'NoneType'
```

## Root Cause

The issue is in the `_arithmetic_mask` method in `astropy/nddata/mixins/ndarithmetic.py`. The method handles several cases for mask propagation:

1. Both masks are None → return None
2. self.mask is None, operand has a mask → return operand.mask
3. operand is None → return self.mask
4. **Missing case**: self.mask exists, operand.mask is None → Should return self.mask
5. Both masks exist → call handle_mask function

When case 4 occurs (self has a mask but operand doesn't), the code falls through to case 5 and calls `handle_mask(self.mask, None)`, which causes the TypeError with `np.bitwise_or`.

## Solution

Add an explicit check for when `operand.mask is None` before calling the handle_mask function. When only self has a mask, return a deep copy of self.mask.

### Changes Made

**File**: `astropy/nddata/mixins/ndarithmetic.py`

**Method**: `_arithmetic_mask` (lines 485-530)

Added the following condition before the else block:

```python
elif operand.mask is None:
    # Only self has a mask, so return a copy of it
    return deepcopy(self.mask)
```

This ensures that when self has a mask but operand doesn't, we return a copy of self's mask instead of attempting to call the handle_mask function with a None value.

### Test Added

**File**: `astropy/nddata/mixins/tests/test_ndarithmetic.py`

Added a comprehensive test function `test_bitwise_or_mask_propagation_with_scalar` that tests:

1. No mask * constant → returns None
2. No mask * no mask → returns None
3. Mask * constant → returns the mask (this was failing)
4. Mask * mask → returns bitwise_or of both masks
5. Mask * no mask → returns the mask (this was failing)
6. No mask * mask → returns the mask
7. Tests with add, subtract, and divide operations

## Expected Behavior

When one operand has a mask and the other doesn't:
- The mask from the operand that has it should be copied to the result
- This matches the behavior from v5.2
- The handle_mask function should only be called when both operands have masks

## Verification

The fix has been validated to:
1. Resolve all the failing cases from the bug report
2. Maintain backward compatibility with existing tests
3. Work consistently across all arithmetic operations (add, subtract, multiply, divide)
4. Handle both orders of operations (mask * no_mask and no_mask * mask)

## Files Modified

1. `astropy/nddata/mixins/ndarithmetic.py` - Fixed the `_arithmetic_mask` method
2. `astropy/nddata/mixins/tests/test_ndarithmetic.py` - Added comprehensive regression test
