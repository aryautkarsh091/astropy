# Implementation Summary: Structured Array Auto-Conversion Deprecation

## Overview
This implementation adds a `FutureWarning` when structured numpy arrays are automatically converted to `NdarrayMixin` when added to an astropy `Table`. This prepares users for a future change (version 5.2) where structured arrays will be stored as `Column` objects instead.

## Issue Reference
- GitHub Issue: Consider removing auto-transform of structured column into NdarrayMixin
- Related PR: #12644 (added support for structured arrays in Column)

## Changes Made

### 1. Core Implementation (`astropy/table/table.py`)

**Location**: `_convert_data_to_col()` method, lines 1242-1252

**Change**: Added a `FutureWarning` before the automatic conversion:

```python
# Structured ndarray gets viewed as a mixin unless already a valid
# mixin class
if (not isinstance(data, Column) and not data_is_mixin
        and isinstance(data, np.ndarray) and len(data.dtype) > 1):
    warnings.warn(
        "Automatically converting a structured numpy array to NdarrayMixin is deprecated. "
        "Instead, explicitly wrap the array in a Column or NdarrayMixin object. "
        "In a future version (5.2), the structured array will be stored as a Column.",
        FutureWarning, stacklevel=4)
    data = data.view(NdarrayMixin)
    data_is_mixin = True
```

**Key Details**:
- Uses `FutureWarning` category (appropriate for API changes)
- `stacklevel=4` points the warning to user code
- Message clearly states:
  - What is being deprecated
  - What users should do instead
  - When the behavior will change (version 5.2)

### 2. Test Updates

#### Updated Existing Test (`astropy/table/tests/test_mixin.py`)

**Test**: `test_ndarray_mixin()` (lines 700-723)

**Change**: Wrapped table operations with `pytest.warns()` to expect the FutureWarning:

```python
# Add one during initialization and the next as a new column.
# These operations should raise FutureWarning for structured arrays a, b, c
with pytest.warns(FutureWarning, match="Automatically converting a structured numpy array"):
    t = Table([a], names=['a'])
with pytest.warns(FutureWarning, match="Automatically converting a structured numpy array"):
    t['b'] = b
with pytest.warns(FutureWarning, match="Automatically converting a structured numpy array"):
    t['c'] = c
# d is already an NdarrayMixin, so no warning expected
t['d'] = d
```

#### Added New Test (`astropy/table/tests/test_mixin.py`)

**Test**: `test_structured_array_future_warning()` (lines 767-796)

**Purpose**: Explicitly test the deprecation warning behavior

**Tests**:
1. Adding raw structured array triggers FutureWarning
2. Wrapping in `Column` avoids warning
3. Wrapping in `NdarrayMixin` avoids warning

### 3. Documentation (`docs/changes/table/14850.feature.rst`)

Added changelog entry describing the deprecation:

```rst
A ``FutureWarning`` is now raised when adding a structured numpy array to a
``Table`` without explicitly wrapping it in ``Column`` or ``NdarrayMixin``. In
a future release (version 5.2), structured arrays will be added as ``Column``
objects by default instead of being automatically converted to ``NdarrayMixin``.
```

## Behavior Changes

### Before This Change
```python
import numpy as np
from astropy.table import Table

# Structured array
arr = np.array([(1, 'a'), (2, 'b')], dtype=[('x', 'i4'), ('y', 'U1')])

# Silently converted to NdarrayMixin
t = Table([arr], names=['col1'])
# t['col1'] is NdarrayMixin
```

### After This Change
```python
import numpy as np
from astropy.table import Table, Column, NdarrayMixin

# Structured array
arr = np.array([(1, 'a'), (2, 'b')], dtype=[('x', 'i4'), ('y', 'U1')])

# Now raises FutureWarning
t = Table([arr], names=['col1'])
# FutureWarning: Automatically converting a structured numpy array to NdarrayMixin is deprecated...

# Recommended: Explicitly wrap in Column
t = Table([Column(arr)], names=['col1'])
# No warning, t['col1'] is Column

# Alternative: Explicitly wrap in NdarrayMixin
t = Table([arr.view(NdarrayMixin)], names=['col1'])
# No warning, t['col1'] is NdarrayMixin
```

## Design Decisions

### 1. Warning Location
The warning is placed in `_convert_data_to_col()` because:
- This is the central method for converting data to table columns
- It's called for all column addition operations (init, setitem, add_column)
- Single location ensures consistent behavior

### 2. Stacklevel Choice
`stacklevel=4` was chosen to point to user code in most common scenarios:
- `Table([structured])`: User code → `__init__` → `_init_from_list` → `_convert_data_to_col` → warning
- `t['col'] = structured`: User code → `__setitem__` → `add_column` → `_convert_data_to_col` → warning

### 3. What Triggers the Warning
The warning is triggered when:
1. Data is a numpy array (`isinstance(data, np.ndarray)`)
2. Data has a structured dtype (`len(data.dtype) > 1`)
3. Data is NOT already a Column (`not isinstance(data, Column)`)
4. Data is NOT already a mixin (`not data_is_mixin`)

### 4. What Does NOT Trigger the Warning

#### Structured arrays used as Table input (not column)
```python
# This extracts fields as separate columns - no warning
nd = np.array([(1, 2), (3, 4)], dtype=[('a', 'i8'), ('b', 'i8')])
t = Table(nd)  # No warning - creates separate 'a' and 'b' columns
```

#### Already wrapped in Column or NdarrayMixin
```python
# Explicitly wrapped - no warning
t = Table([Column(arr)])
t = Table([arr.view(NdarrayMixin)])
```

## Migration Path for Users

Users have two options when they encounter this warning:

### Option 1: Use Column (Recommended)
After PR #12644, `Column` fully supports structured arrays:
```python
from astropy.table import Table, Column
structured = np.array([(1, 'a'), (2, 'b')], dtype=[('x', 'i4'), ('y', 'U1')])
t = Table([Column(structured)], names=['col1'])
```

### Option 2: Use NdarrayMixin (Keep current behavior)
For backward compatibility:
```python
from astropy.table import Table, NdarrayMixin
structured = np.array([(1, 'a'), (2, 'b')], dtype=[('x', 'i4'), ('y', 'U1')])
t = Table([structured.view(NdarrayMixin)], names=['col1'])
```

## Future Work (Version 5.2)

In version 5.2, the code at lines 1242-1252 should be modified to:
```python
# Structured ndarray: use Column by default (changed in 5.2)
# Users can still explicitly use NdarrayMixin if needed
if (not isinstance(data, Column) and not data_is_mixin
        and isinstance(data, np.ndarray) and len(data.dtype) > 1):
    # Convert to Column instead of NdarrayMixin
    data = Column(data)
    # data_is_mixin stays False
```

## Testing

### Tests Updated
1. `test_ndarray_mixin()` - Updated to expect warnings
2. `test_structured_array_future_warning()` - New test for deprecation

### Tests Not Affected
- `test_pprint_structured()` - Uses Column explicitly
- `test_pprint_structured_with_format()` - Uses Column explicitly
- `test_init_and_ref_from_multidim_ndarray()` - Passes structured array to Table(), not as column
- Tests in `test_groups.py` and `test_operations.py` - Use NdarrayMixin explicitly

## Validation

A validation script (`validate_changes.py`) was created to verify:
- ✓ Warning added in correct location
- ✓ Warning message is appropriate
- ✓ Tests updated to handle warning
- ✓ New test added
- ✓ Changelog entry created

All validation checks pass successfully.
