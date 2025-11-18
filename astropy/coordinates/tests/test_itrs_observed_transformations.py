# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS<->Observed transformations.

These transformations are designed for observing nearby objects (satellites,
airplanes, mountains, etc.) and stay entirely within the ITRS frame, avoiding
complications with geocentric vs topocentric aberration.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS converts to Alt=90 in AltAz.

    This is a fundamental test of the direct transformation approach. An object
    at the same location as the observer (but at a different height) should
    appear directly overhead.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.m)
    # Object directly overhead (same lon/lat, different height)
    obj_location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10.*u.km)

    # Get ITRS coordinates for the object
    obj_itrs = obj_location.get_itrs(t)

    # Transform to AltAz
    obj_altaz = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be directly overhead (Alt=90, Azimuth can be anything)
    assert_allclose(obj_altaz.alt, 90*u.deg, atol=1*u.arcsec)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS converts to HA=0, Dec=latitude in HADec.

    This is a fundamental test of the direct transformation approach.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.m)
    # Object directly overhead (same lon/lat, different height)
    obj_location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10.*u.km)

    # Get ITRS coordinates for the object
    obj_itrs = obj_location.get_itrs(t)

    # Transform to HADec
    obj_hadec = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Should be at HA=0 (or 24h, which is equivalent) and Dec=latitude
    ha_deg = obj_hadec.ha.wrap_at(180*u.deg).to_value(u.deg)
    assert_allclose(ha_deg, 0., atol=1./3600.)  # 1 arcsec tolerance
    assert_allclose(obj_hadec.dec, 52*u.deg, atol=1*u.arcsec)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS gives back the original coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.m)

    # Create some ITRS positions around the observer
    offsets = [
        (0, 0, 1000),  # straight up
        (100, 0, 1000),  # east
        (0, 100, 1000),  # north
        (-100, 0, 1000),  # west
        (0, -100, 1000),  # south
        (50, 50, 500),  # northeast
    ]

    for dx, dy, dz in offsets:
        # Get observer's ITRS position
        obs_itrs = home.get_itrs(t)
        # Create object offset from observer
        obj_cart = obs_itrs.cartesian + CartesianRepresentation(
            dx*u.m, dy*u.m, dz*u.m
        )
        obj_itrs = ITRS(obj_cart, obstime=t)

        # Transform to AltAz and back
        obj_altaz = obj_itrs.transform_to(AltAz(obstime=t, location=home))
        obj_itrs_back = obj_altaz.transform_to(ITRS(obstime=t))

        # Check roundtrip accuracy
        assert_allclose(obj_itrs.cartesian.xyz, obj_itrs_back.cartesian.xyz,
                        atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS gives back the original coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.m)

    # Create some ITRS positions around the observer
    offsets = [
        (0, 0, 1000),  # straight up
        (100, 0, 1000),  # east
        (0, 100, 1000),  # north
        (-100, 0, 1000),  # west
        (0, -100, 1000),  # south
        (50, 50, 500),  # northeast
    ]

    for dx, dy, dz in offsets:
        # Get observer's ITRS position
        obs_itrs = home.get_itrs(t)
        # Create object offset from observer
        obj_cart = obs_itrs.cartesian + CartesianRepresentation(
            dx*u.m, dy*u.m, dz*u.m
        )
        obj_itrs = ITRS(obj_cart, obstime=t)

        # Transform to HADec and back
        obj_hadec = obj_itrs.transform_to(HADec(obstime=t, location=home))
        obj_itrs_back = obj_hadec.transform_to(ITRS(obstime=t))

        # Check roundtrip accuracy
        assert_allclose(obj_itrs.cartesian.xyz, obj_itrs_back.cartesian.xyz,
                        atol=1*u.mm)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time invariant.

    Unlike transformations through CIRS/GCRS which reference to the SSB,
    ITRS coordinates should stay tied to the Earth regardless of obstime.
    """
    t1 = Time('J2010')
    t2 = Time('J2015')

    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.m)
    obj_location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=10.*u.km)

    # Get ITRS at time t1
    obj_itrs_t1 = obj_location.get_itrs(t1)

    # Transform to AltAz at different times
    obj_altaz_t1 = obj_itrs_t1.transform_to(AltAz(obstime=t1, location=home))
    obj_altaz_t2 = obj_itrs_t1.transform_to(AltAz(obstime=t2, location=home))

    # The AltAz coordinates should be essentially the same because ITRS
    # positions are time invariant in this transformation
    # (small differences may exist due to the observer location changing
    # slightly with Earth's rotation, but these should be tiny)
    assert_allclose(obj_altaz_t1.alt, obj_altaz_t2.alt, atol=1*u.arcsec)


def test_altaz_different_locations():
    """
    Test that the same ITRS object appears at different AltAz for different observers.
    """
    t = Time('J2010')

    # Two observers at different locations
    observer1 = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.m)
    observer2 = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.m)

    # Object location
    obj_location = EarthLocation(lon=5*u.deg, lat=45*u.deg, height=10.*u.km)
    obj_itrs = obj_location.get_itrs(t)

    # Transform to AltAz for both observers
    obj_altaz1 = obj_itrs.transform_to(AltAz(obstime=t, location=observer1))
    obj_altaz2 = obj_itrs.transform_to(AltAz(obstime=t, location=observer2))

    # The observed positions should be different
    # (one observer sees it to the east, the other to the west)
    assert not np.allclose(obj_altaz1.az.deg, obj_altaz2.az.deg, atol=1.)


def test_hadec_hour_angle_varies_with_longitude():
    """
    Test that hour angle changes with observer longitude.

    For a fixed ITRS position, observers at different longitudes should
    see different hour angles.
    """
    t = Time('J2010')

    # Two observers at different longitudes
    observer1 = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.m)
    observer2 = EarthLocation(lon=15*u.deg, lat=45*u.deg, height=0.*u.m)

    # Object location
    obj_location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=10.*u.km)
    obj_itrs = obj_location.get_itrs(t)

    # Transform to HADec for both observers
    obj_hadec1 = obj_itrs.transform_to(HADec(obstime=t, location=observer1))
    obj_hadec2 = obj_itrs.transform_to(HADec(obstime=t, location=observer2))

    # Hour angles should differ by approximately the longitude difference
    # (15 degrees = 1 hour)
    ha_diff = (obj_hadec2.ha - obj_hadec1.ha).wrap_at(180*u.deg)
    expected_diff = -15 * u.deg  # HA increases westward
    assert_allclose(ha_diff, expected_diff, atol=1*u.arcsec)


def test_satellite_tracking():
    """
    Test a realistic satellite tracking scenario.

    This test simulates tracking a satellite in low Earth orbit from a
    ground station, which is the primary use case for the direct ITRS
    transformation approach.
    """
    t = Time('J2010')

    # Ground station
    ground_station = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100.*u.m)

    # Satellite in LEO (400 km altitude) at various positions
    # Moving along a path over the ground station
    satellite_positions = [
        EarthLocation(lon=10*u.deg, lat=40*u.deg, height=400*u.km),
        EarthLocation(lon=10*u.deg, lat=42*u.deg, height=400*u.km),
        EarthLocation(lon=10*u.deg, lat=44*u.deg, height=400*u.km),
        EarthLocation(lon=10*u.deg, lat=45*u.deg, height=400*u.km),  # overhead
        EarthLocation(lon=10*u.deg, lat=46*u.deg, height=400*u.km),
        EarthLocation(lon=10*u.deg, lat=48*u.deg, height=400*u.km),
        EarthLocation(lon=10*u.deg, lat=50*u.deg, height=400*u.km),
    ]

    altitudes = []
    for sat_loc in satellite_positions:
        sat_itrs = sat_loc.get_itrs(t)
        sat_altaz = sat_itrs.transform_to(AltAz(obstime=t, location=ground_station))
        altitudes.append(sat_altaz.alt.deg)

    # Check that altitude increases, reaches maximum overhead, then decreases
    assert altitudes[3] > altitudes[0]  # higher when closer
    assert altitudes[3] > altitudes[6]  # higher when closer
    assert altitudes[3] == max(altitudes)  # maximum overhead
    # The overhead altitude should be close to 90 degrees but not exactly
    # due to the satellite being at 400 km altitude
    assert 80 < altitudes[3] < 90


def test_consistency_with_cirs_for_distant_objects():
    """
    For very distant objects, the direct ITRS transformation should give
    similar (though not identical) results to the CIRS-based transformation.

    This test verifies that the new transformation doesn't break existing
    functionality for the case where the CIRS transformation is actually
    more appropriate (distant astronomical objects).

    Note: We expect small differences due to aberration effects, so we use
    relatively loose tolerances here.
    """
    from astropy.coordinates import CIRS

    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.m)

    # Create a "distant" object (1000 km away, which is still relatively close
    # in astronomical terms but far enough to minimize parallax)
    obs_itrs = home.get_itrs(t)
    # Place object 1000 km above the observer
    obj_cart = obs_itrs.cartesian + CartesianRepresentation(
        0*u.km, 0*u.km, 1000*u.km
    )
    obj_itrs = ITRS(obj_cart, obstime=t)

    # Direct ITRS -> AltAz transformation
    obj_altaz_direct = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Traditional ITRS -> CIRS -> AltAz transformation
    obj_cirs = obj_itrs.transform_to(CIRS(obstime=t, location=home))
    obj_altaz_via_cirs = obj_cirs.transform_to(AltAz(obstime=t, location=home))

    # The results should be similar but not identical
    # We allow up to 1 degree difference due to aberration effects
    assert_allclose(obj_altaz_direct.alt, obj_altaz_via_cirs.alt, atol=1*u.deg)

    # Note: For truly distant astronomical objects, the CIRS-based transformation
    # is more appropriate. The direct ITRS transformation is designed for nearby
    # objects where aberration effects are not relevant.


def test_array_coordinates():
    """
    Test that the transformations work with array inputs.
    """
    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.m)

    # Create array of ITRS positions
    obs_itrs = home.get_itrs(t)
    n_points = 10
    offsets = np.random.RandomState(42).randn(n_points, 3) * 100  # random offsets in meters

    obj_carts = obs_itrs.cartesian + CartesianRepresentation(
        offsets[:, 0]*u.m, offsets[:, 1]*u.m, offsets[:, 2]*u.m
    )
    obj_itrs = ITRS(obj_carts, obstime=t)

    # Transform to AltAz
    obj_altaz = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Check that we got an array output
    assert obj_altaz.shape == (n_points,)

    # Transform back
    obj_itrs_back = obj_altaz.transform_to(ITRS(obstime=t))

    # Check roundtrip
    assert_allclose(obj_itrs.cartesian.xyz, obj_itrs_back.cartesian.xyz,
                    atol=1*u.mm)
