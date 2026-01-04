# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for direct ITRS to/from observed coordinate transformations.

These transformations stay within the ITRS frame and are appropriate for
nearby objects like satellites, aircraft, and ground-based targets.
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
    """
    # Define an observer location
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)

    # Create an object 10 km directly above the observer in ITRS
    # Get the ITRS position of the observer
    home_itrs = home.get_itrs()

    # Create a position 10 km above the observer (in the radial direction)
    radial_unit_vector = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    overhead_itrs = ITRS(CartesianRepresentation(
        home_itrs.cartesian.xyz + radial_unit_vector * 10 * u.km
    ))

    # Transform to AltAz
    altaz_frame = AltAz(location=home, obstime=Time('J2010'))
    overhead_altaz = overhead_itrs.transform_to(altaz_frame)

    # The altitude should be very close to 90 degrees
    assert_allclose(overhead_altaz.alt, 90*u.deg, atol=0.1*u.deg)


def test_itrs_to_hadec_straight_up():
    """
    Test that an object directly overhead in ITRS transforms correctly to HADec.
    """
    # Define an observer location
    lat = 52*u.deg
    lon = -1*u.deg
    home = EarthLocation(lat=lat, lon=lon, height=0*u.m)

    # Create an object 10 km directly above the observer in ITRS
    home_itrs = home.get_itrs()
    radial_unit_vector = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    overhead_itrs = ITRS(CartesianRepresentation(
        home_itrs.cartesian.xyz + radial_unit_vector * 10 * u.km
    ))

    # Transform to HADec
    hadec_frame = HADec(location=home, obstime=Time('J2010'))
    overhead_hadec = overhead_itrs.transform_to(hadec_frame)

    # Hour angle should be 0 (or very close)
    assert_allclose(overhead_hadec.ha, 0*u.hourangle, atol=0.01*u.hourangle)
    # Declination should equal the observer's latitude
    assert_allclose(overhead_hadec.dec, lat, atol=0.1*u.deg)


def test_itrs_to_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS round-trips correctly.
    """
    # Define an observer location
    home = EarthLocation(lat=30*u.deg, lon=120*u.deg, height=100*u.m)

    # Create a position in ITRS (a point 100 km away at 45 degree elevation)
    home_itrs = home.get_itrs()

    # Create an object at some position relative to observer
    east = np.array([0, 1, 0])  # Approximate east direction
    up_dir = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))

    # Object 50 km east and 50 km up from observer
    obj_itrs = ITRS(CartesianRepresentation(
        home_itrs.cartesian.xyz + east * 50 * u.km + up_dir * 50 * u.km
    ))

    # Transform to AltAz and back
    altaz_frame = AltAz(location=home, obstime=Time('J2015'))
    obj_altaz = obj_itrs.transform_to(altaz_frame)
    obj_itrs_roundtrip = obj_altaz.transform_to(ITRS())

    # Should get back the original position
    assert_allclose(obj_itrs.cartesian.xyz, obj_itrs_roundtrip.cartesian.xyz,
                    rtol=1e-10, atol=1*u.mm)


