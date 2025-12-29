# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz/HADec) transformations.

These tests verify that the direct ITRS<->AltAz and ITRS<->HADec transformations
work correctly for nearby objects (satellites, aircraft, buildings, etc.) that
are fixed or nearly fixed to Earth's surface.
"""
import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation
)


def test_itrs_to_altaz_straight_up():
    """
    Test that an object directly overhead in ITRS transforms to Alt=90 in AltAz.

    This tests the simplest case: an object at a location directly above the
    observer should have altitude of 90 degrees.
    """
    t = Time('J2010')
    location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

    # Create a point 10 km directly above the observer in ITRS
    obs_itrs = location.get_itrs(t)
    # Add 10 km in the direction of the local vertical (radial direction)
    overhead_itrs = ITRS(obs_itrs.cartesian + 10*u.km * obs_itrs.cartesian / obs_itrs.cartesian.norm(),
                         obstime=t)

    # Transform to AltAz
    overhead_altaz = overhead_itrs.transform_to(AltAz(obstime=t, location=location))

    # Should be at altitude 90 degrees (straight up)
    assert_allclose(overhead_altaz.alt, 90*u.deg, atol=0.01*u.deg)
    # Distance should be approximately 10 km
    assert_allclose(overhead_altaz.distance, 10*u.km, atol=1*u.m)


def test_itrs_to_hadec_straight_up():
    """
    Test that an object directly overhead in ITRS transforms correctly to HADec.

    An object straight overhead should have HA=0 and Dec equal to the observer's
    latitude.
    """
    t = Time('J2010')
    lat = 52*u.deg
    location = EarthLocation(lon=-1*u.deg, lat=lat, height=0*u.m)

    # Create a point 10 km directly above the observer in ITRS
    obs_itrs = location.get_itrs(t)
    overhead_itrs = ITRS(obs_itrs.cartesian + 10*u.km * obs_itrs.cartesian / obs_itrs.cartesian.norm(),
                         obstime=t)

    # Transform to HADec
    overhead_hadec = overhead_itrs.transform_to(HADec(obstime=t, location=location))

    # Should have HA = 0 (on the meridian)
    assert_allclose(overhead_hadec.ha, 0*u.hourangle, atol=0.01*u.deg)
    # Dec should equal the observer's latitude
    assert_allclose(overhead_hadec.dec, lat, atol=0.01*u.deg)
    # Distance should be approximately 10 km
    assert_allclose(overhead_hadec.distance, 10*u.km, atol=1*u.m)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS roundtrip preserves coordinates.
    """
    t = Time('J2010')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an ITRS coordinate for a point 100 km away
    obs_itrs = location.get_itrs(t)
    # Point offset by 100 km in x and y directions
    offset = CartesianRepresentation(100*u.km, 100*u.km, 10*u.km)
    test_itrs = ITRS(obs_itrs.cartesian + offset, obstime=t)

    # Transform to AltAz and back
    test_altaz = test_itrs.transform_to(AltAz(obstime=t, location=location))
    roundtrip_itrs = test_altaz.transform_to(ITRS(obstime=t))

    # Should get back to the original position
    assert_allclose(roundtrip_itrs.cartesian.xyz, test_itrs.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS roundtrip preserves coordinates.
    """
    t = Time('J2010')
    location = EarthLocation(lon=30*u.deg, lat=-20*u.deg, height=0*u.m)

    # Create an ITRS coordinate for a point 50 km away
    obs_itrs = location.get_itrs(t)
    offset = CartesianRepresentation(50*u.km, -30*u.km, 20*u.km)
    test_itrs = ITRS(obs_itrs.cartesian + offset, obstime=t)

    # Transform to HADec and back
    test_hadec = test_itrs.transform_to(HADec(obstime=t, location=location))
    roundtrip_itrs = test_hadec.transform_to(ITRS(obstime=t))

    # Should get back to the original position
    assert_allclose(roundtrip_itrs.cartesian.xyz, test_itrs.cartesian.xyz,
                    atol=1*u.mm)


def test_altaz_hadec_via_itrs():
    """
    Test transforming between AltAz and HADec via ITRS.

    This tests the loopback transformation AltAz -> ITRS -> HADec.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100*u.m)

    # Create an AltAz coordinate
    altaz = AltAz(az=180*u.deg, alt=45*u.deg, distance=1000*u.m,
                  obstime=t, location=location)

    # Transform through ITRS to HADec
    hadec = altaz.transform_to(HADec(obstime=t, location=location))

    # Transform back to AltAz
    altaz_back = hadec.transform_to(AltAz(obstime=t, location=location))

    # Should match the original
    assert_allclose(altaz_back.az, altaz.az, atol=0.1*u.arcsec)
    assert_allclose(altaz_back.alt, altaz.alt, atol=0.1*u.arcsec)
    assert_allclose(altaz_back.distance, altaz.distance, atol=1*u.mm)


