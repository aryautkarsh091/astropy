# Fix for SlicedLowLevelWCS world_to_pixel Inconsistency

## Problem

When using `SlicedLowLevelWCS` with a WCS that has coupled dimensions through a non-trivial PC matrix, `world_to_pixel` returns incorrect (often infinite) results after slicing out a dimension with an integer index.

### Root Cause

In the `world_to_pixel_values` method of `SlicedLowLevelWCS`, when reconstructing the full world coordinate array to pass to the underlying WCS, dropped world dimensions were being filled with a hardcoded value of `1.0`:

```python
# OLD CODE (line 254)
else:
    world_arrays_new.append(1.)  # BUG: hardcoded value!
```

This is problematic when the PC matrix couples dimensions, because:
1. The correct world coordinate value for a dropped dimension depends on which pixel index was sliced
2. Using an incorrect world coordinate value causes the transformation to return wrong pixel coordinates
3. When dimensions are coupled via PC matrix, even small errors in one world coordinate can cause large errors in the computed pixel coordinates

## Solution

The fix computes the actual world coordinate values for dropped dimensions by performing a `pixel_to_world` transformation at the sliced pixel positions:

```python
# NEW CODE (lines 254-268)
else:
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

### Key Changes

1. **Compute dropped coordinates once**: The world coordinates for dropped dimensions are computed once and cached in `_dropped_world_coords`
2. **Use actual slice positions**: For pixel dimensions that were sliced with an integer, use that integer value
3. **Use reference for kept dimensions**: For kept pixel dimensions, use 0 as a reference point
4. **Apply to dropped world dimensions**: Use the computed world coordinate values for all dropped world dimensions

## Files Modified

1. **astropy/wcs/wcsapi/wrappers/sliced_wcs.py**
   - Modified `world_to_pixel_values` method (lines 245-283)

2. **astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py**
   - Added comprehensive test `test_world_to_pixel_with_coupled_dimensions` (lines 904-976)

3. **docs/changes/wcs/xxxxx.bugfix.rst**
   - Added changelog entry for the fix

## Test Coverage

The new test `test_world_to_pixel_with_coupled_dimensions` verifies:
1. That sliced WCS `world_to_pixel` matches the full WCS results for kept dimensions
2. That the results are finite (not infinite/NaN)
3. That round-trip transformations (world→pixel→world) are consistent
4. That the fix works for different slice indices

## Backward Compatibility

This fix maintains backward compatibility:
- The API and method signatures remain unchanged
- Existing code will continue to work
- The fix only affects cases where:
  - Dimensions are coupled through PC matrix
  - Integer slicing is used to drop dimensions
  - `world_to_pixel_values` is called on the sliced WCS

## Performance

The fix adds minimal overhead:
- World coordinates for dropped dimensions are computed once and cached
- No additional computations are needed on subsequent calls to `world_to_pixel_values`
- The caching uses a simple attribute check

## Example

```python
import astropy.wcs
from astropy.coordinates import SkyCoord
import astropy.units as u

# Create 3D WCS with coupled dimensions via PC matrix
wcs_header = {
    'WCSAXES': 3,
    'CRPIX1': 50.5, 'CRPIX2': 13.0, 'CRPIX3': 1.0,
    'PC1_1': 0.0, 'PC1_2': -1.0, 'PC1_3': 0.0,
    'PC2_1': 1.0, 'PC2_2': 0.0, 'PC2_3': -1.0,  # Coupling here!
    'CDELT1': 5, 'CDELT2': 5, 'CDELT3': 0.055,
    'CTYPE1': 'HPLN-TAN', 'CTYPE2': 'HPLT-TAN', 'CTYPE3': 'WAVE',
    'CRVAL1': 0.0, 'CRVAL2': 0.0, 'CRVAL3': 1.05,
    # ... units ...
}
fits_wcs = astropy.wcs.WCS(header=wcs_header)

# Full WCS: works correctly
pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec, ...)
px, py, pz = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)
# Returns: (49.5, 12.0, ~0.0)

# Sliced WCS: now also works correctly!
sliced_wcs = astropy.wcs.wcsapi.SlicedLowLevelWCS(fits_wcs, 0)
px_s, py_s = sliced_wcs.world_to_pixel_values(0.0, 0.0)
# OLD: Returns: (1.8e11, 12.0) - WRONG!
# NEW: Returns: (49.5, 12.0) - CORRECT!
```
