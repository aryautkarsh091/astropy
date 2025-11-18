"""
Test for issue with coupled PC matrix in SlicedLowLevelWCS.

This reproduces the bug reported in the GitHub issue where world_to_pixel
returns incorrect results when slicing a WCS with a PC matrix that couples
spatial and spectral dimensions.
"""
import numpy as np
import astropy.wcs
from astropy.coordinates import SkyCoord
import astropy.units as u
from numpy.testing import assert_allclose
import pytest


def test_sliced_world_to_pixel_with_coupled_dimensions():
    """
    Test world_to_pixel on sliced WCS with coupled spectral and spatial dimensions.

    This test case reproduces the bug where world_to_pixel returns incorrect
    results when:
    1. The WCS has a PC matrix that couples spectral and spatial dimensions
    2. A spectral slice is taken, dropping one dimension
    3. world_to_pixel is called on the sliced WCS

    The bug occurs because the dropped world dimension is filled with a
    hardcoded value of 1.0 instead of the actual world coordinate value
    corresponding to the sliced position.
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
    fits_wcs = astropy.wcs.WCS(header=wcs_header)

    # Test on unsliced WCS - this should work correctly
    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                  frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

    # Expected values: central pixel in space (49.5, 12.0) and first pixel in wavelength (~0)
    assert_allclose(px_full, 49.5, rtol=1e-5)
    assert_allclose(py_full, 12.0, rtol=1e-5)
    assert_allclose(pz_full, 0.0, atol=1e-10)

    # Test on sliced WCS - this is where the bug occurs
    ll_sliced_wcs = astropy.wcs.wcsapi.SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = astropy.wcs.wcsapi.HighLevelWCSWrapper(ll_sliced_wcs)
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    # The sliced WCS should return the same spatial pixel coordinates
    # as the unsliced WCS (since we're at the same spatial position)
    assert_allclose(px_sliced, px_full, rtol=1e-5)
    assert_allclose(py_sliced, py_full, rtol=1e-5)

    # Also verify that pixel_to_world works correctly (it should already work)
    coord_back = hl_sliced_wcs.pixel_to_world(px_full, py_full)
    assert_allclose(coord_back.Tx.to_value(u.arcsec), 0.0, atol=1e-10)
    assert_allclose(coord_back.Ty.to_value(u.arcsec), 0.0, atol=1e-10)


def test_sliced_world_to_pixel_at_different_positions():
    """
    Test world_to_pixel at different spatial positions on a sliced WCS
    with coupled dimensions to ensure the fix works everywhere.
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
    fits_wcs = astropy.wcs.WCS(header=wcs_header)

    # Test at several different positions
    test_positions = [
        (0*u.arcsec, 0*u.arcsec),
        (10*u.arcsec, 5*u.arcsec),
        (-10*u.arcsec, -5*u.arcsec),
    ]

    ll_sliced_wcs = astropy.wcs.wcsapi.SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = astropy.wcs.wcsapi.HighLevelWCSWrapper(ll_sliced_wcs)

    for tx, ty in test_positions:
        pt = SkyCoord(Tx=tx, Ty=ty,
                      frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))

        # Get pixel coordinates from unsliced WCS
        px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

        # Get pixel coordinates from sliced WCS
        px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

        # They should match
        assert_allclose(px_sliced, px_full, rtol=1e-5,
                       err_msg=f"Mismatch at position ({tx}, {ty})")
        assert_allclose(py_sliced, py_full, rtol=1e-5,
                       err_msg=f"Mismatch at position ({tx}, {ty})")