def test_multiple_locations():
    """
    Test that transforms work correctly for multiple observer locations.
    """
    t = Time('J2010')

    # Multiple locations
    locations = [
        EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.m),
        EarthLocation(lon=45*u.deg, lat=45*u.deg, height=0*u.m),
        EarthLocation(lon=-120*u.deg, lat=37*u.deg, height=0*u.m),
        EarthLocation(lon=180*u.deg, lat=-45*u.deg, height=0*u.m),
    ]

    for location in locations:
        # Create a point overhead
        obs_itrs = location.get_itrs(t)
        overhead_itrs = ITRS(obs_itrs.cartesian + 5*u.km * obs_itrs.cartesian / obs_itrs.cartesian.norm(),
                             obstime=t)

        # Transform to AltAz
        overhead_altaz = overhead_itrs.transform_to(AltAz(obstime=t, location=location))

        # Should be at altitude 90 degrees
        assert_allclose(overhead_altaz.alt, 90*u.deg, atol=0.01*u.deg)


def test_time_invariance():
    """
    Test that ITRS positions are treated as time-invariant.

    Since ITRS coordinates represent positions fixed to Earth, transforming
    to AltAz at different times should give the same topocentric offset,
    just with different obstimes.
    """
    t1 = Time('J2010')
    t2 = Time('J2015')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an ITRS coordinate (fixed to Earth)
    obs_itrs = location.get_itrs(t1)
    test_point = ITRS(obs_itrs.cartesian + CartesianRepresentation(10*u.km, 20*u.km, 5*u.km),
                      obstime=t1)

    # Transform to AltAz at two different times
    # Note: We use the same ITRS coordinate (which represents a fixed Earth location)
    # but transform to AltAz frames at different obstimes
    altaz1 = test_point.transform_to(AltAz(obstime=t1, location=location))
    altaz2 = test_point.transform_to(AltAz(obstime=t2, location=location))

    # The topocentric direction (Alt/Az) should be identical because the
    # object is fixed to Earth and so is the observer
    # (The transformation doesn't account for Earth's orbit, which is correct
    # for objects fixed to Earth's surface)
    assert_allclose(altaz1.az, altaz2.az, atol=0.1*u.arcsec)
    assert_allclose(altaz1.alt, altaz2.alt, atol=0.1*u.arcsec)
    assert_allclose(altaz1.distance, altaz2.distance, atol=1*u.mm)


