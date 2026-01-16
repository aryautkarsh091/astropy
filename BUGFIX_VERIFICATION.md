# Bug Fix Verification: UnrecognizedUnit == None raises TypeError

## Issue Description
When comparing an `UnrecognizedUnit` with `None`, a `TypeError` was raised instead of returning `False`.

## Root Cause
The `UnrecognizedUnit.__eq__` method (line 1712-1714 in core.py) was calling:
```python
other = Unit(other, parse_strict='silent')
```
without catching exceptions. When `other` is `None`, the `Unit.__call__` method raises:
```python
TypeError: None is not a valid Unit
```

## Fix Applied

### 1. Modified `UnrecognizedUnit.__eq__` method
**File:** `astropy/units/core.py` (lines 1712-1717)

**Before:**
```python
def __eq__(self, other):
    other = Unit(other, parse_strict='silent')
    return isinstance(other, UnrecognizedUnit) and self.name == other.name
```

**After:**
```python
def __eq__(self, other):
    try:
        other = Unit(other, parse_strict='silent')
    except (ValueError, UnitsError, TypeError):
        return False
    return isinstance(other, UnrecognizedUnit) and self.name == other.name
```

This matches the pattern used in `UnitBase.__eq__` (lines 724-731).

### 2. Added Test Case
**File:** `astropy/units/tests/test_units.py` (lines 188-191)

Added test to `test_unknown_unit3()` function:
```python
# Ensure that equality comparisons with `None` work, and don't
# raise exceptions. Similar to test for regular units.
assert not (unit == None)  # nopep8
assert unit != None  # nopep8
```

## Expected Behavior After Fix

### Before Fix:
```python
>>> x = u.Unit('asdf', parse_strict='silent')
>>> x == None
TypeError: None is not a valid Unit
```

### After Fix:
```python
>>> x = u.Unit('asdf', parse_strict='silent')
>>> x == None
False
>>> x != None
True
```

## Consistency with Existing Code

1. **Pattern Match:** The fix follows the exact same pattern as `UnitBase.__eq__` (lines 724-731)
2. **Exception Handling:** Catches the same exceptions: `(ValueError, UnitsError, TypeError)`
3. **Test Consistency:** Test follows the same pattern as the existing test for regular units (lines 727-731)

## Test Coverage

The added test verifies:
1. `UnrecognizedUnit == None` returns `False` (does not raise TypeError)
2. `UnrecognizedUnit != None` returns `True` (works correctly via `__ne__`)

## Related Issue
This fix addresses issue #3108 for `UnrecognizedUnit`, similar to how it was fixed for regular units.
