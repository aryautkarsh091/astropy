# Fix for Inconsistent behavior of `world_to_pixel` in `SlicedLowLevelWCS`

## Issue Description

When a WCS with coupled dimensions (via a non-trivial PC matrix) is sliced to remove one or more dimensions, calling `world_to_pixel` on the sliced WCS returns incorrect results, often essentially infinite values.

**Original Issue:** The bug manifests when:
1. A WCS has coupled dimensions through the PC matrix (non-zero off-diagonal elements)
2. The WCS is sliced to remove dimension(s)
3. `world_to_pixel` is called on the sliced WCS

**Example from Issue Report:**
```python
# 3D WCS with coupled spatial and spectral dimensions
wcs_header = {
    'PC1_1': 0.0, 'PC1_2': -1.0, 'PC1_3': 0.0,
    'PC2_1': 1.0, 'PC2_2': 0.0, 'PC2_3': -1.0,
    # ... other parameters
}
fits_wcs = WCS(header=wcs_header)

# Slice to 2D (wavelength index 0)
sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)

# BUG: Returns (1.81818182e+11, 12.0) - first component is essentially infinite!
px, py = sliced_wcs.world_to_pixel_values(0, 0)

# Expected: Should return (49.5, 12.0) to match the full WCS behavior
```

## Root Cause

In `SlicedLowLevelWCS.world_to_pixel_values()`, when calling the underlying WCS's `world_to_pixel_values()`, the method must provide world coordinate values for ALL dimensions, including those that were sliced out (dropped).

The buggy code used a hardcoded arbitrary value of `1.0` for dropped world dimensions:

```python
# BUGGY CODE (line 254)
else:
    world_arrays_new.append(1.)  # Wrong! Arbitrary constant
```

This causes incorrect results when dimensions are coupled via the PC matrix because:
- The PC matrix couples different dimensions together
- The world coordinate transformation for kept dimensions depends on the values of ALL dimensions
- Using an incorrect value (1.0) for dropped dimensions causes the transformation to produce wrong results

## Solution

The fix computes the actual world coordinate values at the sliced position by calling `_pixel_to_world_values_all()` with a representative pixel position (coordinate 0 for all kept dimensions):

```python
# FIXED CODE
# Compute world coordinates for dropped dimensions at the sliced position
world_arrays_at_slice = self._pixel_to_world_values_all(*[0]*len(self._pixel_keep))

# Handle the case where world_arrays_at_slice is a scalar
if self._wcs.world_n_dim == 1:
    world_arrays_at_slice = [world_arrays_at_slice]

world_arrays_new = []
iworld_curr = -1
for iworld in range(self._wcs.world_n_dim):
    if iworld in self._world_keep:
        iworld_curr += 1
        world_arrays_new.append(world_arrays[iworld_curr])
    else:
        # Use the actual world coordinate at the sliced position
        world_arrays_new.append(world_arrays_at_slice[iworld])
```

## Why This Works

1. **For uncoupled dimensions:** The world coordinate of a dropped dimension doesn't affect other dimensions. Using the correct value is still better than 1.0, though the difference may be small.

2. **For coupled dimensions:** This is essential. The world coordinate of the dropped dimension affects the pixel-to-world and world-to-pixel transformations of kept dimensions through the PC matrix.

3. **Representative position:** Using pixel coordinate 0 for all kept dimensions provides a good approximation. The `_pixel_to_world_values_all()` method automatically inserts the correct sliced pixel values (integers from `_slices_pixel`) for dropped pixel dimensions, giving us the accurate world coordinate at the sliced position.

4. **Consistency:** This approach matches the logic used in the `dropped_world_dimensions` property.

## Changes Made

### Modified Files

**`astropy/wcs/wcsapi/wrappers/sliced_wcs.py`**
- Method: `world_to_pixel_values()` (lines 245-283)
- Added computation of world coordinates at sliced position
- Added handling for 1D WCS scalar case
- Changed dropped dimension handling from hardcoded 1.0 to computed value
- Added comprehensive explanatory comments

### New Test Files

**`astropy/wcs/wcsapi/wrappers/tests/test_coupled_sliced_wcs_bug.py`**
- New comprehensive test file with 4 test functions:
  1. `test_coupled_world_to_pixel()`: Tests the exact scenario from the issue report using high-level API
  2. `test_coupled_world_to_pixel_low_level()`: Tests the low-level API directly
  3. `test_coupled_roundtrip()`: Tests that pixel_to_world and world_to_pixel are consistent inverses at multiple positions
  4. `test_coupled_broadcasting()`: Tests that the fix works correctly with array inputs

## Verification

The fix can be verified by:

1. **Running new tests:**
   ```bash
   pytest astropy/wcs/wcsapi/wrappers/tests/test_coupled_sliced_wcs_bug.py -v
   ```

2. **Running existing tests to ensure no regressions:**
   ```bash
   pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py -v
   ```

3. **Testing the original issue scenario:**
   ```python
   # The code from the issue report should now work correctly
   ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
   hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)
   px, py = hl_sliced_wcs.world_to_pixel(pt)
   # Should return (49.5, 12.0) instead of (1.81818182e+11, 12.0)
   ```

## Impact

- **Fixes:** Inconsistent behavior of `world_to_pixel` in `SlicedLowLevelWCS` for coupled dimensions
- **Improves:** Accuracy of world_to_pixel for all sliced WCS cases, even uncoupled ones
- **Maintains:** Backward compatibility - existing tests should still pass
- **Enables:** Correct usage of sliced WCS with coupled dimensions in packages like ndcube

## Technical Details

### PC Matrix Coupling Example

From the issue, the PC matrix was:
```
PC1_1 = 0.0, PC1_2 = -1.0, PC1_3 = 0.0
PC2_1 = 1.0, PC2_2 = 0.0, PC2_3 = -1.0
```

This means:
- World coordinate 1 = -1 × Pixel coordinate 2 (wavelength affects spatial)
- World coordinate 2 = Pixel coordinate 1 - Pixel coordinate 3 (wavelength affects spatial)

When slicing at wavelength pixel index 0, using the wrong wavelength world coordinate (1.0 instead of the actual value at pixel 0) causes the spatial world coordinates to be computed incorrectly, leading to the essentially infinite pixel values.

### Representative Position Choice

The fix uses pixel coordinate 0 for all kept dimensions as a representative position. This is a reasonable choice because:
- It's consistent with the `dropped_world_dimensions` property
- For uncoupled dimensions, the choice doesn't matter
- For coupled dimensions, it provides a good approximation
- For highly coupled dimensions, using any single position is an approximation, but it's far better than using an arbitrary constant

An iterative approach to find the exact correct value would be more complex and might not converge, so the simpler approach is preferred.
