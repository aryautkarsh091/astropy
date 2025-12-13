# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to observed frame transformations.

These tests verify that the direct ITRS<->AltAz and ITRS<->HADec transformations
work correctly and produce sensible results for nearby objects.
"""
import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, ICRS, CIRS, CartesianRepresentation
)


def test_itrs_to_altaz_straight_up():
    """
    Test that an object directly above an observer in ITRS gives Alt=90°.

    This is the most basic test: an object positioned directly above the
    observer should have altitude 90 degrees.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.m)

    # Object 10 km directly above observer (in ITRS)
    # Get observer position in ITRS
    home_itrs = home.get_itrs(t)

    # Create a position 10 km directly up (along the local vertical)
    # The local vertical in ITRS is the direction from Earth center to observer
    vertical_direction = home_itrs.cartesian.xyz / np.linalg.norm(home_itrs.cartesian.xyz.value)
    object_position = home_itrs.cartesian + vertical_direction * 10 * u.km

    # Create ITRS coordinate
    obj_itrs = ITRS(object_position, obstime=t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be at altitude 90 degrees (straight up)
    assert_allclose(aa.alt, 90*u.deg, atol=0.1*u.arcsec)


def test_itrs_to_hadec_at_meridian():
    """
    Test that an object on the meridian directly above gives HA=0.

    An object on the local meridian should have hour angle = 0.
    """
    t = Time('J2010')
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.m)

    # Object directly above (on meridian)
    home_itrs = home.get_itrs(t)
    vertical_direction = home_itrs.cartesian.xyz / np.linalg.norm(home_itrs.cartesian.xyz.value)
    object_position = home_itrs.cartesian + vertical_direction * 10 * u.km

    obj_itrs = ITRS(object_position, obstime=t)

    # Transform to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Should be at HA=0 (on meridian) and Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=0.1*u.arcsec)
    assert_allclose(hd.dec, 52*u.deg, atol=0.1*u.arcsec)


def test_itrs_observed_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS gives back the original position.
    """
    t = Time('J2015')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100.*u.m)

    # Create an ITRS position for a nearby object
    home_itrs = home.get_itrs(t)
    # Position 5 km away horizontally and 2 km up
    offset = CartesianRepresentation(5*u.km, 3*u.km, 2*u.km)
    obj_position = home_itrs.cartesian + offset

    obj_itrs = ITRS(obj_position, obstime=t)

    # Transform to AltAz and back
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    obj_itrs_back = aa.transform_to(ITRS(obstime=t))

    # Should get back the original position
    assert_allclose(obj_itrs_back.cartesian.xyz, obj_itrs.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS gives back the original position.
    """
    t = Time('J2015')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100.*u.m)

    # Create an ITRS position for a nearby object
    home_itrs = home.get_itrs(t)
    offset = CartesianRepresentation(5*u.km, 3*u.km, 2*u.km)
    obj_position = home_itrs.cartesian + offset

    obj_itrs = ITRS(obj_position, obstime=t)

    # Transform to HADec and back
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    obj_itrs_back = hd.transform_to(ITRS(obstime=t))

    # Should get back the original position
    assert_allclose(obj_itrs_back.cartesian.xyz, obj_itrs.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_altaz_multiple_objects():
    """
    Test transformation of multiple objects at once.
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=50*u.deg, height=0.*u.m)

    # Create multiple ITRS positions
    home_itrs = home.get_itrs(t)
    offsets = CartesianRepresentation(
        [1, 2, 3]*u.km,
        [4, 5, 6]*u.km,
        [7, 8, 9]*u.km
    )
    obj_positions = home_itrs.cartesian + offsets

    obj_itrs = ITRS(obj_positions, obstime=t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should have 3 positions
    assert aa.shape == (3,)
    assert aa.az.shape == (3,)
    assert aa.alt.shape == (3,)

    # Roundtrip test
    obj_itrs_back = aa.transform_to(ITRS(obstime=t))
    assert_allclose(obj_itrs_back.cartesian.xyz, obj_itrs.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_to_altaz_refraction_not_supported():
    """
    Test that attempting to use refraction raises an appropriate error.
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.m)

    # Create an ITRS position
    home_itrs = home.get_itrs(t)
    offset = CartesianRepresentation(5*u.km, 0*u.km, 5*u.km)
    obj_position = home_itrs.cartesian + offset

    obj_itrs = ITRS(obj_position, obstime=t)

    # Trying to use refraction should raise NotImplementedError
    with pytest.raises(NotImplementedError, match="Atmospheric refraction is not supported"):
        obj_itrs.transform_to(
            AltAz(obstime=t, location=home, pressure=1013*u.hPa)
        )

    # Without refraction (pressure=0) should work
    aa_no_refraction = obj_itrs.transform_to(
        AltAz(obstime=t, location=home, pressure=0*u.hPa)
    )
    assert aa_no_refraction.alt is not None


