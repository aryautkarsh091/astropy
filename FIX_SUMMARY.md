# Fix Summary: NDDataRef Mask Propagation Issue

## Problem
In Astropy v5.3, mask propagation in NDData arithmetic operations failed when one operand did not have a mask and `handle_mask` was set to a callable like `np.bitwise_or`.

### Error
```python
>>> nref_mask.multiply(1., handle_mask=np.bitwise_or)
TypeError: unsupported operand type(s) for |: 'int' and 'NoneType'
```

## Root Cause
In the `_arithmetic_mask` method of `NDArithmeticMixin` class (file: `astropy/nddata/mixins/ndarithmetic.py`), when one operand had a mask and the other didn't, the code would fall through to calling the `handle_mask` function with one mask being `None`.

The issue was in the logic flow:
1. Line 516-519: Check if both masks are None → return None ✓
2. Line 520-522: Check if self.mask is None → return copy of operand.mask ✓
3. Line 523-524: Check if operand is None → return copy of self.mask ✓
4. **Missing**: Check if operand.mask is None (when self.mask is not None)
5. Line 525-527: Otherwise → call handle_mask on both masks ✗ (could have one None)

When a scalar like `1.` is used in arithmetic, it gets wrapped as an NDData object with `mask=None`. Then when the `handle_mask` callable is invoked, it tries to execute `np.bitwise_or(mask_array, None)`, which raises a TypeError.

## Solution
Added an additional check before calling the `handle_mask` function:

```python
elif operand.mask is None:
    # Only self has a mask, return a copy
    return deepcopy(self.mask)
```

This check is inserted at line 525-527 (before the final `else` clause), ensuring that when only `self` has a mask, we return a copy of that mask instead of trying to call `handle_mask` with a None value.

## Files Modified

### 1. `astropy/nddata/mixins/ndarithmetic.py`
- **Lines 525-527**: Added check for `operand.mask is None`
- This ensures that when only one operand has a mask, it's copied to the result

### 2. `astropy/nddata/mixins/tests/test_ndarithmetic.py`
- **Lines 1315-1353**: Added comprehensive regression test `test_arithmetics_mask_propagation_with_bitwise_or()`
- Tests all combinations of masked/unmasked operands with `handle_mask=np.bitwise_or`
- Verifies behavior for multiply, add, subtract, and divide operations

### 3. `docs/changes/nddata/XXXXX.bugfix.rst`
- Added changelog entry describing the bugfix

## Testing
The new test `test_arithmetics_mask_propagation_with_bitwise_or()` covers:
1. ✓ No mask × constant (no mask)
2. ✓ No mask × no mask
3. ✓ Mask × constant (no mask) - **Previously failing**
4. ✓ Mask × mask
5. ✓ Mask × no mask - **Previously failing**
6. ✓ No mask × mask

All test cases now pass with integer masks and `handle_mask=np.bitwise_or`.

## Backward Compatibility
This fix restores the v5.2 behavior and does not introduce any breaking changes. The fix only affects the case where:
- One operand has a mask and the other doesn't
- A callable `handle_mask` function is used

In this case, the mask from the operand that has one is now correctly copied to the result, which is the expected behavior.

## Example Usage
After the fix, the following code works correctly:

```python
import numpy as np
from astropy.nddata import NDDataRef

array = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
mask = np.array([[0, 1, 64], [8, 0, 1], [2, 1, 0]])

nref_nomask = NDDataRef(array)
nref_mask = NDDataRef(array, mask=mask)

# This now works (was failing in v5.3)
result = nref_mask.multiply(1., handle_mask=np.bitwise_or)
print(result.mask)  # Returns: [[0, 1, 64], [8, 0, 1], [2, 1, 0]]

# This also works
result = nref_mask.multiply(nref_nomask, handle_mask=np.bitwise_or)
print(result.mask)  # Returns: [[0, 1, 64], [8, 0, 1], [2, 1, 0]]
```
