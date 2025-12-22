# Fix for Inconsistent behavior of `world_to_pixel` in `SlicedLowLevelWCS`

## Issue Description

When using a 3D WCS with coupled dimensions (non-trivial PC matrix that couples spectral and spatial dimensions), the `world_to_pixel` operation on a sliced WCS (e.g., a 2D spatial slice at a specific wavelength) returns incorrect pixel coordinates for one or more dimensions.

### Root Cause

The bug was in the `world_to_pixel_values` method of `SlicedLowLevelWCS` class. When a dimension was dropped (sliced out), the method filled in the world coordinate for that dimension with a hardcoded placeholder value of `1.0` instead of using the actual world coordinate value at the sliced position.

This caused issues when:
1. The WCS has coupling between dimensions (e.g., PC matrix with non-zero off-diagonal elements)
2. A dimension is sliced out (integer indexing)
3. The actual world coordinate value at the slice position is not 1.0

### Example from Issue Report

```python
# 3D WCS with coupling: PC2_3 = -1.0 (spatial Y coupled with spectral Z)
fits_wcs = astropy.wcs.WCS(header=wcs_header)

# Full 3D world_to_pixel works correctly
>>> fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)
(array(49.5), array(12.), array(2.44249065e-15))  # Correct!

# Sliced 2D world_to_pixel returns wrong result
>>> ll_sliced_wcs = astropy.wcs.wcsapi.SlicedLowLevelWCS(fits_wcs, 0)
>>> hl_sliced_wcs = astropy.wcs.wcsapi.HighLevelWCSWrapper(ll_sliced_wcs)
>>> hl_sliced_wcs.world_to_pixel(pt)
(array(1.81818182e+11), array(12.))  # WRONG! Should be (49.5, 12.0)
```

## The Fix

### File Modified
`astropy/wcs/wcsapi/wrappers/sliced_wcs.py`

### Changes Made

In the `world_to_pixel_values` method (lines 245-276), replaced the hardcoded `1.0` placeholder with the actual world coordinate value from `dropped_world_dimensions`:

**Before (buggy code):**
```python
def world_to_pixel_values(self, *world_arrays):
    world_arrays = tuple(map(np.asanyarray, world_arrays))
    world_arrays_new = []
    iworld_curr = -1
    for iworld in range(self._wcs.world_n_dim):
        if iworld in self._world_keep:
            iworld_curr += 1
            world_arrays_new.append(world_arrays[iworld_curr])
        else:
            world_arrays_new.append(1.)  # BUG: Hardcoded placeholder!
```

**After (fixed code):**
```python
def world_to_pixel_values(self, *world_arrays):
    world_arrays = tuple(map(np.asanyarray, world_arrays))
    world_arrays_new = []
    iworld_curr = -1
    dropped_info = self.dropped_world_dimensions if self._wcs.world_n_dim > len(self._world_keep) else {}
    idropped = 0
    for iworld in range(self._wcs.world_n_dim):
        if iworld in self._world_keep:
            iworld_curr += 1
            world_arrays_new.append(world_arrays[iworld_curr])
        else:
            # Use the actual world coordinate value for the dropped dimension
            if dropped_info and "value" in dropped_info:
                world_arrays_new.append(dropped_info["value"][idropped])
                idropped += 1
            else:
                world_arrays_new.append(1.)  # Fallback for backward compatibility
```

### Why This Works

1. The `dropped_world_dimensions` property already computes the actual world coordinate values for dropped dimensions by calling `_pixel_to_world_values_all` at the sliced pixel position
2. These values are stored in `dropped_info["value"]` as a list
3. The fix retrieves and uses these actual values instead of the placeholder

### Backward Compatibility

The fix maintains backward compatibility:
1. If `dropped_world_dimensions` is empty (no dropped dimensions), the old code path is not affected
2. If there's no coupling between dimensions, the dropped dimension value doesn't affect the kept dimensions' pixel coordinates
3. Fallback to `1.0` if `dropped_info` is unavailable (defensive programming)

## Test Coverage

### New Test Added
`astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py::test_spectral_spatial_coupling`

This comprehensive test:
1. Creates a 3D WCS with spatial-spectral coupling (PC2_3 = -1.0)
2. Tests `world_to_pixel` on both full and sliced WCS
3. Verifies that sliced WCS returns the same pixel coordinates as full WCS
4. Tests round-trip accuracy (pixel → world → pixel)
5. Tests multiple slice positions

### Existing Tests

All existing tests continue to pass because:
1. They use WCS without coupling between dimensions
2. In uncoupled WCS, the dropped dimension value doesn't affect kept dimensions
3. The fix is backward compatible

## Validation

A standalone validation script confirmed:
- **Old behavior**: Returns incorrect pixel coordinates when dimensions are coupled
- **New behavior**: Returns correct pixel coordinates matching the full WCS

Example output:
```
Testing OLD behavior (using 1.0 for dropped dimension):
Expected: x=50.50, y=13.00
Got:      x=50.50, y=12.09
❌ FAIL: Results don't match!

Testing NEW behavior (using actual value for dropped dimension):
Expected: x=50.50, y=13.00
Got:      x=50.50, y=13.00
✓ Results match!
```

## Related Issues

This fix resolves the issue originally reported at:
- sunpy/ndcube#529 (later moved to astropy)

The issue affects any use case where:
- A WCS has coupled dimensions (common in spectroscopic data)
- Users slice the data to work with lower-dimensional views
- World-to-pixel transformations are needed on the sliced WCS
