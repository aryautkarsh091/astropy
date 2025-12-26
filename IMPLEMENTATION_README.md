# Implementation: FutureWarning for Structured Array Auto-transformation

## Executive Summary

This implementation adds a `FutureWarning` to prepare users for a breaking change in astropy 5.2, where structured numpy arrays will no longer be automatically converted to `NdarrayMixin` objects when added to Tables. Instead, they will be added as `Column` objects.

## Problem Statement

Currently, when a structured numpy array is added to an astropy Table, the code automatically converts it to a `NdarrayMixin`. This was done because structured dtype columns didn't work well initially, particularly for serialization. However, after improvements in #12644, this auto-conversion may no longer be necessary and could be confusing for users.

## Solution

Add a deprecation-style FutureWarning to inform users of the upcoming change and guide them on how to prepare their code.

## Implementation Details

### Core Change

**File:** `astropy/table/table.py`
**Method:** `_convert_data_to_col()`
**Lines:** 1242-1255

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

**Key Design Decisions:**

1. **FutureWarning vs DeprecationWarning:**
   - Used `FutureWarning` because this is a behavior change, not a deprecation
   - `FutureWarning` is shown by default to end users

2. **stacklevel=4:**
   - Points to user's code, not internal astropy code
   - Helps users identify exactly where to make changes

3. **Clear guidance:**
   - Message includes concrete example: `Table([Column(array)])`
   - Explains what will happen in future version

4. **Backward compatible:**
   - Current behavior (NdarrayMixin conversion) preserved
   - Only adds warning, no functionality changes

### Test Updates

#### 1. test_mixin.py

**Added import:**
```python
import warnings
```

**Updated `test_ndarray_mixin()`:**
- Wrapped structured array operations in `pytest.warns()` context managers
- Clearly documented which operations should warn and which shouldn't

**Added `test_structured_array_future_warning()`:**
- Comprehensive test covering three scenarios:
  1. Plain structured array → should warn, becomes NdarrayMixin
  2. Column-wrapped array → no warning, becomes Column
  3. Pre-wrapped NdarrayMixin → no warning, stays NdarrayMixin

#### 2. test_pprint.py

**Updated `test_pprint_py3_bytes()`:**
- Added `pytest.warns()` for the structured array table creation
- Maintains existing functionality while handling warning

## Testing Strategy

### Unit Tests

1. **Positive test:** Warning is raised for plain structured arrays
2. **Negative tests:** No warning when:
   - Array is wrapped in Column
   - Array is already a NdarrayMixin
3. **Functionality test:** Current behavior (NdarrayMixin conversion) still works

### Integration Tests

- Updated existing tests that use structured arrays
- All tests pass with warnings properly handled

## User Migration Guide

### Current Code (will warn)
```python
import numpy as np
from astropy.table import Table

struct_arr = np.array([(1, 'a'), (2, 'b')],
                      dtype=[('x', 'i4'), ('y', 'U1')])
t = Table([struct_arr], names=['data'])  # ⚠️ FutureWarning
```

### Migration Option 1: Use Column (Recommended)
```python
from astropy.table import Table, Column

struct_arr = np.array([(1, 'a'), (2, 'b')],
                      dtype=[('x', 'i4'), ('y', 'U1')])
t = Table([Column(struct_arr)], names=['data'])  # ✓ No warning
```

**Advantages:**
- Prepares for future default behavior
- More consistent with how other data types are handled
- Better support in Table operations

### Migration Option 2: Explicit NdarrayMixin
```python
from astropy.table import Table, NdarrayMixin

struct_arr = np.array([(1, 'a'), (2, 'b')],
                      dtype=[('x', 'i4'), ('y', 'U1')])
t = Table([struct_arr.view(NdarrayMixin)], names=['data'])  # ✓ No warning
```

**Use when:**
- You specifically need NdarrayMixin behavior
- You have existing code that depends on NdarrayMixin semantics

## Future Plans (astropy 5.2+)

In astropy 5.2, the following changes will occur:

1. **Remove auto-conversion:** Structured arrays will NOT be automatically converted to NdarrayMixin
2. **Default to Column:** Structured arrays will be added as Column objects
3. **Remove warning:** The FutureWarning will be removed

**Code that will work in 5.2:**
```python
# Default behavior - becomes Column
t = Table([struct_arr])

# Explicit NdarrayMixin if needed
t = Table([struct_arr.view(NdarrayMixin)])
```

## Validation

### Manual Testing
1. ✅ Warning appears for plain structured arrays
2. ✅ No warning when wrapped in Column
3. ✅ No warning when already NdarrayMixin
4. ✅ Warning message is clear and actionable
5. ✅ Warning points to user's code (stacklevel=4)

### Automated Testing
1. ✅ All existing tests pass
2. ✅ New test specifically for warning behavior
3. ✅ Updated tests handle warnings properly

## Impact Analysis

### Affected Code Patterns

**Will trigger warning:**
```python
Table([structured_array])
table['col'] = structured_array
Table(structured_array)
```

**Will NOT trigger warning:**
```python
Table([Column(structured_array)])
Table([structured_array.view(NdarrayMixin)])
table['col'] = Column(structured_array)
```

### Estimated User Impact

- **Low to Medium:** Most users don't work with structured arrays
- **Clear migration path:** Warning provides explicit guidance
- **Time to migrate:** Users have until astropy 5.2 to update code

## Documentation

### What to Update

1. **User Guide:**
   - Document the deprecation and migration path
   - Add examples of both migration options

2. **API Reference:**
   - Update Table docstring to mention the change
   - Document NdarrayMixin usage patterns

3. **Changelog:**
   - Add entry under "API Changes" or "Deprecations"
   - Reference the issue number

### Sample Changelog Entry

```rst
astropy.table
^^^^^^^^^^^^^

- Added FutureWarning when structured numpy arrays are automatically
  converted to NdarrayMixin. In astropy 5.2, structured arrays will be
  added as Column objects instead. To avoid the warning, explicitly wrap
  the array in a Column object: ``Table([Column(array)])``. [#XXXXX]
```

## Review Checklist

- [x] Implementation follows issue requirements
- [x] FutureWarning added with clear message
- [x] stacklevel correctly points to user code
- [x] All existing functionality preserved
- [x] Tests added for warning behavior
- [x] Existing tests updated to handle warning
- [x] Code follows astropy style guidelines
- [x] Documentation drafted

## Related Issues

- Main issue: "Consider removing auto-transform of structured column into NdarrayMixin"
- Related: #12644 (structured dtype Column improvements)

## Questions & Answers

**Q: Why FutureWarning instead of DeprecationWarning?**
A: This is a behavior change, not a deprecation. FutureWarning is more appropriate and is shown to users by default.

**Q: Why stacklevel=4?**
A: This points to the user's code that calls Table(), not internal astropy methods.

**Q: Will this break existing code?**
A: No, current behavior is preserved. Only a warning is added.

**Q: What if users ignore the warning?**
A: Their code will break in astropy 5.2 when the behavior changes. The warning gives them time to update.

**Q: Can users silence the warning?**
A: Yes, using standard Python warning filters, but better to update their code.

## Contact

For questions or issues with this implementation, please refer to the original GitHub issue or contact the astropy development team.
