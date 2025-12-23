"""
Test for the bug where world_to_pixel returns incorrect results on SlicedLowLevelWCS
when dimensions are coupled through a PC matrix.
"""
import numpy as np
import pytest
from numpy.testing import assert_allclose
import astropy.wcs
from astropy.coordinates import SkyCoord
import astropy.units as u
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS
from astropy.wcs.wcsapi import HighLevelWCSWrapper


def test_world_to_pixel_with_coupled_dimensions():
    """
    Test that world_to_pixel works correctly when slicing a WCS with coupled
    dimensions (e.g., PC matrix that couples spatial and spectral dimensions).

    This is a regression test for an issue where world_to_pixel on a sliced WCS
    would return incorrect (essentially infinite) values for one dimension when
    the original WCS had non-trivial coupling between dimensions.
    """
    # Create a 3D WCS with spatial and spectral dimensions coupled via PC matrix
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

    # Test point at the reference position
    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                  frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))

    # Get world_to_pixel on the full WCS
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

    # Create a sliced WCS (first wavelength slice)
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)

    # Get world_to_pixel on the sliced WCS
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    # The first two pixel coordinates should match
    assert_allclose(px_sliced, px_full, rtol=1e-6,
                   err_msg="X pixel coordinate mismatch between full and sliced WCS")
    assert_allclose(py_sliced, py_full, rtol=1e-6,
                   err_msg="Y pixel coordinate mismatch between full and sliced WCS")

    # Verify the expected values
    assert_allclose(px_sliced, 49.5, rtol=1e-6)
    assert_allclose(py_sliced, 12.0, rtol=1e-6)


def test_world_to_pixel_with_coupled_dimensions_offset():
    """
    Test world_to_pixel with coupled dimensions at a non-reference position.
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

    # Test at an offset position
    pt = SkyCoord(Tx=10*u.arcsec, Ty=15*u.arcsec,
                  frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))

    # Get world_to_pixel on the full WCS at first wavelength
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

    # Create a sliced WCS (first wavelength slice)
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)

    # Get world_to_pixel on the sliced WCS
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    # The first two pixel coordinates should match
    assert_allclose(px_sliced, px_full, rtol=1e-6,
                   err_msg="X pixel coordinate mismatch at offset position")
    assert_allclose(py_sliced, py_full, rtol=1e-6,
                   err_msg="Y pixel coordinate mismatch at offset position")


def test_world_to_pixel_different_slice_index():
    """
    Test world_to_pixel with coupled dimensions at different slice indices.
    """
    nx = 100
    ny = 25
    nz = 5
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

    # Test point
    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                  frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))

    # Test at slice index 2
    wavelength_at_slice_2 = 1.05 + 2 * 0.055  # CRVAL3 + slice_index * CDELT3
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, wavelength_at_slice_2*u.angstrom)

    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 2)
    hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    assert_allclose(px_sliced, px_full, rtol=1e-6)
    assert_allclose(py_sliced, py_full, rtol=1e-6)
