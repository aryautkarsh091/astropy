"""
Test for inconsistent behavior of world_to_pixel in SlicedLowLevelWCS.

This bug manifests when:
1. A WCS has coupled dimensions (via a non-trivial PC matrix)
2. The WCS is sliced to remove one or more dimensions
3. world_to_pixel is called on the sliced WCS

The bug was that dropped world dimensions were set to a constant value of 1.0
instead of being computed from the actual sliced position, causing incorrect
results when dimensions are coupled.
"""
import numpy as np
import pytest
from numpy.testing import assert_allclose
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy.wcs.wcsapi.wrappers.sliced_wcs import SlicedLowLevelWCS
from astropy.wcs.wcsapi import HighLevelWCSWrapper
import astropy.units as u
import astropy.wcs.utils


def test_coupled_world_to_pixel():
    """
    Test that world_to_pixel works correctly for a SlicedLowLevelWCS when
    the original WCS has coupled dimensions through the PC matrix.

    This reproduces the bug where slicing a 3D WCS with coupled spatial and
    spectral dimensions results in incorrect world_to_pixel values.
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

    # First, verify that the full WCS works as expected
    pt = SkyCoord(Tx=0*u.arcsec, Ty=0*u.arcsec,
                  frame=astropy.wcs.utils.wcs_to_celestial_frame(fits_wcs))
    px_full, py_full, pz_full = fits_wcs.world_to_pixel(pt, 1.05*u.angstrom)

    # Should return the central pixel in space and first pixel in wavelength
    assert_allclose(px_full, 49.5, rtol=1e-6)
    assert_allclose(py_full, 12.0, rtol=1e-6)
    assert_allclose(pz_full, 0.0, atol=1e-10)

    # Now test with a sliced WCS - take the first wavelength slice
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    hl_sliced_wcs = HighLevelWCSWrapper(ll_sliced_wcs)
    px_sliced, py_sliced = hl_sliced_wcs.world_to_pixel(pt)

    # Should return the same first two components as the full WCS
    assert_allclose(px_sliced, 49.5, rtol=1e-6)
    assert_allclose(py_sliced, 12.0, rtol=1e-6)

    # Also verify pixel_to_world works correctly in both cases
    world_full = fits_wcs.pixel_to_world(px_full, py_full, pz_full)
    world_sliced = hl_sliced_wcs.pixel_to_world(px_full, py_full)

    # The spatial coordinates should match
    assert_allclose(world_full[0].Tx.value, world_sliced.Tx.value, atol=1e-10)
    assert_allclose(world_full[0].Ty.value, world_sliced.Ty.value, atol=1e-10)


def test_coupled_world_to_pixel_low_level():
    """
    Test the low-level world_to_pixel_values method directly.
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

    # Test with low-level API
    px_full, py_full, pz_full = fits_wcs.world_to_pixel_values(0, 0, 1.05)

    assert_allclose(px_full, 49.5, rtol=1e-6)
    assert_allclose(py_full, 12.0, rtol=1e-6)
    assert_allclose(pz_full, 0.0, atol=1e-10)

    # Now test with sliced WCS
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)
    px_sliced, py_sliced = ll_sliced_wcs.world_to_pixel_values(0, 0)

    # Should match the first two components from the full WCS
    assert_allclose(px_sliced, 49.5, rtol=1e-6)
    assert_allclose(py_sliced, 12.0, rtol=1e-6)


def test_coupled_roundtrip():
    """
    Test that pixel_to_world and world_to_pixel are consistent inverses
    for a sliced WCS with coupled dimensions.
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
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)

    # Test roundtrip at several positions
    test_pixels = [
        (0, 0),
        (49.5, 12.0),
        (25.0, 5.0),
        (75.0, 20.0),
    ]

    for px_in, py_in in test_pixels:
        # Forward: pixel -> world
        wx, wy = ll_sliced_wcs.pixel_to_world_values(px_in, py_in)

        # Backward: world -> pixel
        px_out, py_out = ll_sliced_wcs.world_to_pixel_values(wx, wy)

        # Should roundtrip correctly
        assert_allclose(px_out, px_in, rtol=1e-6,
                       err_msg=f"Roundtrip failed for pixel ({px_in}, {py_in})")
        assert_allclose(py_out, py_in, rtol=1e-6,
                       err_msg=f"Roundtrip failed for pixel ({px_in}, {py_in})")


def test_coupled_broadcasting():
    """
    Test that world_to_pixel works correctly with array inputs for coupled dimensions.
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
    ll_sliced_wcs = SlicedLowLevelWCS(fits_wcs, 0)

    # Test with array inputs
    world_x = np.array([0, 10, -10])
    world_y = np.array([0, 5, -5])

    px, py = ll_sliced_wcs.world_to_pixel_values(world_x, world_y)

    # Verify shapes match
    assert px.shape == world_x.shape
    assert py.shape == world_y.shape

    # Verify each point individually
    for i in range(len(world_x)):
        px_single, py_single = ll_sliced_wcs.world_to_pixel_values(
            world_x[i], world_y[i]
        )
        assert_allclose(px[i], px_single, rtol=1e-10)
        assert_allclose(py[i], py_single, rtol=1e-10)
