# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to observed frame transformations.

These transformations are designed for nearby terrestrial objects (satellites,
airplanes, mountains, buildings) where staying within the ITRS avoids issues
with geocentric vs topocentric aberration.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec, SkyCoord


def test_itrs_to_altaz_basic():
    """
    Test basic ITRS to AltAz transformation.
    """
    # Define observer location
    location = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00', scale='utc')

    # Create an ITRS coordinate (a point above the observer)
    # At latitude 45deg, we expect the local zenith to be at
    # ITRS direction (0, cos(45), sin(45)) from Earth center
    height_above_ground = 1000 * u.m
    observer_itrs = location.get_itrs(obstime)

    # Point directly overhead in ITRS
    zenith_offset = height_above_ground * np.array([0,
                                                     np.cos(np.radians(45)),
                                                     np.sin(np.radians(45))])
    overhead_itrs = ITRS(observer_itrs.cartesian + zenith_offset, obstime=obstime)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=obstime, location=location)
    overhead_altaz = overhead_itrs.transform_to(altaz_frame)

    # Should be at altitude = 90 degrees (straight up)
    assert_allclose(overhead_altaz.alt, 90*u.deg, atol=0.1*u.deg)


def test_itrs_to_hadec_basic():
    """
    Test basic ITRS to HADec transformation.
    """
    # Define observer location
    location = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00', scale='utc')

    # Create an ITRS coordinate (a point above the observer)
    height_above_ground = 1000 * u.m
    observer_itrs = location.get_itrs(obstime)

    # Point directly overhead in ITRS
    zenith_offset = height_above_ground * np.array([0,
                                                     np.cos(np.radians(45)),
                                                     np.sin(np.radians(45))])
    overhead_itrs = ITRS(observer_itrs.cartesian + zenith_offset, obstime=obstime)

    # Transform to HADec
    hadec_frame = HADec(obstime=obstime, location=location)
    overhead_hadec = overhead_itrs.transform_to(hadec_frame)

    # Should be at dec = latitude, ha = 0
    assert_allclose(overhead_hadec.dec, 45*u.deg, atol=0.1*u.deg)
    assert_allclose(overhead_hadec.ha, 0*u.hourangle, atol=0.01*u.hourangle)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS roundtrip works correctly.
    """
    location = EarthLocation(lat=30*u.deg, lon=-90*u.deg, height=0*u.m)
    obstime = Time('2020-06-15T12:00:00', scale='utc')

    # Create an ITRS coordinate
    observer_itrs = location.get_itrs(obstime)
    offset = 5000 * u.m * np.array([0.6, 0.5, 0.5625])  # arbitrary direction
    target_itrs = ITRS(observer_itrs.cartesian + offset, obstime=obstime)

    # Transform to AltAz and back
    altaz_frame = AltAz(obstime=obstime, location=location)
    target_altaz = target_itrs.transform_to(altaz_frame)
    roundtrip_itrs = target_altaz.transform_to(ITRS(obstime=obstime))

    # Check roundtrip accuracy
    assert_allclose(target_itrs.cartesian.xyz, roundtrip_itrs.cartesian.xyz,
                   rtol=1e-10, atol=1e-5*u.m)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS roundtrip works correctly.
    """
    location = EarthLocation(lat=-20*u.deg, lon=135*u.deg, height=0*u.m)
    obstime = Time('2021-03-21T18:00:00', scale='utc')

    # Create an ITRS coordinate
    observer_itrs = location.get_itrs(obstime)
    offset = 10000 * u.m * np.array([0.5, 0.5, 0.7071])  # arbitrary direction
    target_itrs = ITRS(observer_itrs.cartesian + offset, obstime=obstime)

    # Transform to HADec and back
    hadec_frame = HADec(obstime=obstime, location=location)
    target_hadec = target_itrs.transform_to(hadec_frame)
    roundtrip_itrs = target_hadec.transform_to(ITRS(obstime=obstime))

    # Check roundtrip accuracy
    assert_allclose(target_itrs.cartesian.xyz, roundtrip_itrs.cartesian.xyz,
                   rtol=1e-10, atol=1e-5*u.m)


def test_itrs_time_invariance():
    """
    Test that ITRS positions are treated as time-invariant.

    When transforming ITRS to AltAz/HADec, the ITRS position should not
    change based on the obstime of the output frame.
    """
    location = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)
    obstime1 = Time('2020-01-01T00:00:00', scale='utc')
    obstime2 = Time('2020-01-01T12:00:00', scale='utc')  # 12 hours later

    # Create an ITRS coordinate at time1
    observer_itrs = location.get_itrs(obstime1)
    offset = 1000 * u.m * np.array([0, np.cos(np.radians(45)), np.sin(np.radians(45))])
    target_itrs = ITRS(observer_itrs.cartesian + offset, obstime=obstime1)

    # Transform to AltAz at two different times
    # Since we're treating ITRS as time-invariant, the topocentric
    # representation should only change due to Earth's rotation
    altaz_frame1 = AltAz(obstime=obstime1, location=location)
    altaz_frame2 = AltAz(obstime=obstime2, location=location)

    target_altaz1 = target_itrs.transform_to(altaz_frame1)
    target_altaz2 = target_itrs.transform_to(altaz_frame2)

    # The altitude should be the same (object stays overhead)
    # but azimuth might differ slightly due to polar motion effects
    assert_allclose(target_altaz1.alt, target_altaz2.alt, atol=1*u.deg)


