# Implementation Summary: FutureWarning for Structured Array Auto-transformation

## Overview
This implementation adds a `FutureWarning` when structured numpy arrays are automatically converted to `NdarrayMixin` when added to a Table. This is the first step towards changing the behavior in version 5.2, where structured arrays will be stored as regular `Column` objects instead.

## Changes Made

### 1. Core Implementation (astropy/table/table.py)
**Location**: Line 1246-1253 in `_convert_data_to_col` method

**Change**: Added a `FutureWarning` before converting structured arrays to `NdarrayMixin`:

```python
warnings.warn(
    "Structured numpy arrays are automatically converted to NdarrayMixin. "
    "In the future (v5.2 and later), they will be stored as a Column. "
    "To avoid this warning, explicitly wrap the array in a Column: "
    "Column(array, name=name).",
    FutureWarning,
    stacklevel=4
)
```

**Details**:
- The warning is triggered when:
  - Data is not already a `Column`
  - Data is not already a mixin
  - Data is a `np.ndarray` with structured dtype (`len(data.dtype) > 1`)
- Uses Python's built-in `FutureWarning` class (standard for deprecation warnings)
- `stacklevel=4` ensures the warning points to user code, not internal table code

### 2. Test Updates (astropy/table/tests/test_mixin.py)

#### A. Updated `test_ndarray_mixin()` function (Lines 716-723)
Modified the test to expect `FutureWarning` when adding structured arrays:

```python
# Expect FutureWarning for structured arrays a, b, c
with pytest.warns(FutureWarning, match="Structured numpy arrays are automatically converted"):
    t = Table([a], names=['a'])
with pytest.warns(FutureWarning, match="Structured numpy arrays are automatically converted"):
    t['b'] = b
with pytest.warns(FutureWarning, match="Structured numpy arrays are automatically converted"):
    t['c'] = c
# d is already an NdarrayMixin, so no warning expected
t['d'] = d
```

**Details**:
- Three separate warning contexts for arrays `a`, `b`, and `c`
- Array `d` is already an `NdarrayMixin` (explicitly created), so it doesn't trigger the warning
- Each warning context validates that the correct warning message is emitted

#### B. Added `test_ndarray_mixin_future_warning_workaround()` function (Lines 767-784)
New test to verify the recommended workaround works without triggering warnings:

```python
def test_ndarray_mixin_future_warning_workaround():
    """
    Test that wrapping a structured array in a Column avoids the FutureWarning.
    This is the recommended workaround for the deprecation.
    """
    import warnings

    # Create a structured array
    a = np.array([(1, 'a'), (2, 'b')], dtype=[('x', 'i4'), ('y', 'U1')])

    # Test that wrapping in Column avoids the warning
    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        # This should NOT raise FutureWarning
        t = Table([Column(a, name='a')])
        assert 'a' in t.colnames
        # The column should be a Column, not NdarrayMixin
        assert isinstance(t['a'], Column)
```

**Details**:
- Uses `warnings.simplefilter("error")` to ensure no warning is raised
- Validates that wrapping in `Column` produces a `Column` object, not `NdarrayMixin`
- Demonstrates the correct usage pattern for users

### 3. Changelog Entry (docs/changes/table/XXXXX.api.rst)
Added a changelog entry documenting the API change:

```rst
Adding a structured ``numpy`` array directly to a ``Table`` now emits a
``FutureWarning``. Previously, structured arrays were automatically converted
to ``NdarrayMixin``. In version 5.2 and later, they will be stored as regular
``Column`` objects instead. To avoid this warning, explicitly wrap the
structured array in a ``Column``: ``Column(array, name=name)``.
```

## When the Warning is Triggered

The warning is triggered in these scenarios:

1. **During Table initialization**:
   ```python
   a = np.array([(1, 'a')], dtype=[('x', 'i4'), ('y', 'U1')])
   t = Table([a], names=['a'])  # ⚠️ FutureWarning
   ```

2. **When adding a column**:
   ```python
   b = np.array([(1, 'a')], dtype=[('x', 'i4'), ('y', 'U1')])
   t['b'] = b  # ⚠️ FutureWarning
   ```

## When the Warning is NOT Triggered

1. **Initializing from structured array** (extracts columns):
   ```python
   data = np.array([(1, 2), (3, 4)], dtype=[('x', 'i8'), ('y', 'i4')])
   t = Table(data)  # ✅ No warning - columns are extracted
   ```

2. **Wrapping in Column**:
   ```python
   a = np.array([(1, 'a')], dtype=[('x', 'i4'), ('y', 'U1')])
   t = Table([Column(a, name='a')])  # ✅ No warning
   ```

3. **Already an NdarrayMixin**:
   ```python
   d = np.arange(8).reshape(4, 2).view(NdarrayMixin)
   t['d'] = d  # ✅ No warning
   ```

## Impact on Existing Tests

- **test_mixin.py**: Updated `test_ndarray_mixin()` to expect warnings
- **test_init_table.py**: No changes needed - these tests initialize Tables FROM structured arrays (extracting columns), not adding structured arrays AS columns
- **Other test files**: No changes needed - they don't add structured arrays as columns

## Future Work (v5.2)

To complete the deprecation in v5.2:

1. Remove the warning code
2. Remove the `NdarrayMixin` conversion:
   ```python
   # Remove these lines:
   data = data.view(NdarrayMixin)
   data_is_mixin = True
   ```
3. Let structured arrays fall through to be handled as regular `Column` objects
4. Update or remove `test_ndarray_mixin()` to reflect new behavior
5. Remove `test_ndarray_mixin_future_warning_workaround()` (no longer needed)

## References

- Issue: #[issue-number] (Consider removing auto-transform of structured column into NdarrayMixin)
- Related PR: #12644 (Added support for structured dtype columns)
- Deprecation timeline: v5.1 (warning) → v5.2 (behavior change)
