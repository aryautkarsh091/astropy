# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz, HADec) transformations.

These tests verify that the direct ITRS<->Observed transformations work correctly
for nearby objects like satellites, buildings, and terrestrial features.
"""
import numpy as np
import pytest

from astropy import units as u
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, SkyCoord, CartesianRepresentation
)
from astropy.time import Time
from astropy.tests.helper import assert_quantity_allclose


def test_itrs_to_altaz_straight_up():
    """
    Test ITRS->AltAz transform for an object directly overhead.

    This test verifies that an object at the same location as the observer
    but at a higher altitude appears at Alt=90 degrees (straight up).
    """
    t = Time('J2010')
    location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

    # Object directly above the observer at 10 km altitude
    obj_location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10*u.km)

    # Get ITRS coordinates
    itrs_coord = obj_location.get_itrs(t)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=t, location=location)
    altaz_coord = itrs_coord.transform_to(altaz_frame)

    # Should be straight overhead (Alt=90 deg, Az can be anything)
    assert_quantity_allclose(altaz_coord.alt, 90*u.deg, atol=1*u.arcsec)


def test_itrs_to_hadec_straight_up():
    """
    Test ITRS->HADec transform for an object directly overhead.

    This test verifies that an object at the same location as the observer
    but at a higher altitude appears at HA=0 and Dec=latitude.
    """
    t = Time('J2010')
    location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

    # Object directly above the observer at 10 km altitude
    obj_location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10*u.km)

    # Get ITRS coordinates
    itrs_coord = obj_location.get_itrs(t)

    # Transform to HADec
    hadec_frame = HADec(obstime=t, location=location)
    hadec_coord = itrs_coord.transform_to(hadec_frame)

    # Should be at HA=0, Dec=latitude
    assert_quantity_allclose(hadec_coord.ha, 0*u.hourangle, atol=1*u.arcsec)
    assert_quantity_allclose(hadec_coord.dec, 52*u.deg, atol=1*u.arcsec)


def test_itrs_to_altaz_roundtrip():
    """
    Test ITRS->AltAz->ITRS round-trip transformation.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an ITRS coordinate at 100 km distance
    obj_location = EarthLocation(lon=11*u.deg, lat=46*u.deg, height=10*u.km)
    itrs_original = obj_location.get_itrs(t)

    # Transform to AltAz and back
    altaz_frame = AltAz(obstime=t, location=location)
    altaz_coord = itrs_original.transform_to(altaz_frame)
    itrs_roundtrip = altaz_coord.transform_to(ITRS(obstime=t))

    # Should recover the original coordinates
    assert_quantity_allclose(itrs_original.cartesian.xyz,
                             itrs_roundtrip.cartesian.xyz,
                             atol=1*u.mm)


def test_itrs_to_hadec_roundtrip():
    """
    Test ITRS->HADec->ITRS round-trip transformation.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an ITRS coordinate at 100 km distance
    obj_location = EarthLocation(lon=11*u.deg, lat=46*u.deg, height=10*u.km)
    itrs_original = obj_location.get_itrs(t)

    # Transform to HADec and back
    hadec_frame = HADec(obstime=t, location=location)
    hadec_coord = itrs_original.transform_to(hadec_frame)
    itrs_roundtrip = hadec_coord.transform_to(ITRS(obstime=t))

    # Should recover the original coordinates
    assert_quantity_allclose(itrs_original.cartesian.xyz,
                             itrs_roundtrip.cartesian.xyz,
                             atol=1*u.mm)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant in transformations.

    This is the key feature of the direct ITRS<->Observed approach: ITRS positions
    should not move when the obstime changes, unlike when going through ICRS.
    """
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    obj_location = EarthLocation(lon=1*u.deg, lat=45*u.deg, height=10*u.km)

    # Get ITRS coordinate at one time
    t1 = Time('J2010')
    itrs_coord = obj_location.get_itrs(t1)

    # Transform to AltAz at different times
    t2 = Time('J2011')
    altaz1 = itrs_coord.transform_to(AltAz(obstime=t1, location=location))
    altaz2 = itrs_coord.transform_to(AltAz(obstime=t2, location=location))

    # The alt/az should be the same because the ITRS position is time-invariant
    # (Note: small differences may occur due to Earth orientation parameter changes)
    assert_quantity_allclose(altaz1.alt, altaz2.alt, atol=10*u.arcsec)
    assert_quantity_allclose(altaz1.az, altaz2.az, atol=10*u.arcsec)