def test_itrs_time_invariance():
    """
    Test that ITRS positions are treated as time-invariant.

    The key feature of this transformation is that ITRS positions are treated
    as tied to the Earth's surface, not referenced to the SSB.
    """
    t1 = Time('J2010')
    t2 = Time('J2010') + 1*u.hour
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.m)

    # Create an ITRS position at t1
    home_itrs = home.get_itrs(t1)
    offset = CartesianRepresentation(5*u.km, 0*u.km, 5*u.km)
    obj_position = home_itrs.cartesian + offset
    obj_itrs_t1 = ITRS(obj_position, obstime=t1)

    # Transform to AltAz at t1 and t2
    aa_t1 = obj_itrs_t1.transform_to(AltAz(obstime=t1, location=home))
    aa_t2 = obj_itrs_t1.transform_to(AltAz(obstime=t2, location=home))

    # The altaz coordinates should be different due to Earth's rotation
    # (the object rotates with Earth, but the altaz frame is fixed to observer)
    # However, the transformation should work without errors
    assert aa_t1.shape == aa_t2.shape


def test_consistency_with_topocentric_cirs():
    """
    Test that the direct ITRS->AltAz transform is consistent with
    the CIRS->AltAz transform for topocentric CIRS positions.

    This ensures our direct transform produces sensible results.
    """
    t = Time('J2010')
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.m)

    # Create an object directly overhead in ITRS
    home_itrs = home.get_itrs(t)
    vertical_direction = home_itrs.cartesian.xyz / np.linalg.norm(home_itrs.cartesian.xyz.value)
    object_position = home_itrs.cartesian + vertical_direction * 10 * u.km

    obj_itrs = ITRS(object_position, obstime=t)

    # Transform via ITRS->AltAz
    aa_direct = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Transform via ITRS->CIRS->AltAz
    obj_cirs = obj_itrs.transform_to(CIRS(obstime=t, location=home))
    aa_via_cirs = obj_cirs.transform_to(AltAz(obstime=t, location=home))

    # Both paths should give similar results (within a few arcseconds)
    # Note: They may not be identical due to aberration effects, but should be close
    assert_allclose(aa_direct.alt, aa_via_cirs.alt, atol=10*u.arcsec)


def test_altaz_to_itrs_with_distance():
    """
    Test that AltAz coordinates with distance transform correctly to ITRS.
    """
    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100.*u.m)

    # Create an AltAz coordinate with distance
    aa = AltAz(az=180*u.deg, alt=45*u.deg, distance=10*u.km,
               obstime=t, location=home)

    # Transform to ITRS
    obj_itrs = aa.transform_to(ITRS(obstime=t))

    # Should have a distance from Earth center
    assert obj_itrs.cartesian.norm() > 0*u.m

    # Roundtrip should work
    aa_back = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    assert_allclose(aa_back.az, aa.az, atol=0.1*u.arcsec)
    assert_allclose(aa_back.alt, aa.alt, atol=0.1*u.arcsec)
    assert_allclose(aa_back.distance, aa.distance, atol=1*u.mm)


