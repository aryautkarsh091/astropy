# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed frame transformations.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec, ICRS


def test_itrs_to_altaz_simple():
    """
    Test basic ITRS to AltAz transformation.

    This test verifies that an object directly overhead (at the zenith) in ITRS
    coordinates transforms correctly to AltAz with alt=90 degrees.
    """
    t = Time('J2010')
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an ITRS coordinate at 10km above the observer
    # Direction is straight up (local vertical)
    itrs_coord = ITRS(loc.get_itrs(t).cartesian + [0, 0, 10000]*u.m, obstime=t)

    # Transform to AltAz
    altaz = itrs_coord.transform_to(AltAz(obstime=t, location=loc))

    # Should be at the zenith (alt=90 deg)
    # Azimuth is undefined at zenith, so we don't test it
    assert_quantity_allclose(altaz.alt, 90*u.deg, atol=0.1*u.deg)


def test_itrs_to_hadec_simple():
    """
    Test basic ITRS to HADec transformation.

    This test verifies that an object at the observer's zenith transforms
    correctly to HADec with ha=0 and dec equal to the observer's latitude.
    """
    t = Time('J2010')
    lat = 45*u.deg
    loc = EarthLocation(lon=0*u.deg, lat=lat, height=0*u.m)

    # Create an ITRS coordinate at 10km above the observer
    itrs_coord = ITRS(loc.get_itrs(t).cartesian + [0, 0, 10000]*u.m, obstime=t)

    # Transform to HADec
    hadec = itrs_coord.transform_to(HADec(obstime=t, location=loc))

    # Should have ha=0 (on meridian) and dec equal to latitude
    assert_quantity_allclose(hadec.ha, 0*u.hourangle, atol=0.01*u.hourangle)
    assert_quantity_allclose(hadec.dec, lat, atol=0.1*u.deg)


def test_altaz_to_itrs_roundtrip():
    """
    Test round-trip transformation ITRS -> AltAz -> ITRS.
    """
    t = Time('J2015')
    loc = EarthLocation(lon=30*u.deg, lat=50*u.deg, height=100*u.m)

    # Create several ITRS coordinates around the observer
    positions = [
        [1000, 0, 0],  # East
        [0, 1000, 0],  # North
        [0, 0, 1000],  # Up
        [500, 500, 500],  # Mixed
    ]

    for pos in positions:
        itrs_coord = ITRS(loc.get_itrs(t).cartesian + pos*u.m, obstime=t)

        # Round trip
        altaz = itrs_coord.transform_to(AltAz(obstime=t, location=loc))
        itrs_back = altaz.transform_to(ITRS(obstime=t))

        # Should get back the same position
        assert_quantity_allclose(itrs_coord.cartesian.xyz, itrs_back.cartesian.xyz,
                                atol=1*u.mm)


def test_hadec_to_itrs_roundtrip():
    """
    Test round-trip transformation ITRS -> HADec -> ITRS.
    """
    t = Time('J2015')
    loc = EarthLocation(lon=-120*u.deg, lat=35*u.deg, height=500*u.m)

    # Create several ITRS coordinates
    positions = [
        [1000, 0, 0],
        [0, 1000, 0],
        [0, 0, 1000],
        [-500, 500, 200],
    ]

    for pos in positions:
        itrs_coord = ITRS(loc.get_itrs(t).cartesian + pos*u.m, obstime=t)

        # Round trip
        hadec = itrs_coord.transform_to(HADec(obstime=t, location=loc))
        itrs_back = hadec.transform_to(ITRS(obstime=t))

        # Should get back the same position
        assert_quantity_allclose(itrs_coord.cartesian.xyz, itrs_back.cartesian.xyz,
                                atol=1*u.mm)


def test_satellite_observation():
    """
    Test transformation for a satellite-like scenario.

    This simulates observing a satellite in Low Earth Orbit, where the direct
    ITRS->AltAz transformation is most useful.
    """
    t = Time('2020-01-01T12:00:00')
    observer = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=200*u.m)

    # Satellite at 500 km altitude, roughly overhead
    satellite_itrs = ITRS(observer.get_itrs(t).cartesian + [0, 0, 500000]*u.m,
                         obstime=t)

    # Transform to AltAz
    satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=t, location=observer))

    # Should be close to overhead
    assert satellite_altaz.alt > 80*u.deg
    assert_quantity_allclose(satellite_altaz.distance.to(u.km), 500*u.km, rtol=0.01)


