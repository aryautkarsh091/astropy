"""
Test for the issue with SlicedLowLevelWCS and coupled dimensions.

Regression test for https://github.com/astropy/astropy/issues/...
"""
import numpy as np
from numpy.testing import assert_allclose
import astropy.wcs
from astropy.coordinates import SkyCoord
import astropy.units as u
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS
from astropy.wcs.wcsapi import HighLevelWCSWrapper


def test_world_to_pixel_with_coupled_dimensions():
    """
    Test that world_to_pixel works correctly on a sliced WCS when the original
    WCS has coupled dimensions (i.e., a non-trivial PC matrix).

    This is a regression test for a bug where slicing a 3D WCS with coupled
    spectral and spatial dimensions would give incorrect results in world_to_pixel.
    The bug occurred because when filling in dropped world dimensions, the code
    used an arbitrary value (1.0) instead of the actual world coordinate at the
    sliced position. This caused incorrect results when the PC matrix coupled
    the dropped dimension with the kept dimensions.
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
        'PC2_3': -1.0,  # This couples spatial dimension 2 with spectral dimension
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

    # Test world_to_pixel on the full WCS
    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                  frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

    # Expected results: central pixel in space, first pixel in wavelength
    assert_allclose(px_full, 49.5, rtol=1e-10)
    assert_allclose(py_full, 12.0, rtol=1e-10)
    assert_allclose(pz_full, 0.0, atol=1e-10)

    # Now test on the sliced WCS (first wavelength slice at pixel z=0)
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    # The sliced WCS should give the same spatial pixel coordinates as the full WCS
    # This is the key assertion that would fail before the fix
    assert_allclose(px_sliced, 49.5, rtol=1e-10)
    assert_allclose(py_sliced, 12.0, rtol=1e-10)

    # Verify pixel_to_world works correctly (this was working even before the fix)
    coord_reconstructed = hl_sliced_wcs.pixel_to_world(px_full, py_full)
    assert_allclose(coord_reconstructed.Tx.to_value(u.arcsec), 0.0, atol=1e-10)
    assert_allclose(coord_reconstructed.Ty.to_value(u.arcsec), 0.0, atol=1e-10)


def test_world_to_pixel_values_with_coupled_dimensions():
    """
    Test world_to_pixel_values at the low-level API with coupled dimensions.

    This tests the same issue as above but at the lower-level pixel_to_world_values
    interface to ensure the fix works at all levels.
    """
    # Same WCS as above
    nx = 100
    ny = 25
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

    # Test the low-level interface
    px_full, py_full, pz_full = fits_wcs.world_to_pixel_values(0, 0, 1.05)
    assert_allclose([px_full, py_full, pz_full], [49.5, 12.0, 0.0], rtol=1e-10)

    # Test on sliced WCS
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    result = ll_sliced_wcs.world_to_pixel_values(0, 0)
    px_sliced, py_sliced = result

    # Should match the full WCS result
    assert_allclose(px_sliced, 49.5, rtol=1e-10)
    assert_allclose(py_sliced, 12.0, rtol=1e-10)
