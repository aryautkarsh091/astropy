# Implementation Notes: Fix for SlicedLowLevelWCS world_to_pixel Bug

## Summary
Fixed a bug in `SlicedLowLevelWCS.world_to_pixel_values()` where dropped world dimensions were assigned placeholder values instead of their actual values at the sliced position. This caused incorrect results when WCS dimensions were coupled via non-trivial PC/CD matrices.

## Changes

### 1. Core Fix: `astropy/wcs/wcsapi/wrappers/sliced_wcs.py`

**Modified method:** `world_to_pixel_values` (lines 245-266)

**Key change:** Instead of using `1.0` as a placeholder for dropped world dimensions, the fix computes the actual world coordinate values at the sliced position using `_pixel_to_world_values_all`.

**Rationale:**
- When dimensions are coupled (e.g., PC matrix with off-diagonal elements), the world coordinate value for one dimension affects pixel coordinates in other dimensions
- Using an incorrect placeholder value propagates through the inverse transformation
- The correct values are computed by transforming pixel coordinates at the sliced position back to world coordinates

### 2. Test Addition: `astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py`

**New test:** `test_coupled_world_slicing()` (lines 904-976)

**Test coverage:**
- Creates a 3D WCS with PC matrix coupling spatial and spectral dimensions
- Verifies world_to_pixel on sliced WCS matches unsliced WCS
- Tests round-trip transformation accuracy
- Tests multiple coordinate points

**Test structure follows existing patterns:**
- Uses WCS header dict for initialization
- Uses `assert_allclose` for numerical comparisons
- Tests both reference and off-reference coordinates

### 3. Documentation: `docs/changes/wcs/XXXXX.bugfix.rst`

**Changelog entry:** Documents the bug fix for release notes

**Note:** Filename uses placeholder `XXXXX` - should be renamed to actual PR number when creating the pull request.

## Technical Details

### The Bug
```python
# Old code (incorrect)
for iworld in range(self._wcs.world_n_dim):
    if iworld in self._world_keep:
        world_arrays_new.append(world_arrays[iworld_curr])
    else:
        world_arrays_new.append(1.)  # Wrong for coupled dimensions!
```

### The Fix
```python
# New code (correct)
world_coords_at_slice = self._pixel_to_world_values_all(*[0] * len(self._pixel_keep))

for iworld in range(self._wcs.world_n_dim):
    if iworld in self._world_keep:
        world_arrays_new.append(world_arrays[iworld_curr])
    else:
        world_arrays_new.append(world_coords_at_slice[iworld])
```

### Why It Works

1. **`_pixel_to_world_values_all` correctly handles slicing:**
   - For dropped pixel dimensions: uses the integer slice value
   - For kept pixel dimensions: uses provided coordinates with proper offsets
   - Returns all world coordinates including dropped ones

2. **Representative pixel coordinate (zeros):**
   - Using `[0] * len(self._pixel_keep)` as input is valid
   - For dropped world dimensions, the value is constant (independent of kept pixel coords)
   - For coupled dimensions, we need a consistent reference point - pixel 0 is natural

3. **Backward compatibility:**
   - Uncoupled dimensions: behavior unchanged (world value doesn't affect other dimensions)
   - Coupled dimensions: now produces correct results

## Impact Analysis

### Existing Tests
All existing tests in `test_sliced_wcs.py` should pass because:
- Most tests use WCS without coupling (diagonal PC/CD matrices)
- For uncoupled dimensions, the placeholder value doesn't affect results
- The fix only changes behavior for the buggy (coupled) case

### Performance
Minimal impact:
- One additional call to `_pixel_to_world_values_all` per `world_to_pixel_values` call
- This call uses small arrays (length = number of kept pixel dimensions)
- Acceptable overhead for correctness

### Use Cases Fixed
1. Solar physics data with rotated/skewed FOVs (common PC matrix usage)
2. Spectroscopic data with wavelength-dependent PSF (coupling spectral and spatial)
3. Any WCS with non-trivial PC/CD matrix that gets sliced

## Testing Recommendations

When running tests:
```bash
# Run the specific new test
pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py::test_coupled_world_slicing -v

# Run all sliced WCS tests
pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py -v

# Run all WCS tests
pytest astropy/wcs/tests/ -v
```

## References

- Original issue: GitHub issue describing the problem
- Related code: `SlicedLowLevelWCS._pixel_to_world_values_all` method
- Related property: `SlicedLowLevelWCS.dropped_world_dimensions` (uses same logic)
