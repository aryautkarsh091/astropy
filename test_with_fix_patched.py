"""Test the fix by patching the installed astropy"""
import numpy as np
from numpy.testing import assert_allclose
import astropy
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS
from astropy.wcs.wcsapi import HighLevelWCSWrapper
import astropy.units as u
import astropy.wcs.utils
import numbers

# Patch the world_to_pixel_values method with our fix
def world_to_pixel_values_fixed(self, *world_arrays):
    world_arrays = tuple(map(np.asanyarray, world_arrays))

    # We need to compute the world coordinates for the dropped dimensions
    # For dimensions that are coupled, we can't just use a constant value
    # Instead, we need to evaluate the world coordinates at the sliced pixel position

    # First, let's get the world coordinates for dropped dimensions
    # by computing them at a reference pixel position
    # We use the sliced-out pixel values as the reference
    pixel_arrays_ref = []
    for ipix in range(self._wcs.pixel_n_dim):
        if isinstance(self._slices_pixel[ipix], numbers.Integral):
            pixel_arrays_ref.append(self._slices_pixel[ipix])
        else:
            # For kept dimensions, use 0 as a reference (will be ignored)
            pixel_arrays_ref.append(0)

    world_arrays_ref = self._wcs.pixel_to_world_values(*pixel_arrays_ref)

    world_arrays_new = []
    iworld_curr = -1
    for iworld in range(self._wcs.world_n_dim):
        if iworld in self._world_keep:
            iworld_curr += 1
            world_arrays_new.append(world_arrays[iworld_curr])
        else:
            # Use the world coordinate value at the sliced pixel position
            world_arrays_new.append(world_arrays_ref[iworld])

    world_arrays_new = np.broadcast_arrays(*world_arrays_new)
    pixel_arrays = list(self._wcs.world_to_pixel_values(*world_arrays_new))

    for ipixel in range(self._wcs.pixel_n_dim):
        if isinstance(self._slices_pixel[ipixel], slice) and self._slices_pixel[ipixel].start is not None:
            pixel_arrays[ipixel] -= self._slices_pixel[ipixel].start

    # Detect the case of a length 0 array
    if isinstance(pixel_arrays, np.ndarray) and not pixel_arrays.shape:
        return pixel_arrays
    pixel = tuple(pixel_arrays[ip] for ip in self._pixel_keep)
    if self.pixel_n_dim == 1 and self._wcs.pixel_n_dim > 1:
        pixel = pixel[0]
    return pixel

# Apply the patch
SlicedLowLevelWCS.world_to_pixel_values = world_to_pixel_values_fixed

print("Testing the patched astropy with the fix...")
print()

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
fits_wcs = WCS(header=wcs_header)

# Test unsliced WCS
pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec, frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))
print("Testing unsliced WCS world_to_pixel:")
result = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)
print(f"  Result: {result}")
print(f"  Expected: (49.5, 12.0, ~0)")
assert_allclose(result[0], 49.5, rtol=1e-6)
assert_allclose(result[1], 12.0, rtol=1e-6)
assert_allclose(result[2], 0.0, atol=1e-10)
print("  ✓ PASS\n")

# Test sliced WCS
ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)
print("Testing sliced WCS world_to_pixel (WITH FIX):")
result_sliced = hl_sliced_wcs.world_to_pixel(pt)
print(f"  Result: {result_sliced}")
print(f"  Expected: (49.5, 12.0)")

try:
    assert_allclose(result_sliced[0], 49.5, rtol=1e-6)
    assert_allclose(result_sliced[1], 12.0, rtol=1e-6)
    print("  ✓ PASS\n")
except AssertionError as e:
    print(f"  ✗ FAIL: {e}\n")
    import sys
    sys.exit(1)

# Test pixel_to_world (should work correctly)
px, py, pz = fits_wcs.world_to_pixel(pt, 1.05*u.Angstrom)
print("Testing pixel_to_world on sliced WCS:")
result_p2w_sliced = hl_sliced_wcs.pixel_to_world(px, py)
print(f"  Result: {result_p2w_sliced}")
assert_allclose(result_p2w_sliced.Tx.to_value(u.arcsec), 0.0, atol=1e-10)
assert_allclose(result_p2w_sliced.Ty.to_value(u.arcsec), 0.0, atol=1e-10)
print("  ✓ PASS\n")

print("=" * 60)
print("ALL TESTS PASSED! The fix works correctly.")
print("=" * 60)
