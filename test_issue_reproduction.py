"""Test script to reproduce the SlicedLowLevelWCS issue"""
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

print("Full WCS world_to_pixel:")
pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec, frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))
result_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)
print(f"Result: {result_full}")
print(f"Expected: (49.5, 12.0, ~0)")

print("\nSliced WCS world_to_pixel:")
ll_sliced_wcs = astropy.wcs.wcsapi.SlicedLowLevelWCS(fits_wcs, 0)
hl_sliced_wcs = astropy.wcs.wcsapi.HighLevelWCSWrapper(ll_sliced_wcs)
result_sliced = hl_sliced_wcs.world_to_pixel(pt)
print(f"Result: {result_sliced}")
print(f"Expected: (49.5, 12.0)")

print("\nFull WCS pixel_to_world:")
px, py, pz = fits_wcs.world_to_pixel(pt, 1.05*u.Angstrom)
result_p2w_full = fits_wcs.pixel_to_world(px, py, pz)
print(f"Result: {result_p2w_full}")

print("\nSliced WCS pixel_to_world:")
result_p2w_sliced = hl_sliced_wcs.pixel_to_world(px, py)
print(f"Result: {result_p2w_sliced}")

# Let's also test the low-level API directly
print("\n\n=== Low-Level API Tests ===")
print("\nFull WCS world_to_pixel_values:")
# The celestial frame gives us lon, lat in degrees
world_values_full = fits_wcs.world_to_pixel_values(pt.spherical.lon.deg, pt.spherical.lat.deg, 1.05)
print(f"Result: {world_values_full}")

print("\nSliced WCS world_to_pixel_values:")
world_values_sliced = ll_sliced_wcs.world_to_pixel_values(pt.spherical.lon.deg, pt.spherical.lat.deg)
print(f"Result: {world_values_sliced}")
