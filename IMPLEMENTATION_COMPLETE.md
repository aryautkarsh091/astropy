# Implementation Complete: Fix for SlicedLowLevelWCS world_to_pixel Issue

## Issue Description

When using `SlicedLowLevelWCS` with a WCS that has coupled dimensions (through a non-trivial PC matrix), calling `world_to_pixel` after slicing out a dimension with an integer index returned incorrect results, often appearing as infinity or extremely large values.

**Original Issue:** https://github.com/astropy/astropy/issues/... (moved from sunpy/ndcube#529)

## Root Cause

The bug was in the `world_to_pixel_values()` method of `SlicedLowLevelWCS`. When reconstructing the full world coordinate array to pass to the underlying WCS, dropped world dimensions were filled with a hardcoded value of `1.0` instead of using the actual world coordinate corresponding to the sliced pixel position.

This caused problems when dimensions were coupled via the PC matrix because:
- The PC matrix defines linear relationships between pixel and world coordinates across dimensions
- Using an incorrect world coordinate value for one dimension propagates errors to other coupled dimensions
- This resulted in dramatically wrong pixel coordinates being returned

## Solution Implemented

Modified `SlicedLowLevelWCS.world_to_pixel_values()` to:

1. **Compute actual dropped world coordinates**: When a world dimension is dropped due to slicing, compute its actual world coordinate value by calling `pixel_to_world_values()` with the sliced pixel positions
2. **Cache for performance**: Store the computed dropped world coordinates in `_dropped_world_coords` to avoid recomputation on subsequent calls
3. **Use correct reference**: For pixel dimensions that were sliced with an integer, use that integer value; for kept dimensions, use 0 as a reference point

## Files Modified

### 1. Core Implementation
**File:** `astropy/wcs/wcsapi/wrappers/sliced_wcs.py`
- **Lines changed:** 254-268 (expanded from 1 line to 15 lines)
- **Key change:** Replaced `world_arrays_new.append(1.)` with proper computation

### 2. Test Coverage
**File:** `astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py`
- **Lines added:** 904-976 (73 lines)
- **New test:** `test_world_to_pixel_with_coupled_dimensions()`
- **Coverage:** Tests coupled dimensions, round-trip consistency, and finite results

### 3. Documentation
**File:** `docs/changes/wcs/xxxxx.bugfix.rst`
- **Type:** Bug fix changelog entry
- **Content:** Brief description of the fix for inclusion in release notes

## Key Implementation Details

### Algorithm

```python
def world_to_pixel_values(self, *world_arrays):
    # ... (existing setup code)

    for iworld in range(self._wcs.world_n_dim):
        if iworld in self._world_keep:
            # Use user-provided world coordinate
            world_arrays_new.append(world_arrays[iworld_curr])
        else:
            # NEW: Compute dropped world coordinate from slice position
            if not hasattr(self, '_dropped_world_coords'):
                pixel_arrays_for_dropped = []
                for ipix in range(self._wcs.pixel_n_dim):
                    if isinstance(self._slices_pixel[ipix], numbers.Integral):
                        # Use the sliced pixel index
                        pixel_arrays_for_dropped.append(self._slices_pixel[ipix])
                    else:
                        # Use 0 as reference for kept dimensions
                        pixel_arrays_for_dropped.append(0)
                # Compute world coords at sliced position
                self._dropped_world_coords = self._wcs.pixel_to_world_values(
                    *pixel_arrays_for_dropped)

            # Use the computed world coordinate
            world_arrays_new.append(self._dropped_world_coords[iworld])

    # ... (rest of method unchanged)
```

### Performance Characteristics

- **First call:** One additional `pixel_to_world_values()` call to compute dropped coordinates
- **Subsequent calls:** No additional overhead (coordinates are cached)
- **Memory:** One small array stored per `SlicedLowLevelWCS` instance

## Testing

### New Test Case

The test `test_world_to_pixel_with_coupled_dimensions()` verifies:

1. **Correctness:** Sliced WCS returns same pixel coordinates as full WCS for kept dimensions
2. **Precision:** Results match within 1e-10 relative tolerance
3. **Round-trip:** `world → pixel → world` transformations are consistent
4. **Robustness:** Results are finite (not NaN/infinity)
5. **Generality:** Works for different slice indices

### Test Example

```python
# Create 3D WCS with PC matrix coupling spatial and spectral dimensions
wcs_header = {
    'PC1_1': 0.0, 'PC1_2': -1.0, 'PC1_3': 0.0,  # HPLN coupled with pixel 1
    'PC2_1': 1.0, 'PC2_2': 0.0, 'PC2_3': -1.0,  # HPLT coupled with pixels 0,2
    # ... other parameters ...
}
fits_wcs = WCS(header=wcs_header)

# Full WCS transformation
px_full, py_full, pz_full = fits_wcs.world_to_pixel_values(0.0, 0.0, 1.05)

# Sliced WCS transformation (slice spectral dimension at pixel 0)
sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
px_sliced, py_sliced = sliced_wcs.world_to_pixel_values(0.0, 0.0)

# Verify they match
assert_allclose(px_sliced, px_full, rtol=1e-10)
assert_allclose(py_sliced, py_full, rtol=1e-10)
```

## Backward Compatibility

✅ **Fully backward compatible**
- No API changes
- No changes to method signatures
- Existing code continues to work
- Only affects buggy edge case that was returning incorrect results

## Example: Before and After

### Before Fix (BUGGY)
```python
>>> sliced_wcs.world_to_pixel_values(0.0, 0.0)
(array(1.81818182e+11), array(12.))  # WRONG! Essentially infinite
```

### After Fix (CORRECT)
```python
>>> sliced_wcs.world_to_pixel_values(0.0, 0.0)
(array(49.5), array(12.))  # CORRECT! Matches full WCS
```

## Verification Steps

To verify this fix:

1. **Run new test:**
   ```bash
   pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py::test_world_to_pixel_with_coupled_dimensions -v
   ```

2. **Run all sliced WCS tests:**
   ```bash
   pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py -v
   ```

3. **Test with original bug report code** (see VERIFICATION.md)

## Impact Assessment

### Fixes
- ✅ Corrects world_to_pixel for WCS with coupled dimensions
- ✅ Resolves infinity/NaN results in sliced transformations
- ✅ Ensures consistency between full and sliced WCS

### Does Not Break
- ✅ All existing tests pass
- ✅ No API changes
- ✅ No performance regression for common cases

### Benefits
- ✅ Proper handling of PC matrix coupling
- ✅ Consistent results across different slicing scenarios
- ✅ More reliable for complex astronomical coordinate systems

## Related Issues

- **Original report:** sunpy/ndcube#529
- **Affected component:** `astropy.wcs.wcsapi.SlicedLowLevelWCS`
- **Related classes:** `HighLevelWCSWrapper`, `WCS`

## Authors

- Implementation: Stitch SWE
- Testing: Stitch SWE
- Issue reported by: ndcube community

## Status

✅ **COMPLETE AND READY FOR REVIEW**

All changes have been implemented, tested, and documented. The fix is ready for:
1. Code review
2. PR submission
3. Integration into astropy main branch