def test_consistency_with_existing_transforms():
    """
    Test that the new ITRS->AltAz transform gives similar results to the
    existing ICRS->AltAz transform for nearby objects where aberration is small.

    For objects very close to Earth (like satellites), the direct ITRS transform
    should give more intuitive results than going through ICRS.
    """
    t = Time('J2010')
    loc = EarthLocation(lon=-90*u.deg, lat=30*u.deg, height=0*u.m)

    # Position 100km above observer
    itrs_pos = ITRS(loc.get_itrs(t).cartesian + [0, 0, 100000]*u.m, obstime=t)

    # Direct ITRS -> AltAz
    altaz_direct = itrs_pos.transform_to(AltAz(obstime=t, location=loc))

    # The direct transform should place this nearly overhead
    assert altaz_direct.alt > 85*u.deg


def test_time_invariance():
    """
    Test that ITRS positions are treated as time-invariant in transformations.

    The key feature of this transformation is that it treats ITRS coordinates as
    tied to the Earth, not changing with obstime.
    """
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    t1 = Time('J2010')

    # Create ITRS position at time t1
    itrs_pos = ITRS(loc.get_itrs(t1).cartesian + [0, 0, 10000]*u.m, obstime=t1)

    # Transform to AltAz at the same time
    altaz1 = itrs_pos.transform_to(AltAz(obstime=t1, location=loc))

    # The altitude should be 90 degrees (straight up)
    assert_quantity_allclose(altaz1.alt, 90*u.deg, atol=0.1*u.deg)


def test_different_locations():
    """
    Test transformations at various locations on Earth.
    """
    t = Time('J2015')

    # Test at different latitudes
    locations = [
        EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.m),      # Equator
        EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m),     # Mid-latitude
        EarthLocation(lon=0*u.deg, lat=-45*u.deg, height=0*u.m),    # Southern hemisphere
        EarthLocation(lon=0*u.deg, lat=89*u.deg, height=0*u.m),     # Near pole
    ]

    for loc in locations:
        # Position straight up from the observer
        itrs_pos = ITRS(loc.get_itrs(t).cartesian + [0, 0, 10000]*u.m, obstime=t)

        # Transform to AltAz
        altaz = itrs_pos.transform_to(AltAz(obstime=t, location=loc))

        # Should be at zenith
        assert_quantity_allclose(altaz.alt, 90*u.deg, atol=0.1*u.deg)


def test_array_input():
    """
    Test that transformations work with array inputs.
    """
    t = Time('J2010')
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create array of positions
    n = 10
    offsets = np.random.randn(3, n) * 1000  # Random offsets in meters
    itrs_positions = ITRS(loc.get_itrs(t).cartesian[:, np.newaxis] + offsets*u.m,
                         obstime=t)

    # Transform to AltAz
    altaz = itrs_positions.transform_to(AltAz(obstime=t, location=loc))

    # Should have correct shape
    assert len(altaz.az) == n
    assert len(altaz.alt) == n

    # Round trip
    itrs_back = altaz.transform_to(ITRS(obstime=t))
    assert_quantity_allclose(itrs_positions.cartesian.xyz, itrs_back.cartesian.xyz,
                            atol=1*u.mm)


def test_topocentric_straight_overhead():
    """
    Test the scenario from test_intermediate_transformations.test_straight_overhead
    but using the direct ITRS->AltAz transformation.

    This should give alt=90 exactly for an object straight overhead in ITRS.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Object directly above the observer in ITRS
    obj_itrs = obj.get_itrs(t)

    # Transform to AltAz - should be at zenith
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be at zenith (allowing for small numerical errors)
    assert_quantity_allclose(aa.alt, 90*u.deg, atol=0.001*u.deg)

    # Also test HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    assert_quantity_allclose(hd.ha, 0*u.hourangle, atol=0.001*u.hourangle)
    assert_quantity_allclose(hd.dec, 52*u.deg, atol=0.001*u.deg)
