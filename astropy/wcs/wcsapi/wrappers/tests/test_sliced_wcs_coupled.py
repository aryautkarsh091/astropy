"""
Test for SlicedLowLevelWCS with coupled dimensions (non-trivial PCij matrix).
This test reproduces the issue from GitHub issue #XXXXX
"""
import warnings

import pytest
import numpy as np
from numpy.testing import assert_allclose

from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.wcs import WCS
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS
from astropy.wcs.wcsapi.high_level_wcs_wrapper import HighLevelWCSWrapper


def test_world_to_pixel_with_coupled_dimensions():
    """
    Test that world_to_pixel works correctly when slicing a WCS with coupled
    dimensions (non-trivial PCij matrix that couples spectral and spatial axes).

    This reproduces the bug reported in the GitHub issue where world_to_pixel
    returns incorrect results for a sliced WCS with coupled dimensions.
    """
    # Create a 3D WCS with coupled spectral and spatial dimensions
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
        'PC2_3': -1.0,  # This couples spatial and spectral dimensions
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

    # Create a test coordinate at the reference position
    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                  frame=fits_wcs.wcs.celestial.coordinate_frame)

    # Test with the full (unsliced) WCS
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

    # The expected result should be close to the reference pixels
    # Since we're at CRVAL, we should get CRPIX (accounting for 0-indexing)
    assert_allclose(px_full, 49.5, rtol=1e-10)
    assert_allclose(py_full, 12.0, rtol=1e-10)
    assert_allclose(pz_full, 0.0, atol=1e-10)

    # Now slice to get a 2D WCS (first wavelength slice)
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)

    # Test world_to_pixel on the sliced WCS
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    # The sliced WCS should give the same spatial pixel coordinates
    # as the full WCS for the first two dimensions
    assert_allclose(px_sliced, px_full, rtol=1e-10,
                   err_msg="Sliced WCS world_to_pixel gives incorrect x pixel")
    assert_allclose(py_sliced, py_full, rtol=1e-10,
                   err_msg="Sliced WCS world_to_pixel gives incorrect y pixel")

    # Also verify pixel_to_world works correctly (it should already work)
    coord_from_sliced = hl_sliced_wcs.pixel_to_world(px_full, py_full)
    assert_allclose(coord_from_sliced.Tx.arcsec, 0.0, atol=1e-10)
    assert_allclose(coord_from_sliced.Ty.arcsec, 0.0, atol=1e-10)


def test_world_to_pixel_with_coupled_dimensions_off_axis():
    """
    Test world_to_pixel with coupled dimensions for coordinates away from
    the reference position.
    """
    # Create a 3D WCS with coupled spectral and spatial dimensions
    wcs_header = {
        'WCSAXES': 3,
        'CRPIX1': 50.5,
        'CRPIX2': 12.5,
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

    # Test at an offset position
    pt = SkyCoord(Tx=10*u.arcsec, Ty=20*u.arcsec,
                  frame=fits_wcs.wcs.celestial.coordinate_frame)

    # Test with the full (unsliced) WCS
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

    # Now slice to get a 2D WCS (first wavelength slice)
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)

    # Test world_to_pixel on the sliced WCS
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    # The sliced WCS should give the same spatial pixel coordinates
    assert_allclose(px_sliced, px_full, rtol=1e-10)
    assert_allclose(py_sliced, py_full, rtol=1e-10)


def test_world_to_pixel_with_coupled_dimensions_different_wavelength_slice():
    """
    Test world_to_pixel with coupled dimensions when slicing at different
    wavelength positions.
    """
    wcs_header = {
        'WCSAXES': 3,
        'CRPIX1': 50.5,
        'CRPIX2': 12.5,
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

    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                  frame=fits_wcs.wcs.celestial.coordinate_frame)

    # Test slicing at different wavelength positions
    for slice_idx in [0, 1, 5]:
        # Get the wavelength at this slice
        wavelength = fits_wcs.pixel_to_world_values(0, 0, slice_idx)[2]

        # Full WCS result
        px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, wavelength*u.angstrom)

        # Sliced WCS result
        ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, slice_idx)
        hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)
        px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

        # They should match
        assert_allclose(px_sliced, px_full, rtol=1e-10,
                       err_msg=f"Failed for slice index {slice_idx}")
        assert_allclose(py_sliced, py_full, rtol=1e-10,
                       err_msg=f"Failed for slice index {slice_idx}")
