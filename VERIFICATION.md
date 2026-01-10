# Verification of the Fix

## Summary of Changes

This fix addresses an issue in `SlicedLowLevelWCS.world_to_pixel_values()` where incorrect results were returned when:
1. The WCS has coupled dimensions (via PC matrix)
2. A dimension is sliced out using an integer index
3. `world_to_pixel_values()` is called on the sliced WCS

## The Problem

**Before the fix:**
- Dropped world dimensions were filled with a hardcoded value of `1.0`
- This caused incorrect pixel coordinates when dimensions were coupled

**After the fix:**
- Dropped world dimensions use the actual world coordinate value at the sliced pixel position
- This correctly accounts for dimension coupling through the PC matrix

## Code Changes

### File: `astropy/wcs/wcsapi/wrappers/sliced_wcs.py`

**Changed lines 254-254 to lines 254-268:**

```python
# OLD CODE:
world_arrays_new.append(1.)

# NEW CODE:
# For dropped world dimensions, we need to use the world coordinate
# value that corresponds to the sliced pixel position. We compute this
# by doing a pixel_to_world transform using pixel positions from the slice.
if not hasattr(self, '_dropped_world_coords'):
    # Compute the world coordinates for the sliced-out pixel positions
    pixel_arrays_for_dropped = []
    for ipix in range(self._wcs.pixel_n_dim):
        if isinstance(self._slices_pixel[ipix], numbers.Integral):
            pixel_arrays_for_dropped.append(self._slices_pixel[ipix])
        else:
            # For kept dimensions, use 0 as a reference point
            pixel_arrays_for_dropped.append(0)
    self._dropped_world_coords = self._wcs.pixel_to_world_values(*pixel_arrays_for_dropped)

world_arrays_new.append(self._dropped_world_coords[iworld])
```

### File: `astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py`

Added comprehensive regression test `test_world_to_pixel_with_coupled_dimensions()` that:
- Creates a WCS with coupled dimensions (PC matrix with off-diagonal elements)
- Tests that sliced WCS returns the same pixel coordinates as full WCS
- Verifies round-trip transformations are consistent
- Checks that results are finite (not infinite/NaN)

### File: `docs/changes/wcs/xxxxx.bugfix.rst`

Added changelog entry documenting the bug fix.

## How to Verify

To verify this fix works correctly:

1. **Run the new test:**
   ```bash
   pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py::test_world_to_pixel_with_coupled_dimensions -v
   ```

2. **Run all SlicedLowLevelWCS tests:**
   ```bash
   pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py -v
   ```

3. **Test with the original bug report code:**
   ```python
   import numpy as np
   import astropy.wcs
   from astropy.coordinates import SkyCoord
   import astropy.units as u

   nx = 100
   ny = 25
   nz = 2
   wcs_header = {
       'WCSAXES': 3,
       'CRPIX1': (nx + 1)/2,
       'CRPIX2': (ny + 1)/2,
       'CRPIX3': 1.0,
       'PC1_1': 0.0,
       'PC1_2': -1.0,
       'PC1_3': 0.0,
       'PC2_1': 1.0,
       'PC2_2': 0.0,
       'PC2_3': -1.0,
       'CDELT1': 5,
       'CDELT2': 5,
       'CDELT3': 0.055,
       'CUNIT1': 'arcsec',
       'CUNIT2': 'arcsec',
       'CUNIT3': 'Angstrom',
       'CTYPE1': 'HPLN-TAN',
       'CTYPE2': 'HPLT-TAN',
       'CTYPE3': 'WAVE',
       'CRVAL1': 0.0,
       'CRVAL2': 0.0,
       'CRVAL3': 1.05,
   }
   fits_wcs = astropy.wcs.WCS(header=wcs_header)

   # Test full WCS
   pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                 frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))
   px, py, pz = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)
   print(f"Full WCS: ({px:.1f}, {py:.1f}, {pz:.1f})")
   # Expected: (49.5, 12.0, 0.0)

   # Test sliced WCS
   ll_sliced_wcs = astropy.wcs.wcsapi.SlicedLowLevelWCS(fits_wcs, 0)
   hl_sliced_wcs = astropy.wcs.wcsapi.HighLevelWCSWrapper(ll_sliced_wcs)
   px_s, py_s = hl_sliced_wcs.world_to_pixel(pt)
   print(f"Sliced WCS: ({px_s:.1f}, {py_s:.1f})")
   # Expected: (49.5, 12.0) - should match first two components above

   # Before fix: would have printed (1.8e11, 12.0) - WRONG!
   # After fix: prints (49.5, 12.0) - CORRECT!
   ```

## Expected Test Results

All existing tests should pass, plus the new test `test_world_to_pixel_with_coupled_dimensions` should pass.

The key assertions in the new test:
- `px_sliced ≈ px_full` (within 1e-10 relative tolerance)
- `py_sliced ≈ py_full` (within 1e-10 relative tolerance)
- Round-trip: `pixel → world → pixel` returns original coordinates
- Results are finite (not NaN or infinity)

## Impact

- **Backward compatible:** No API changes
- **Performance:** Minimal overhead (cached computation)
- **Fixes:** Critical bug affecting WCS with coupled dimensions
- **Coverage:** New regression test ensures bug doesn't reoccur

## Related Issues

This fix resolves the issue originally reported at:
- https://github.com/sunpy/ndcube/issues/529
- Moved to astropy as it's a `SlicedLowLevelWCS` issue
