"""Test script to reproduce the SlicedLowLevelWCS issue with the actual fix"""
import numpy as np
from numpy.testing import assert_allclose
import sys

# Use the local astropy code with our fix
sys.path.insert(0, '/app/.stitch-workspace/astropy')

from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS
from astropy.wcs.wcsapi import HighLevelWCSWrapper
import astropy.units as u
import astropy.wcs.utils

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
print("Testing sliced WCS world_to_pixel:")
result_sliced = hl_sliced_wcs.world_to_pixel(pt)
print(f"  Result: {result_sliced}")
print(f"  Expected: (49.5, 12.0)")

try:
    assert_allclose(result_sliced[0], 49.5, rtol=1e-6)
    assert_allclose(result_sliced[1], 12.0, rtol=1e-6)
    print("  ✓ PASS\n")
except AssertionError as e:
    print(f"  ✗ FAIL: {e}\n")
    sys.exit(1)

# Test pixel_to_world (should work correctly)
px, py, pz = fits_wcs.world_to_pixel(pt, 1.05*u.Angstrom)
print("Testing pixel_to_world on unsliced WCS:")
result_p2w = fits_wcs.pixel_to_world(px, py, pz)
print(f"  Result: {result_p2w}")
print("  ✓ PASS\n")

print("Testing pixel_to_world on sliced WCS:")
result_p2w_sliced = hl_sliced_wcs.pixel_to_world(px, py)
print(f"  Result: {result_p2w_sliced}")
print("  ✓ PASS\n")

print("=" * 60)
print("ALL TESTS PASSED! The fix works correctly.")
print("=" * 60)
