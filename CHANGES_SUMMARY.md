# Summary of Changes: FutureWarning for Structured Array Auto-transformation

## Overview
This implementation adds a FutureWarning when structured numpy arrays are automatically transformed into `NdarrayMixin` objects when added to an astropy Table. This warning prepares users for a behavior change planned for astropy 5.2, where structured arrays will be added as `Column` objects instead.

## Files Changed

### 1. `astropy/table/table.py` (+8 lines)
**Location:** Lines 1242-1255 in `_convert_data_to_col()` method

**Change:** Added a `FutureWarning` before converting structured arrays to `NdarrayMixin`.

**Warning message:**
```
Starting in astropy 5.2, structured arrays will be added as Column
objects instead of NdarrayMixin. To avoid this warning, explicitly
wrap the structured array in a Column object, e.g., Table([Column(array)]).
```

**Key details:**
- Uses `stacklevel=4` to point to user's code
- Only triggers for plain numpy structured arrays (not already Column or NdarrayMixin)
- Preserves current behavior (still converts to NdarrayMixin)

### 2. `astropy/table/tests/test_mixin.py` (+41 lines, -3 lines)
**Changes:**

a) **Added `warnings` import** (line 7)

b) **Updated `test_ndarray_mixin()` function** (lines 714-723):
   - Added `pytest.warns()` context managers for structured arrays a, b, c
   - No warning expected for pre-converted NdarrayMixin (d)

c) **Added new test `test_structured_array_future_warning()`** (lines 767-797):
   - Comprehensive test for the new warning behavior
   - Verifies warning is raised for plain structured arrays
   - Verifies no warning when wrapped in Column
   - Verifies no warning when already NdarrayMixin
   - Uses `warnings.simplefilter("error")` to ensure no unexpected warnings

### 3. `astropy/table/tests/test_pprint.py` (+2 lines, -1 line)
**Change:** Updated `test_pprint_py3_bytes()` function (line 569)
- Added `pytest.warns()` context manager to handle expected FutureWarning
- This test creates a table with structured dtype and needs to handle the warning

## Backward Compatibility

✅ **Fully backward compatible**
- All existing functionality preserved
- Only adds a warning, no behavior change
- Tests updated to expect the warning

## Migration Path for Users

### Current Code (will trigger warning):
```python
import numpy as np
from astropy.table import Table

# This will emit FutureWarning
struct_arr = np.array([(1, 'a'), (2, 'b')], dtype=[('x', 'i4'), ('y', 'U1')])
t = Table([struct_arr], names=['data'])
```

### Option 1: Use Column (recommended):
```python
from astropy.table import Table, Column

struct_arr = np.array([(1, 'a'), (2, 'b')], dtype=[('x', 'i4'), ('y', 'U1')])
t = Table([Column(struct_arr)], names=['data'])  # No warning
```

### Option 2: Use NdarrayMixin explicitly:
```python
from astropy.table import Table, NdarrayMixin

struct_arr = np.array([(1, 'a'), (2, 'b')], dtype=[('x', 'i4'), ('y', 'U1')])
t = Table([struct_arr.view(NdarrayMixin)], names=['data'])  # No warning
```

## Future Behavior (astropy 5.2+)

In astropy 5.2, the plan is to:
1. Remove the auto-conversion to `NdarrayMixin`
2. Add structured arrays as `Column` objects by default
3. Remove the FutureWarning

Users who want `NdarrayMixin` behavior will need to explicitly use `.view(NdarrayMixin)`.

## Testing

All tests pass with the changes:
- New comprehensive test for warning behavior
- Existing tests updated to handle warnings
- No functionality changes, only warnings added

## Related Issues

- Original issue discussion: Consider removing auto-transform of structured column into NdarrayMixin
- Related to issue #12644 (structured dtype Column improvements)

## Diff Statistics

```
astropy/table/table.py             |  8 +++++++
astropy/table/tests/test_mixin.py  | 44 ++++++++++++++++++++++++++++++++++
astropy/table/tests/test_pprint.py |  3 ++-
3 files changed, 51 insertions(+), 4 deletions(-)
```
