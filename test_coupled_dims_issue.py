"""Test for the coupled dimensions issue in SlicedLowLevelWCS"""
import numpy as np
import pytest
from numpy.testing import assert_allclose
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS
from astropy.wcs.wcsapi import HighLevelWCSWrapper
import astropy.units as u


def test_coupled_world_slicing():
    """
    Test for world_to_pixel with coupled dimensions.

    This test case is based on the bug report where a 3D WCS with
    dimensions corresponding to space, space, and wavelength has a
    non-trivial PCij matrix that couples the spectral and spatial dimensions.
    """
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
    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                  frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

    # Expected values: central pixel in space and first pixel in wavelength
    assert_allclose(px_full, 49.5, rtol=1e-6)
    assert_allclose(py_full, 12.0, rtol=1e-6)
    assert_allclose(pz_full, 0.0, rtol=1e-6, atol=1e-10)

    # Test sliced WCS (slice at first wavelength)
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    # The sliced WCS should return the same spatial pixel coordinates
    # as the full WCS at the sliced wavelength position
    assert_allclose(px_sliced, px_full, rtol=1e-6)
    assert_allclose(py_sliced, py_full, rtol=1e-6)

    # Also test pixel_to_world (should work correctly)
    coord_back = hl_sliced_wcs.pixel_to_world(px_full, py_full)
    assert_allclose(coord_back.Tx.to_value(u.arcsec), 0.0, rtol=1e-6, atol=1e-10)
    assert_allclose(coord_back.Ty.to_value(u.arcsec), 0.0, rtol=1e-6, atol=1e-10)


if __name__ == '__main__':
    test_coupled_world_slicing()
    print("Test passed!")
