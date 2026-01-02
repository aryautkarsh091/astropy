# Summary of Changes

## Issue
NDDataRef mask propagation fails in v5.3 when one operand does not have a mask and `handle_mask=np.bitwise_or` is used.

## Files Modified

### 1. astropy/nddata/mixins/ndarithmetic.py
**Location**: Lines 525-527 in the `_arithmetic_mask` method

**Change**: Added a new conditional check to handle the case where the operand exists but has no mask.

**Before**:
```python
elif operand is None:
    return deepcopy(self.mask)
else:
    # Now lets calculate the resulting mask (operation enforces copy)
    return handle_mask(self.mask, operand.mask, **kwds)
```

**After**:
```python
elif operand is None:
    return deepcopy(self.mask)
elif operand is not None and operand.mask is None:
    # Only self has a mask, so return a copy of it
    return deepcopy(self.mask)
else:
    # Now lets calculate the resulting mask (operation enforces copy)
    return handle_mask(self.mask, operand.mask, **kwds)
```

### 2. astropy/nddata/mixins/tests/test_ndarithmetic.py
**Location**: After line 314 (after `test_arithmetics_data_masks_invalid`)

**Change**: Added a new test function `test_arithmetics_mask_propagation_with_bitwise_or` to test mask propagation with `np.bitwise_or` when one operand lacks a mask.

**Test Coverage**:
- No mask × constant (no mask) → result has no mask
- No mask × no mask → result has no mask
- Mask × constant (no mask) → result has the mask
- Mask × mask → result has combined mask
- Mask × no mask → result has the mask
- No mask × mask → result has the mask
- Tests with all arithmetic operations (add, subtract, multiply, divide)

## Verification

The fix ensures that:
1. When both operands have no mask, the result has no mask
2. When only one operand has a mask, that mask is copied to the result
3. When both operands have masks, `handle_mask` is called to combine them
4. The behavior matches v5.2 and the documented behavior

## Testing

To test the fix, run:
```bash
pytest astropy/nddata/mixins/tests/test_ndarithmetic.py::test_arithmetics_mask_propagation_with_bitwise_or -v
```

Or run the entire test suite for nddata:
```bash
pytest astropy/nddata/mixins/tests/test_ndarithmetic.py -v
```
