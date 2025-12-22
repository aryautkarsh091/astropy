"""
Test case to reproduce the issue with coupled dimensions in SlicedLowLevelWCS
"""
import numpy as np
import astropy.wcs
from astropy.coordinates import SkyCoord
import astropy.units as u
import astropy.wcs.wcsapi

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

print("Testing unsliced WCS:")
pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec, frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))
result_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)
print(f"Full WCS result: {result_full}")
print(f"Expected: (49.5, 12.0, ~0.0)")

print("\nTesting sliced WCS:")
ll_sliced_wcs = astropy.wcs.wcsapi.SlicedLowLevelWCS(fits_wcs, 0)
hl_sliced_wcs = astropy.wcs.wcsapi.HighLevelWCSWrapper(ll_sliced_wcs)
result_sliced = hl_sliced_wcs.world_to_pixel(pt)
print(f"Sliced WCS result: {result_sliced}")
print(f"Expected: (49.5, 12.0)")
print(f"Match: {np.allclose(result_sliced[0], 49.5) and np.allclose(result_sliced[1], 12.0)}")

print("\nTesting pixel_to_world (for comparison):")
px, py, pz = fits_wcs.world_to_pixel(pt, 1.05*u.Angstrom)
print(f"Full WCS pixel_to_world: {fits_wcs.pixel_to_world(px, py, pz)}")
print(f"Sliced WCS pixel_to_world: {hl_sliced_wcs.pixel_to_world(px, py)}")

print("\n=== Debug Information ===")
print(f"Sliced WCS pixel_keep: {ll_sliced_wcs._pixel_keep}")
print(f"Sliced WCS world_keep: {ll_sliced_wcs._world_keep}")
print(f"Sliced WCS slices_pixel: {ll_sliced_wcs._slices_pixel}")
print(f"Full WCS world_n_dim: {fits_wcs.world_n_dim}")
print(f"Sliced WCS world_n_dim: {ll_sliced_wcs.world_n_dim}")
print(f"Full axis correlation matrix:\n{fits_wcs.axis_correlation_matrix}")
print(f"Sliced axis correlation matrix:\n{ll_sliced_wcs.axis_correlation_matrix}")

# Test what the dropped world value should be
print("\n=== Dropped World Dimension Info ===")
print(f"Dropped world dimensions: {ll_sliced_wcs.dropped_world_dimensions}")