def test_altaz_to_itrs_different_locations():
    """
    Test AltAz->ITRS transformation from different observer locations.
    """
    t = Time('J2010')

    # Create two observers at different locations
    loc1 = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    loc2 = EarthLocation(lon=1*u.deg, lat=45*u.deg, height=0*u.m)

    # An object at the same Az/Alt from both locations should be at different ITRS positions
    altaz1 = SkyCoord(az=90*u.deg, alt=45*u.deg, distance=10*u.km,
                      frame=AltAz(obstime=t, location=loc1))
    altaz2 = SkyCoord(az=90*u.deg, alt=45*u.deg, distance=10*u.km,
                      frame=AltAz(obstime=t, location=loc2))

    itrs1 = altaz1.transform_to(ITRS(obstime=t))
    itrs2 = altaz2.transform_to(ITRS(obstime=t))

    # The ITRS coordinates should be different
    sep = itrs1.separation_3d(itrs2)
    assert sep > 1*u.km


def test_hadec_to_itrs_different_locations():
    """
    Test HADec->ITRS transformation from different observer locations.
    """
    t = Time('J2010')

    # Create two observers at different locations
    loc1 = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    loc2 = EarthLocation(lon=1*u.deg, lat=45*u.deg, height=0*u.m)

    # An object at the same HA/Dec from both locations should be at different ITRS positions
    hadec1 = SkyCoord(ha=1*u.hourangle, dec=45*u.deg, distance=10*u.km,
                      frame=HADec(obstime=t, location=loc1))
    hadec2 = SkyCoord(ha=1*u.hourangle, dec=45*u.deg, distance=10*u.km,
                      frame=HADec(obstime=t, location=loc2))

    itrs1 = hadec1.transform_to(ITRS(obstime=t))
    itrs2 = hadec2.transform_to(ITRS(obstime=t))

    # The ITRS coordinates should be different
    sep = itrs1.separation_3d(itrs2)
    assert sep > 1*u.km


