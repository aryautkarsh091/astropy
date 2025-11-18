# Fix Verification for NDDataRef Mask Propagation Bug

## Summary of Changes

This fix resolves a bug in astropy v5.3 where `NDDataRef` mask propagation fails when one operand does not have a mask and `handle_mask` is set to a callable like `np.bitwise_or`.

## Files Modified

### 1. astropy/nddata/mixins/ndarithmetic.py
**Line 525-527**: Added check for `operand.mask is None`

```python
elif operand.mask is None:
    # Only self has a mask, so return a copy of it
    return deepcopy(self.mask)
```

This prevents the code from attempting to call `handle_mask(self.mask, None)` which would cause a TypeError with functions like `np.bitwise_or`.

### 2. astropy/nddata/mixins/tests/test_ndarithmetic.py
**Line 1229-1263**: Added comprehensive test function `test_arithmetics_handle_mask_with_None_operand()`

This test verifies that all arithmetic operations work correctly with `handle_mask=np.bitwise_or` when one operand has a mask and the other doesn't.

### 3. docs/changes/nddata/XXXX.bugfix.rst
Added changelog entry documenting the bug fix.

## Logic Flow After Fix

The `_arithmetic_mask` method now handles all possible scenarios:

1. **Both masks None** → Return None
2. **self.mask None, operand.mask not None** → Return copy of operand.mask
3. **operand is None** (collapse operation) → Return copy of self.mask
4. **self.mask not None, operand.mask None** (THE FIX) → Return copy of self.mask
5. **Both masks not None** → Call handle_mask(self.mask, operand.mask)
6. **handle_mask is None** → Return None

## Test Coverage

The new test covers:
- All arithmetic operations: multiply, add, subtract, divide
- All combinations: mask × constant, mask × no mask, no mask × mask
- Uses `np.bitwise_or` which was the failing case
- Uses integer masks (not boolean) which is the typical use case for bitwise operations

## Expected Behavior

After this fix:
- Operations that previously raised `TypeError: unsupported operand type(s) for |: 'int' and 'NoneType'` now succeed
- The mask from the operand that has one is correctly propagated to the result
- This matches the documented behavior: "If only one mask was present this mask is returned."
- This restores the behavior from v5.2 where this issue did not occur

## Verification

To verify the fix works, the following operations should now succeed without errors:

```python
import numpy as np
from astropy.nddata import NDDataRef

array = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
mask = np.array([[0, 1, 64], [8, 0, 1], [2, 1, 0]])

nref_nomask = NDDataRef(array)
nref_mask = NDDataRef(array, mask=mask)

# All of these should work without TypeError
result1 = nref_mask.multiply(1., handle_mask=np.bitwise_or)
result2 = nref_mask.multiply(nref_nomask, handle_mask=np.bitwise_or)
result3 = nref_nomask.multiply(nref_mask, handle_mask=np.bitwise_or)
```

All results should have the mask properly propagated.