def test_satellite_tracking():
    """
    Test a realistic satellite tracking scenario.

    This simulates tracking a satellite (or airplane) from the ground,
    which is the primary use case for these direct transformations.
    """
    # Observer at Greenwhich
    location = EarthLocation(lat=51.5*u.deg, lon=0*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00', scale='utc')

    # Satellite at 400 km altitude, directly overhead
    observer_itrs = location.get_itrs(obstime)
    satellite_height = 400 * u.km

    # Direction to zenith in ITRS
    lat_rad = np.radians(51.5)
    zenith_direction = np.array([0, np.cos(lat_rad), np.sin(lat_rad)])
    satellite_offset = satellite_height * zenith_direction

    satellite_itrs = ITRS(observer_itrs.cartesian + satellite_offset, obstime=obstime)

    # Transform to AltAz
    altaz = satellite_itrs.transform_to(AltAz(obstime=obstime, location=location))

    # Should be at high altitude (near zenith)
    assert altaz.alt > 85*u.deg

    # Distance should be approximately the height above ground
    assert_allclose(altaz.distance, satellite_height, rtol=0.01)


def test_comparison_with_cirs_for_nearby_object():
    """
    Test that for a nearby terrestrial object, the direct ITRS transformation
    gives sensible results.

    This is a basic sanity check - we're not comparing to ICRS transform
    since that's precisely the issue we're trying to avoid for nearby objects.
    """
    location = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=100*u.m)
    obstime = Time('2020-07-04T12:00:00', scale='utc')

    # A point 10 km away horizontally, 1 km above ground
    observer_itrs = location.get_itrs(obstime)
    # Rough approximation: move 10 km east and 1 km up
    offset = np.array([10000, 0, 1000]) * u.m
    target_itrs = ITRS(observer_itrs.cartesian + offset, obstime=obstime)

    # Transform to AltAz
    altaz = target_itrs.transform_to(AltAz(obstime=obstime, location=location))

    # Should have positive altitude but not too high
    assert altaz.alt > 0*u.deg
    assert altaz.alt < 20*u.deg  # rough sanity check

    # Distance should be close to sqrt(10^2 + 1^2) ≈ 10.05 km
    expected_distance = np.sqrt(10**2 + 1**2) * u.km
    assert_allclose(altaz.distance, expected_distance, rtol=0.1)


def test_altaz_hadec_consistency():
    """
    Test that AltAz and HADec give consistent results.

    For a given ITRS position, we can transform to both AltAz and HADec,
    then use the standard conversion between them to verify consistency.
    """
    location = EarthLocation(lat=35*u.deg, lon=140*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00', scale='utc')

    # Create an ITRS coordinate
    observer_itrs = location.get_itrs(obstime)
    offset = 2000 * u.m * np.array([0.5, 0.5, 0.7071])
    target_itrs = ITRS(observer_itrs.cartesian + offset, obstime=obstime)

    # Transform to both AltAz and HADec
    altaz = target_itrs.transform_to(AltAz(obstime=obstime, location=location))
    hadec = target_itrs.transform_to(HADec(obstime=obstime, location=location))

    # Convert HADec to AltAz using spherical trigonometry
    # This is a basic sanity check
    import erfa
    az, el = erfa.hd2ae(hadec.ha.to_value(u.radian),
                       hadec.dec.to_value(u.radian),
                       location.lat.to_value(u.radian))

    assert_allclose(altaz.az.radian, az, rtol=1e-10, atol=1e-10)
    assert_allclose(altaz.alt.radian, el, rtol=1e-10, atol=1e-10)


def test_multiple_targets():
    """
    Test transformation of multiple targets at once (array input).
    """
    location = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00', scale='utc')

    observer_itrs = location.get_itrs(obstime)

    # Create multiple ITRS coordinates
    n_targets = 10
    offsets = np.random.randn(n_targets, 3) * 1000 * u.m

    targets_itrs = ITRS(observer_itrs.cartesian + offsets, obstime=obstime)

    # Transform all at once
    altaz_frame = AltAz(obstime=obstime, location=location)
    targets_altaz = targets_itrs.transform_to(altaz_frame)

    # Basic sanity checks
    assert len(targets_altaz) == n_targets
    assert targets_altaz.alt.shape == (n_targets,)
    assert targets_altaz.az.shape == (n_targets,)