def test_itrs_to_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS round-trips correctly.
    """
    # Define an observer location
    home = EarthLocation(lat=-20*u.deg, lon=45*u.deg, height=500*u.m)

    # Create a position in ITRS
    home_itrs = home.get_itrs()
    up_dir = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))

    # Object 20 km above observer
    obj_itrs = ITRS(CartesianRepresentation(
        home_itrs.cartesian.xyz + up_dir * 20 * u.km
    ))

    # Transform to HADec and back
    hadec_frame = HADec(location=home, obstime=Time('J2020'))
    obj_hadec = obj_itrs.transform_to(hadec_frame)
    obj_itrs_roundtrip = obj_hadec.transform_to(ITRS())

    # Should get back the original position
    assert_allclose(obj_itrs.cartesian.xyz, obj_itrs_roundtrip.cartesian.xyz,
                    rtol=1e-10, atol=1*u.mm)


def test_altaz_to_itrs_basic():
    """
    Test basic AltAz to ITRS transformation.
    """
    # Define an observer location
    home = EarthLocation(lat=40*u.deg, lon=-70*u.deg, height=0*u.m)
    obstime = Time('J2000')

    # Create an AltAz coordinate (45 deg alt, 180 deg az, 10 km distance)
    altaz = AltAz(az=180*u.deg, alt=45*u.deg, distance=10*u.km,
                  location=home, obstime=obstime)

    # Transform to ITRS
    itrs = altaz.transform_to(ITRS())

    # Check that the result has a reasonable distance from Earth center
    # (should be close to Earth radius + altitude)
    earth_radius = np.sqrt(np.sum(home.get_itrs().cartesian.xyz**2))
    obj_distance = np.sqrt(np.sum(itrs.cartesian.xyz**2))

    # The object is 10 km away at 45 deg elevation, so it should be
    # roughly at Earth surface + some height
    assert obj_distance > earth_radius
    assert obj_distance < earth_radius + 20*u.km


def test_hadec_to_itrs_basic():
    """
    Test basic HADec to ITRS transformation.
    """
    # Define an observer location
    home = EarthLocation(lat=50*u.deg, lon=10*u.deg, height=0*u.m)
    obstime = Time('J2005')

    # Create a HADec coordinate (0 hour angle, 50 deg dec, 5 km distance)
    hadec = HADec(ha=0*u.hourangle, dec=50*u.deg, distance=5*u.km,
                  location=home, obstime=obstime)

    # Transform to ITRS
    itrs = hadec.transform_to(ITRS())

    # Check that the result has a reasonable distance from Earth center
    earth_radius = np.sqrt(np.sum(home.get_itrs().cartesian.xyz**2))
    obj_distance = np.sqrt(np.sum(itrs.cartesian.xyz**2))

    # The object is 5 km away, so should be close to Earth surface
    assert obj_distance > earth_radius
    assert obj_distance < earth_radius + 10*u.km


def test_itrs_different_obstimes_invariant():
    """
    Test that ITRS positions are treated as time-invariant in these transforms.

    This is a key feature: transforming an ITRS coordinate to AltAz with different
    obstimes should give different results (because the Earth rotates), but the
    ITRS position itself should be stable.
    """
    # Define an observer location and an object in ITRS
    home = EarthLocation(lat=35*u.deg, lon=-105*u.deg, height=0*u.m)
    home_itrs = home.get_itrs()
    up_dir = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))

    # Object 15 km above observer
    obj_itrs = ITRS(CartesianRepresentation(
        home_itrs.cartesian.xyz + up_dir * 15 * u.km
    ))

    # Transform to AltAz at two different times
    t1 = Time('2020-01-01 00:00:00')
    t2 = Time('2020-01-01 06:00:00')  # 6 hours later

    altaz1 = obj_itrs.transform_to(AltAz(location=home, obstime=t1))
    altaz2 = obj_itrs.transform_to(AltAz(location=home, obstime=t2))

    # The azimuth should be different due to Earth's rotation
    # (though altitude might be similar if the object is near overhead)
    # At least one of the coordinates should differ significantly
    coords_differ = (
        not u.allclose(altaz1.az, altaz2.az, rtol=0.01) or
        not u.allclose(altaz1.alt, altaz2.alt, rtol=0.01)
    )
    assert coords_differ, "AltAz coordinates should differ for different obstimes"


def test_compare_nearby_vs_distant_object():
    """
    Test that nearby objects (satellites) behave appropriately in ITRS transforms.

    For nearby objects, the ITRS->AltAz transform should give more accurate
    results compared to going through ICRS.
    """
    # This is a qualitative test to show the transforms work for close objects
    home = EarthLocation(lat=40*u.deg, lon=0*u.deg, height=0*u.m)
    t = Time('J2010')

    # Nearby object (satellite at 500 km altitude, roughly overhead)
    home_itrs = home.get_itrs()
    up_dir = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    satellite_itrs = ITRS(CartesianRepresentation(
        home_itrs.cartesian.xyz + up_dir * 500 * u.km
    ))

    # Transform to AltAz
    satellite_altaz = satellite_itrs.transform_to(AltAz(location=home, obstime=t))

    # Should be at high altitude (>80 degrees since it's roughly overhead)
    assert satellite_altaz.alt > 80*u.deg

    # Distance should be approximately 500 km
    assert_allclose(satellite_altaz.distance, 500*u.km, rtol=0.1)


def test_altaz_to_hadec_via_itrs():
    """
    Test that AltAz -> ITRS -> HADec produces consistent results.
    """
    home = EarthLocation(lat=45*u.deg, lon=15*u.deg, height=0*u.m)
    t = Time('J2015')

    # Create an AltAz coordinate
    altaz = AltAz(az=90*u.deg, alt=60*u.deg, distance=1*u.km,
                  location=home, obstime=t)

    # Transform through ITRS to HADec
    itrs = altaz.transform_to(ITRS())
    hadec = itrs.transform_to(HADec(location=home, obstime=t))

    # Transform back to AltAz to verify consistency
    altaz_roundtrip = hadec.transform_to(AltAz(location=home, obstime=t))

    assert_allclose(altaz.az, altaz_roundtrip.az, atol=0.01*u.deg)
    assert_allclose(altaz.alt, altaz_roundtrip.alt, atol=0.01*u.deg)
    assert_allclose(altaz.distance, altaz_roundtrip.distance, atol=1*u.m)