def test_cardinal_directions():
    """
    Test objects at cardinal directions from the observer.

    This verifies that the geometric transformations correctly handle
    objects at North, South, East, and West.
    """
    t = Time('J2010')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Get observer's ITRS position
    obs_itrs = location.get_itrs(t)

    # We'll create test points at roughly cardinal directions
    # by offsetting in local coordinates
    test_distance = 10*u.km
    test_altitude = 30*u.deg  # elevation above horizon

    # These are approximate - we're testing the transform works, not that
    # we get exact cardinal directions
    test_cases = [
        (0*u.deg, test_altitude, "North"),
        (90*u.deg, test_altitude, "East"),
        (180*u.deg, test_altitude, "South"),
        (270*u.deg, test_altitude, "West"),
    ]

    for target_az, target_alt, direction in test_cases:
        # Create point in AltAz
        altaz = AltAz(az=target_az, alt=target_alt, distance=test_distance,
                      obstime=t, location=location)

        # Convert to ITRS and back to AltAz
        itrs = altaz.transform_to(ITRS(obstime=t))
        altaz_back = itrs.transform_to(AltAz(obstime=t, location=location))

        # Should get back the same direction
        assert_allclose(altaz_back.az, target_az, atol=0.1*u.arcsec,
                        err_msg=f"Failed for {direction}")
        assert_allclose(altaz_back.alt, target_alt, atol=0.1*u.arcsec,
                        err_msg=f"Failed for {direction}")
        assert_allclose(altaz_back.distance, test_distance, atol=1*u.mm,
                        err_msg=f"Failed for {direction}")


def test_horizon_cases():
    """
    Test objects at the horizon (altitude = 0).
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=40*u.deg, height=0*u.m)

    # Object at horizon in various azimuthal directions
    for az in [0, 45, 90, 135, 180, 225, 270, 315] * u.deg:
        altaz = AltAz(az=az, alt=0*u.deg, distance=10*u.km,
                      obstime=t, location=location)

        # Transform through ITRS and back
        itrs = altaz.transform_to(ITRS(obstime=t))
        altaz_back = itrs.transform_to(AltAz(obstime=t, location=location))

        assert_allclose(altaz_back.az, az, atol=0.1*u.arcsec)
        assert_allclose(altaz_back.alt, 0*u.deg, atol=0.1*u.arcsec)
        assert_allclose(altaz_back.distance, 10*u.km, atol=1*u.mm)


def test_different_obstimes_in_frames():
    """
    Test that transformations handle different obstimes correctly.

    The key behavior: ITRS coordinates are treated as fixed to Earth,
    so the obstime in the target frame is simply adopted.
    """
    t1 = Time('J2000')
    t2 = Time('J2020')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create ITRS coordinate with obstime t1
    obs_itrs = location.get_itrs(t1)
    test_itrs = ITRS(obs_itrs.cartesian + CartesianRepresentation(1*u.km, 2*u.km, 3*u.km),
                     obstime=t1)

    # Transform to AltAz with obstime t2
    altaz = test_itrs.transform_to(AltAz(obstime=t2, location=location))

    # The resulting AltAz should have obstime t2
    assert altaz.obstime == t2

    # Transform back to ITRS (default obstime)
    itrs_back = altaz.transform_to(ITRS())

    # Should recover the same position
    assert_allclose(itrs_back.cartesian.xyz, test_itrs.cartesian.xyz, atol=1*u.mm)


def test_array_inputs():
    """
    Test that transformations work with array inputs.
    """
    t = Time('J2010')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create array of AltAz coordinates
    n_points = 10
    az = np.linspace(0, 360, n_points) * u.deg
    alt = np.linspace(0, 90, n_points) * u.deg
    distance = np.ones(n_points) * 1000 * u.m

    altaz_array = AltAz(az=az, alt=alt, distance=distance,
                        obstime=t, location=location)

    # Transform to ITRS and back
    itrs_array = altaz_array.transform_to(ITRS(obstime=t))
    altaz_back = itrs_array.transform_to(AltAz(obstime=t, location=location))

    # Should match original
    assert_allclose(altaz_back.az, az, atol=0.1*u.arcsec)
    assert_allclose(altaz_back.alt, alt, atol=0.1*u.arcsec)
    assert_allclose(altaz_back.distance, distance, atol=1*u.mm)
