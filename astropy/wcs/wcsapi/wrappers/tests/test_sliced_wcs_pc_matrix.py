"""
Test for issue with SlicedLowLevelWCS world_to_pixel when PC matrix couples dimensions.

This test reproduces the bug where world_to_pixel returns incorrect results
on a sliced WCS when the PC matrix couples the spectral and spatial dimensions.
"""
import numpy as np
import pytest
from numpy.testing import assert_allclose

from astropy.wcs import WCS
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS
from astropy.coordinates import SkyCoord
import astropy.units as u
from astropy.wcs import utils as wcs_utils


def test_world_to_pixel_with_coupled_dimensions():
    """
    Test that world_to_pixel works correctly with a PC matrix that couples
    spectral and spatial dimensions.

    This is a regression test for the issue where slicing a 3D WCS with coupled
    dimensions would produce incorrect world_to_pixel results.
    """
    # Create a 3D WCS with dimensions corresponding to space, space, and wavelength
    # with a non-trivial PC matrix that couples the spectral and spatial dimensions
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

    # Test world_to_pixel on the unsliced WCS
    # This should return the central pixel in space and first pixel in wavelength
    coord_frame = wcs_utils.wcs_to_celestial_frame(fits_wcs)
    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec, frame=coord_frame)

    # First test with the full WCS - this should work
    px_full, py_full, pz_full = fits_wcs.world_to_pixel_values(
        pt.spherical.lon.to_value(u.arcsec),
        pt.spherical.lat.to_value(u.arcsec),
        1.05
    )

    # Expected values based on the WCS parameters
    assert_allclose(px_full, 49.5, rtol=1e-6)
    assert_allclose(py_full, 12.0, rtol=1e-6)
    assert_allclose(pz_full, 0.0, atol=1e-10)

    # Now test with a sliced WCS - take the first wavelength slice (index 0)
    # This reduces the WCS from 3D to 2D
    sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)

    # The sliced WCS should give the same spatial pixel coordinates
    px_sliced, py_sliced = sliced_wcs.world_to_pixel_values(
        pt.spherical.lon.to_value(u.arcsec),
        pt.spherical.lat.to_value(u.arcsec)
    )

    # This is the bug: px_sliced should be 49.5, not some huge number
    assert_allclose(px_sliced, 49.5, rtol=1e-6,
                    err_msg="First pixel coordinate from sliced WCS is incorrect")
    assert_allclose(py_sliced, 12.0, rtol=1e-6,
                    err_msg="Second pixel coordinate from sliced WCS is incorrect")

    # Also verify pixel_to_world works correctly (it already does)
    world_full = fits_wcs.pixel_to_world_values(px_full, py_full, pz_full)
    world_sliced = sliced_wcs.pixel_to_world_values(px_full, py_full)

    # The spatial coordinates should match
    assert_allclose(world_sliced[0], world_full[0], rtol=1e-6)
    assert_allclose(world_sliced[1], world_full[1], rtol=1e-6)


def test_world_to_pixel_with_different_slice_positions():
    """
    Test world_to_pixel with slices at different positions to ensure
    the fix works for any slice position.
    """
    nx = 100
    ny = 25
    nz = 10  # More slices to test
    wcs_header = {
        'WCSAXES': 3,
        'CRPIX1': (nx + 1)/2,
        'CRPIX2': (ny + 1)/2,
        'CRPIX3': 5.0,  # Middle of the range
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
    coord_frame = wcs_utils.wcs_to_celestial_frame(fits_wcs)

    # Test different slice positions
    for slice_idx in [0, 4, 9]:
        sliced_wcs = SlicedLowLevelWCS(fits_wcs, slice_idx)

        # Get the wavelength at this slice
        _, _, wavelength = fits_wcs.pixel_to_world_values(50, 12, slice_idx)

        # Test a point in the sky
        pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec, frame=coord_frame)

        # Full WCS result
        px_full, py_full, pz_full = fits_wcs.world_to_pixel_values(
            pt.spherical.lon.to_value(u.arcsec),
            pt.spherical.lat.to_value(u.arcsec),
            wavelength
        )

        # Sliced WCS result
        px_sliced, py_sliced = sliced_wcs.world_to_pixel_values(
            pt.spherical.lon.to_value(u.arcsec),
            pt.spherical.lat.to_value(u.arcsec)
        )

        # Should match (within reasonable tolerance)
        assert_allclose(px_sliced, px_full, rtol=1e-6,
                        err_msg=f"X coordinate mismatch for slice {slice_idx}")
        assert_allclose(py_sliced, py_full, rtol=1e-6,
                        err_msg=f"Y coordinate mismatch for slice {slice_idx}")
