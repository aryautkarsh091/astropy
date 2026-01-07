# Fix Summary: Quantity.__array_ufunc__() Duck Array Compatibility

## Issue
`Quantity.__array_ufunc__()` was raising `ValueError` instead of returning `NotImplemented` when encountering incompatible inputs (like duck arrays with different but equivalent units). This prevented the NumPy array protocol from working correctly and blocked reflected operators from being called.

## Root Cause
When converting inputs in `__array_ufunc__()`, the converter functions internally call `_condition_arg()` which validates that inputs can be converted to numeric arrays. When `_condition_arg()` encountered a duck array type, it raised `ValueError` which propagated up and prevented `NotImplemented` from being returned.

## Solution
Added exception handling in `Quantity.__array_ufunc__()` to catch `ValueError` and `TypeError` during input conversion and return `NotImplemented` instead. This allows the NumPy protocol to try reflected operators on the other operand.

## Files Modified

### 1. astropy/units/quantity.py
- Lines 666-678: Added try-except block around converter application
- Catches `ValueError` and `TypeError` from `_condition_arg()` failures
- Returns `NotImplemented` to enable operator reflection

### 2. astropy/units/tests/test_quantity.py
- Lines 1729-1816: Added `TestQuantityDuckArrayCompatibility` test class
- Tests verify duck array operations work with same and different units
- Tests verify incompatible types still return `NotImplemented`

## Test Coverage
The new test class includes:
1. `test_quantity_duck_array_same_unit`: DuckArray + Quantity with same units
2. `test_quantity_duck_array_reflected_same_unit`: Quantity + DuckArray with same units
3. `test_quantity_duck_array_reflected_different_unit`: Quantity + DuckArray with different but equivalent units (KEY TEST)
4. `test_quantity_duck_array_multiply`: Multiplication between Quantity and DuckArray
5. `test_incompatible_duck_type`: Truly incompatible types still return NotImplemented

## Example
Before the fix:
```python
duck = DuckArray(1 * u.mm)
result = (1 * u.m) + duck  # Raised ValueError
```

After the fix:
```python
duck = DuckArray(1 * u.mm)
result = (1 * u.m) + duck  # Returns NotImplemented, allows duck.__radd__() to handle it
# Result is a DuckArray with properly converted units
```

## Compliance
This fix aligns with:
- NumPy's `__array_ufunc__` protocol specification
- Python's operator reflection protocol
- The principle that `NotImplemented` should be returned when an operation cannot be handled

## Impact
- **Positive**: Enables duck array types to properly interoperate with Quantity
- **No Breaking Changes**: Existing Quantity operations are unaffected
- **Better Compliance**: Follows NumPy array protocol correctly
