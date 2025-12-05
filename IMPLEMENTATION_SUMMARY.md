# Implementation Summary: FutureWarning for Structured Array Auto-Conversion

## Overview
This implementation adds a `FutureWarning` when structured numpy arrays are automatically converted to `NdarrayMixin` objects when added to a `Table`. This is the first step in a two-phase deprecation process to change the default behavior in version 5.2.

## Changes Made

### 1. Core Implementation (astropy/table/table.py)
**Location**: Lines 1246-1253

Added a `FutureWarning` in the `_convert_data_to_col` method when a structured numpy array is detected. The warning:
- Informs users about the upcoming behavior change
- Suggests wrapping structured arrays in `Column` objects
- Uses `stacklevel=4` to point to user code

**Code Change**:
```python
if (not isinstance(data, Column) and not data_is_mixin
        and isinstance(data, np.ndarray) and len(data.dtype) > 1):
    warnings.warn(
        "Automatic conversion of structured numpy arrays to NdarrayMixin is "
        "deprecated. In the future, structured arrays will be added as Column "
        "objects. To avoid this warning, explicitly wrap the structured array "
        "in a Column: Column(array, name=name).",
        FutureWarning,
        stacklevel=4
    )
    data = data.view(NdarrayMixin)
    data_is_mixin = True
```

### 2. Test Updates (astropy/table/tests/test_mixin.py)
**Location**: Lines 715-723

Updated the `test_ndarray_mixin` test to expect the `FutureWarning` using `pytest.warns`:
- Wrapped table initialization and column assignment in `pytest.warns` contexts
- Only structured arrays (a, b, c) trigger the warning
- Already-converted `NdarrayMixin` objects (d) do not trigger the warning

**Code Changes**:
```python
# These should all trigger FutureWarning for structured arrays (a, b, c)
with pytest.warns(FutureWarning, match="Automatic conversion of structured numpy arrays"):
    t = Table([a], names=['a'])
with pytest.warns(FutureWarning, match="Automatic conversion of structured numpy arrays"):
    t['b'] = b
with pytest.warns(FutureWarning, match="Automatic conversion of structured numpy arrays"):
    t['c'] = c
# d is already an NdarrayMixin, so no warning expected
t['d'] = d
```

### 3. Documentation (CHANGES.rst)
**Location**: Lines 1-13

Added a new "Version 5.1 (unreleased)" section documenting the API change:
- Categorized under "API Changes" > "astropy.table"
- Explains the warning and the future behavior change
- References version 5.2 for the actual behavior change

## Technical Details

### Detection Logic
The condition `len(data.dtype) > 1` correctly identifies structured arrays:
- Structured arrays: `len(dtype) > 1` (multiple fields)
- Regular arrays (including 2D): `len(dtype) == 0` (no fields)
- This works for both named and unnamed field structured arrays

### Call Stack and stacklevel
The `stacklevel=4` parameter ensures the warning points to user code:

**For `t['b'] = b`**:
1. User code (level 4) ← Warning appears here
2. `__setitem__` (level 3)
3. `add_column` (level 2)
4. `_convert_data_to_col` (level 1)
5. `warnings.warn()` (level 0)

**For `Table([a])`**:
1. User code (level 4) ← Warning appears here
2. `__init__` (level 3)
3. `_init_from_list` (level 2)
4. `_convert_data_to_col` (level 1)
5. `warnings.warn()` (level 0)

### Tests Not Affected
Other tests that use structured arrays were analyzed and found to NOT trigger the warning:
- `test_init_and_ref_from_multidim_ndarray`: Passes structured array to `Table()`, which uses `_init_from_ndarray` to extract individual fields (which are regular arrays)
- `test_pprint_structured*`: Already wrap structured arrays in `Column` objects
- No other tests directly add unwrapped structured arrays to tables

## Deprecation Timeline
- **Version 5.1** (this implementation): Add FutureWarning
- **Version 5.2** (future): Remove auto-conversion, structured arrays become Column objects by default

## Testing
The implementation was validated by:
1. Analyzing the structured array detection logic with various array types
2. Tracing the call stack to verify correct stacklevel
3. Updating the primary test that uses this functionality
4. Confirming other tests are unaffected

## References
- Issue: "Consider removing auto-transform of structured column into NdarrayMixin"
- Related PR: #12644 (original rational for NdarrayMixin)
