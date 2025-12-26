# Implementation Summary: FutureWarning for Structured Array Auto-transformation

## Issue
GitHub Issue: Consider removing auto-transform of structured column into NdarrayMixin

## Background
Currently, when a structured numpy array is added to a Table, it gets automatically transformed into a `NdarrayMixin` by the code in `astropy/table/table.py`. This behavior was originally introduced because structured dtype columns didn't work well, particularly for serialization. However, after issue #12644, this may no longer be necessary or desirable.

## Changes Made

### 1. Core Change: Added FutureWarning in `astropy/table/table.py`

**Location:** `astropy/table/table.py`, lines 1242-1255

**Before:**
```python
# Structured ndarray gets viewed as a mixin unless already a valid
# mixin class
if (not isinstance(data, Column) and not data_is_mixin
        and isinstance(data, np.ndarray) and len(data.dtype) > 1):
    data = data.view(NdarrayMixin)
    data_is_mixin = True
```

**After:**
```python
# Structured ndarray gets viewed as a mixin unless already a valid
# mixin class
if (not isinstance(data, Column) and not data_is_mixin
        and isinstance(data, np.ndarray) and len(data.dtype) > 1):
    warnings.warn(
        "Starting in astropy 5.2, structured arrays will be added as Column "
        "objects instead of NdarrayMixin. To avoid this warning, explicitly "
        "wrap the structured array in a Column object, e.g., "
        "Table([Column(array)]).",
        FutureWarning,
        stacklevel=4
    )
    data = data.view(NdarrayMixin)
    data_is_mixin = True
```

### 2. Test Updates

#### Updated `astropy/table/tests/test_mixin.py`

1. **Updated `test_ndarray_mixin()` function** (lines 700-723):
   - Added `pytest.warns()` context managers for structured arrays a, b, and c
   - d is already a `NdarrayMixin`, so no warning expected

2. **Added new test `test_structured_array_future_warning()` function** (lines 767-796):
   - Tests that FutureWarning is raised when adding structured array directly
   - Verifies current behavior (still added as NdarrayMixin)
   - Tests that wrapping in Column does NOT raise warning
   - Tests that already-wrapped NdarrayMixin does NOT raise warning
   - Added `warnings` import at the top of the file (line 7)

#### Updated `astropy/table/tests/test_pprint.py`

**Updated `test_pprint_py3_bytes()` function** (line 569):
- Added `pytest.warns()` context manager to handle the expected FutureWarning

### 3. Behavior

#### Current Behavior (with warning):
- When a structured numpy array is added to a Table, it:
  1. Emits a FutureWarning
  2. Converts the array to NdarrayMixin (existing behavior preserved)

#### How to Avoid the Warning:
1. **Wrap in Column:** `Table([Column(struct_array)])`
2. **Explicitly use NdarrayMixin:** `Table([struct_array.view(NdarrayMixin)])`

#### Future Behavior (planned for astropy 5.2):
- Structured arrays will be added as Column objects directly
- No automatic conversion to NdarrayMixin

## Testing

The implementation includes comprehensive tests:
1. Verification that FutureWarning is raised for plain structured arrays
2. Verification that wrapping in Column prevents the warning
3. Verification that existing NdarrayMixin usage continues to work
4. Updated existing tests to handle the new warning

## Migration Path

Users who want to prepare for the future behavior can:
1. Wrap structured arrays in `Column` objects explicitly
2. Keep existing `NdarrayMixin` views if that behavior is specifically desired

## Files Modified

1. `astropy/table/table.py` - Core warning implementation
2. `astropy/table/tests/test_mixin.py` - Test updates and new test
3. `astropy/table/tests/test_pprint.py` - Test update

## Notes

- The warning uses `stacklevel=4` to point to the user's code, not internal astropy code
- The implementation is backward compatible - all existing functionality still works
- The warning provides clear guidance on how to avoid it
