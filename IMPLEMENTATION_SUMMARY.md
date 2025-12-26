# Implementation Summary: Fix for SlicedLowLevelWCS world_to_pixel Inconsistency

## Problem
The `SlicedLowLevelWCS.world_to_pixel_values()` method produced incorrect results when world dimensions were coupled through the PC matrix. When slicing a WCS and calling `world_to_pixel` on the sliced result, the method would use a hard-coded placeholder value (1.0) for dropped world dimensions, causing errors when those dropped dimensions affected the kept dimensions through coupling.

## Solution
Modified `SlicedLowLevelWCS` to compute and use the actual world coordinate values at the sliced pixel positions, rather than using a placeholder value.

## Files Modified

### 1. `astropy/wcs/wcsapi/wrappers/sliced_wcs.py`

**Changes:**
- Added new method `_compute_world_coords_for_sliced_pixels()` that computes the correct world coordinates for all dimensions at the sliced pixel positions
- Modified `world_to_pixel_values()` to call this method and use the actual world coordinate values instead of placeholder `1.0`
- Refactored `dropped_world_dimensions` property to use the new helper method

**Key changes in `world_to_pixel_values()`:**
```python
# Before (line 254):
else:
    world_arrays_new.append(1.)

# After:
world_coords_for_sliced = self._compute_world_coords_for_sliced_pixels()
# ...
else:
    # Use the actual world coordinate value at the sliced pixel position
    world_arrays_new.append(world_coords_for_sliced[iworld])
```

### 2. `astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py`

**Changes:**
- Added comprehensive regression test `test_world_to_pixel_with_coupled_dimensions()` that:
  - Creates a 3D WCS with coupled spatial and spectral dimensions (using PC matrix)
  - Verifies the axis correlation matrix shows coupling
  - Tests `world_to_pixel_values` on both full and sliced WCS
  - Verifies round-trip consistency with `pixel_to_world_values`

### 3. `docs/changes/wcs/sliced_wcs_coupled_dimensions.bugfix.rst`

**Created:**
- Changelog entry documenting the bugfix

## Test Results
- All 41 existing tests in `test_sliced_wcs.py` pass
- New test specifically validates the fix for coupled dimensions
- Verified with the exact example from the issue report

## Example Demonstrating the Fix

```python
import astropy.wcs
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS

# 3D WCS with coupled dimensions
wcs_header = {
    'WCSAXES': 3,
    'PC1_1': 0.0, 'PC1_2': -1.0, 'PC1_3': 0.0,
    'PC2_1': 1.0, 'PC2_2': 0.0, 'PC2_3': -1.0,
    # ... (other header parameters)
}
fits_wcs = astropy.wcs.WCS(header=wcs_header)

# Slice at wavelength pixel 0
ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)

# Before fix: Returns incorrect result (1.81818182e+11, 12.0)
# After fix: Returns correct result (49.5, 12.0)
result = ll_sliced_wcs.world_to_pixel_values(0.0, 0.0)
print(result)  # (array(49.5), array(12.))
```

## Impact Assessment
- **Backward Compatibility:** ✓ Maintained - all existing tests pass
- **Performance:** No measurable impact (one additional call to compute world coords, which was already being done in `dropped_world_dimensions`)
- **Correctness:** ✓ Significantly improved for WCS with coupled dimensions
- **API Changes:** None - internal implementation only

## Technical Details
The fix ensures that when dimensions are coupled (as indicated by non-trivial entries in the PC matrix), the world coordinate transformations account for the actual values at the sliced positions. This is critical because in coupled systems, the pixel coordinates for kept dimensions depend on the world coordinate values of all dimensions, including those that are dropped by the slice.