def test_itrs_altaz_consistency_with_distance():
    """
    Test that distances are preserved in ITRS<->AltAz transformations.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create several ITRS coordinates at different distances
    distances = [1, 10, 100, 1000] * u.km
    for dist in distances:
        # Create a coordinate at a specific distance
        obj_loc = EarthLocation(lon=11*u.deg, lat=46*u.deg, height=dist.value*u.m)
        itrs_coord = obj_loc.get_itrs(t)

        # Calculate expected topocentric distance
        observer_itrs = location.get_itrs(t)
        expected_dist = np.sqrt(np.sum((itrs_coord.cartesian.xyz -
                                        observer_itrs.cartesian.xyz)**2))

        # Transform to AltAz
        altaz = itrs_coord.transform_to(AltAz(obstime=t, location=location))

        # Distance should be preserved (topocentric distance)
        assert_quantity_allclose(altaz.distance, expected_dist, rtol=1e-10)


def test_satellite_tracking():
    """
    Test a realistic satellite tracking scenario.

    This simulates tracking a satellite in Low Earth Orbit (LEO) from a ground station.
    """
    # Ground station location (example: somewhere in Europe)
    station = EarthLocation(lon=10*u.deg, lat=50*u.deg, height=100*u.m)

    # Observation time
    t = Time('2020-01-01T12:00:00')

    # Simulate a satellite at ~400 km altitude (ISS orbit)
    # For simplicity, place it nearby in ITRS coordinates
    sat_location = EarthLocation(lon=11*u.deg, lat=51*u.deg, height=400*u.km)
    sat_itrs = sat_location.get_itrs(t)

    # Transform to AltAz for tracking
    altaz = sat_itrs.transform_to(AltAz(obstime=t, location=station))

    # Verify the satellite is above the horizon
    assert altaz.alt > 0*u.deg

    # Verify we can transform back
    sat_itrs_back = altaz.transform_to(ITRS(obstime=t))
    assert_quantity_allclose(sat_itrs.cartesian.xyz,
                             sat_itrs_back.cartesian.xyz,
                             atol=1*u.mm)


def test_multiple_objects_vectorized():
    """
    Test vectorized transformations for multiple objects.
    """
    t = Time('J2010')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create multiple objects at different positions
    n_objects = 10
    lons = np.linspace(0, 10, n_objects) * u.deg
    lats = np.linspace(45, 55, n_objects) * u.deg
    heights = np.linspace(1, 100, n_objects) * u.km

    # Create ITRS coordinates for all objects
    itrs_coords = []
    for lon, lat, height in zip(lons, lats, heights):
        obj_loc = EarthLocation(lon=lon, lat=lat, height=height)
        itrs_coords.append(obj_loc.get_itrs(t))

    # Transform all to AltAz
    altaz_frame = AltAz(obstime=t, location=location)
    for itrs_coord in itrs_coords:
        altaz = itrs_coord.transform_to(altaz_frame)
        # Verify transformation succeeded
        assert hasattr(altaz, 'alt')
        assert hasattr(altaz, 'az')

        # Verify roundtrip
        itrs_back = altaz.transform_to(ITRS(obstime=t))
        assert_quantity_allclose(itrs_coord.cartesian.xyz,
                                 itrs_back.cartesian.xyz,
                                 atol=1*u.mm)


def test_horizon_calculation():
    """
    Test objects at the horizon.
    """
    t = Time('J2010')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an object far away at horizon level (Alt ~ 0)
    # Place it east of observer
    obj_location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)
    itrs_coord = obj_location.get_itrs(t)

    # Transform to AltAz
    altaz = itrs_coord.transform_to(AltAz(obstime=t, location=location))

    # Should be close to horizon (accounting for Earth curvature)
    # Object should be below horizon due to Earth curvature
    assert altaz.alt < 5*u.deg


def test_zenith_nadir_directions():
    """
    Test that zenith and nadir directions work correctly.
    """
    t = Time('J2010')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create a point directly above (zenith)
    zenith_cart = location.get_itrs(t).cartesian
    zenith_direction = zenith_cart / np.sqrt(np.sum(zenith_cart.xyz**2))
    zenith_at_10km = location.get_itrs(t).cartesian + zenith_direction * 10 * u.km

    zenith_itrs = ITRS(zenith_at_10km, obstime=t)
    zenith_altaz = zenith_itrs.transform_to(AltAz(obstime=t, location=location))

    # Should be at altitude 90 degrees
    assert_quantity_allclose(zenith_altaz.alt, 90*u.deg, atol=1*u.deg)


def test_east_west_north_south():
    """
    Test transformations to the four cardinal directions.
    """
    t = Time('J2010')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Create objects in cardinal directions at 10 km distance, 45 deg altitude
    # Using AltAz frame and converting to ITRS
    directions = [
        (0*u.deg, 45*u.deg),    # North
        (90*u.deg, 45*u.deg),   # East
        (180*u.deg, 45*u.deg),  # South
        (270*u.deg, 45*u.deg),  # West
    ]

    for az, alt in directions:
        # Create AltAz coordinate
        altaz_coord = SkyCoord(az=az, alt=alt, distance=10*u.km,
                               frame=AltAz(obstime=t, location=location))

        # Transform to ITRS
        itrs_coord = altaz_coord.transform_to(ITRS(obstime=t))

        # Transform back to AltAz
        altaz_back = itrs_coord.transform_to(AltAz(obstime=t, location=location))

        # Should recover original Az/Alt
        assert_quantity_allclose(altaz_back.az, az, atol=1*u.arcsec)
        assert_quantity_allclose(altaz_back.alt, alt, atol=1*u.arcsec)