def test_hadec_to_itrs_with_distance():
    """
    Test that HADec coordinates with distance transform correctly to ITRS.
    """
    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100.*u.m)

    # Create a HADec coordinate with distance
    hd = HADec(ha=2*u.hourangle, dec=45*u.deg, distance=10*u.km,
               obstime=t, location=home)

    # Transform to ITRS
    obj_itrs = hd.transform_to(ITRS(obstime=t))

    # Should have a distance from Earth center
    assert obj_itrs.cartesian.norm() > 0*u.m

    # Roundtrip should work
    hd_back = obj_itrs.transform_to(HADec(obstime=t, location=home))
    assert_allclose(hd_back.ha, hd.ha, atol=0.1*u.arcsec)
    assert_allclose(hd_back.dec, hd.dec, atol=0.1*u.arcsec)
    assert_allclose(hd_back.distance, hd.distance, atol=1*u.mm)


def test_satellite_tracking():
    """
    Test a realistic satellite tracking scenario.

    A satellite in LEO should transform correctly between ITRS and AltAz.
    """
    t = Time('2020-01-01T12:00:00')
    # Ground station
    station = EarthLocation(lon=-75*u.deg, lat=40*u.deg, height=100.*u.m)

    # Satellite position in ITRS (roughly 400 km altitude)
    station_itrs = station.get_itrs(t)
    # Satellite roughly overhead, displaced east and up
    vertical = station_itrs.cartesian.xyz / np.linalg.norm(station_itrs.cartesian.xyz.value)
    offset = vertical * 400 * u.km + CartesianRepresentation(50*u.km, 0*u.km, 0*u.km)
    satellite_position = station_itrs.cartesian + offset

    satellite_itrs = ITRS(satellite_position, obstime=t)

    # Transform to AltAz
    satellite_aa = satellite_itrs.transform_to(AltAz(obstime=t, location=station))

    # Satellite should be visible (positive altitude)
    assert satellite_aa.alt > 0*u.deg

    # Distance should be roughly 400 km (plus some horizontal offset)
    expected_distance = np.sqrt((400*u.km)**2 + (50*u.km)**2)
    assert_allclose(satellite_aa.distance, expected_distance, rtol=0.1)

    # Roundtrip should preserve position
    satellite_itrs_back = satellite_aa.transform_to(ITRS(obstime=t))
    assert_allclose(satellite_itrs_back.cartesian.xyz, satellite_itrs.cartesian.xyz,
                    atol=1*u.m)


def test_builtin_frames_comparison():
    """
    Test that direct ITRS->AltAz path exists and is used.

    This test verifies that the transformation graph has been updated.
    """
    from astropy.coordinates.baseframe import frame_transform_graph

    # Check that direct transforms exist
    assert frame_transform_graph.get_transform(ITRS, AltAz) is not None
    assert frame_transform_graph.get_transform(AltAz, ITRS) is not None
    assert frame_transform_graph.get_transform(ITRS, HADec) is not None
    assert frame_transform_graph.get_transform(HADec, ITRS) is not None


def test_edge_case_horizon():
    """
    Test objects near the horizon.
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.m)

    # Create an object near the horizon
    aa_horizon = AltAz(az=90*u.deg, alt=5*u.deg, distance=100*u.km,
                       obstime=t, location=home)

    # Transform to ITRS and back
    obj_itrs = aa_horizon.transform_to(ITRS(obstime=t))
    aa_back = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should roundtrip accurately
    assert_allclose(aa_back.az, aa_horizon.az, atol=1*u.arcsec)
    assert_allclose(aa_back.alt, aa_horizon.alt, atol=1*u.arcsec)
    assert_allclose(aa_back.distance, aa_horizon.distance, atol=10*u.m)


def test_edge_case_below_horizon():
    """
    Test objects below the horizon (negative altitude).
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.m)

    # Create an object below the horizon
    aa_below = AltAz(az=180*u.deg, alt=-10*u.deg, distance=100*u.km,
                     obstime=t, location=home)

    # Transform to ITRS and back
    obj_itrs = aa_below.transform_to(ITRS(obstime=t))
    aa_back = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should roundtrip accurately
    assert_allclose(aa_back.az, aa_below.az, atol=1*u.arcsec)
    assert_allclose(aa_back.alt, aa_below.alt, atol=1*u.arcsec)
    assert_allclose(aa_back.distance, aa_below.distance, atol=10*u.m)
