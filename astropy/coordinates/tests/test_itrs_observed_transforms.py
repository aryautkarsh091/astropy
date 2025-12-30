# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz, HADec) transformations.

These tests verify the new direct transformation approach that stays within
the ITRS frame and treats ITRS positions as time invariant.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, SkyCoord
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS coordinates transforms
    correctly to AltAz with altitude = 90 degrees.
    """
    # Create observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

    # Create an object 10 km directly overhead in ITRS
    # We need the ITRS position of the observer first
    itrs_home = home.get_itrs(Time('J2010'))

    # Create a position 10 km above the observer
    up_direction = itrs_home.cartesian.xyz / np.sqrt(np.sum(itrs_home.cartesian.xyz**2))
    overhead_pos = itrs_home.cartesian + 10 * u.km * up_direction

    # Create ITRS coordinate for overhead object
    itrs_overhead = ITRS(overhead_pos, obstime=Time('J2010'))

    # Transform to AltAz
    altaz_frame = AltAz(location=home, obstime=Time('J2010'))
    aa = itrs_overhead.transform_to(altaz_frame)

    # Should be at altitude 90 degrees (straight up)
    assert_allclose(aa.alt, 90*u.deg, atol=0.01*u.deg)


def test_itrs_to_hadec_at_meridian():
    """
    Test that an object at the meridian in ITRS coordinates transforms
    correctly to HADec with hour angle = 0.
    """
    # Create observer location
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an object directly overhead
    itrs_home = home.get_itrs(Time('J2010'))
    up_direction = itrs_home.cartesian.xyz / np.sqrt(np.sum(itrs_home.cartesian.xyz**2))
    overhead_pos = itrs_home.cartesian + 10 * u.km * up_direction

    itrs_overhead = ITRS(overhead_pos, obstime=Time('J2010'))

    # Transform to HADec
    hadec_frame = HADec(location=home, obstime=Time('J2010'))
    hd = itrs_overhead.transform_to(hadec_frame)

    # Should be at hour angle 0 (on meridian)
    assert_allclose(hd.ha, 0*u.hourangle, atol=0.01*u.hourangle)
    # Declination should equal observer latitude
    assert_allclose(hd.dec, 45*u.deg, atol=0.01*u.deg)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS round-trips correctly.
    """
    home = EarthLocation(lon=30*u.deg, lat=-20*u.deg, height=100*u.m)
    time = Time('2020-01-01T12:00:00')

    # Create an ITRS position near the observer
    itrs_home = home.get_itrs(time)
    offset = [1000, 2000, 3000] * u.m
    itrs_pos = ITRS(itrs_home.cartesian + offset, obstime=time)

    # Round trip through AltAz
    altaz_frame = AltAz(location=home, obstime=time)
    aa = itrs_pos.transform_to(altaz_frame)
    itrs_back = aa.transform_to(ITRS(obstime=time))

    # Should round-trip to the same position
    assert_allclose(itrs_pos.cartesian.xyz, itrs_back.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS round-trips correctly.
    """
    home = EarthLocation(lon=-45*u.deg, lat=30*u.deg, height=50*u.m)
    time = Time('2019-06-15T18:30:00')

    # Create an ITRS position near the observer
    itrs_home = home.get_itrs(time)
    offset = [5000, -3000, 8000] * u.m
    itrs_pos = ITRS(itrs_home.cartesian + offset, obstime=time)

    # Round trip through HADec
    hadec_frame = HADec(location=home, obstime=time)
    hd = itrs_pos.transform_to(hadec_frame)
    itrs_back = hd.transform_to(ITRS(obstime=time))

    # Should round-trip to the same position
    assert_allclose(itrs_pos.cartesian.xyz, itrs_back.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_observed_different_times():
    """
    Test that ITRS positions are treated as time-invariant when transforming
    to observed frames with different obstimes.

    Since ITRS positions should stay fixed to the Earth, an ITRS position
    transformed to AltAz at different times should give different Az/Alt
    (as the Earth rotates), but when transformed back should give the same
    ITRS position.
    """
    home = EarthLocation(lon=0*u.deg, lat=50*u.deg, height=0*u.m)
    time1 = Time('2020-01-01T00:00:00')
    time2 = Time('2020-01-01T06:00:00')  # 6 hours later

    # Create an ITRS position
    itrs_home = home.get_itrs(time1)
    offset = [10000, 0, 0] * u.m
    itrs_pos = ITRS(itrs_home.cartesian + offset, obstime=time1)

    # Transform to AltAz at two different times
    altaz1 = AltAz(location=home, obstime=time1)
    altaz2 = AltAz(location=home, obstime=time2)

    aa1 = itrs_pos.transform_to(altaz1)
    aa2 = itrs_pos.transform_to(altaz2)

    # The Az/Alt should be different due to Earth's rotation
    # (unless it happens to be at a pole or other special case)
    # For this test, we'll just verify round-tripping works for both
    itrs_back1 = aa1.transform_to(ITRS(obstime=time1))
    itrs_back2 = aa2.transform_to(ITRS(obstime=time2))

    # Both should round-trip to (approximately) the same ITRS position
    assert_allclose(itrs_pos.cartesian.xyz, itrs_back1.cartesian.xyz,
                    atol=1*u.mm)
    assert_allclose(itrs_pos.cartesian.xyz, itrs_back2.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_to_altaz_at_horizon():
    """
    Test transformation of ITRS position to AltAz for an object near the horizon.
    """
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    time = Time('2020-06-01T12:00:00')

    # Get observer ITRS position
    itrs_home = home.get_itrs(time)

    # Create a position roughly east of the observer at same height
    # This is a simplified approach for testing
    east_direction = np.array([1, 0, 0])  # Rough east direction
    horizon_pos = itrs_home.cartesian + 50 * u.km * east_direction

    itrs_horizon = ITRS(horizon_pos, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=home, obstime=time)
    aa = itrs_horizon.transform_to(altaz_frame)

    # The altitude should be relatively low (near horizon)
    # We don't check the exact value as it depends on the geometry
    # Just verify it's below 90 degrees
    assert aa.alt < 90 * u.deg


def test_itrs_observed_with_distance():
    """
    Test that distances are preserved in ITRS <-> Observed transformations.
    """
    home = EarthLocation(lon=15*u.deg, lat=35*u.deg, height=0*u.m)
    time = Time('2021-03-15T09:00:00')

    # Create an ITRS position with a specific distance from observer
    itrs_home = home.get_itrs(time)
    target_distance = 25 * u.km

    # Create a unit vector pointing in some direction and scale it
    direction = np.array([0.5, 0.5, 0.707])  # Roughly upward and north-east
    direction = direction / np.linalg.norm(direction)

    target_pos = itrs_home.cartesian + target_distance * direction
    itrs_target = ITRS(target_pos, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=home, obstime=time)
    aa = itrs_target.transform_to(altaz_frame)

    # Distance should be preserved
    assert_allclose(aa.distance, target_distance, rtol=1e-6)

    # Transform back
    itrs_back = aa.transform_to(ITRS(obstime=time))

    # Compute distance from observer
    distance_back = np.sqrt(np.sum((itrs_back.cartesian.xyz - itrs_home.cartesian.xyz)**2))
    assert_allclose(distance_back, target_distance, rtol=1e-6)


def test_itrs_observed_consistency_with_skycoord():
    """
    Test that the ITRS -> Observed transforms work correctly through SkyCoord.
    """
    home = EarthLocation(lon=120*u.deg, lat=-30*u.deg, height=200*u.m)
    time = Time('2022-08-20T15:30:00')

    # Create ITRS position
    itrs_home = home.get_itrs(time)
    offset = [2000, 3000, 4000] * u.m
    itrs_pos = ITRS(itrs_home.cartesian + offset, obstime=time)

    # Transform using SkyCoord
    sc_itrs = SkyCoord(itrs_pos)
    sc_altaz = sc_itrs.transform_to(AltAz(location=home, obstime=time))

    # Transform directly
    altaz_direct = itrs_pos.transform_to(AltAz(location=home, obstime=time))

    # Results should be identical
    assert_allclose(sc_altaz.alt, altaz_direct.alt)
    assert_allclose(sc_altaz.az, altaz_direct.az)
    assert_allclose(sc_altaz.distance, altaz_direct.distance)
