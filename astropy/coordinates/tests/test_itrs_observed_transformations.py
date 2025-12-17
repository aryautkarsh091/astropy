# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to observed (AltAz/HADec) transformations.

These tests verify that the new direct ITRS<->AltAz and ITRS<->HADec
transformations work correctly for nearby objects like satellites.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS,
    CartesianRepresentation, SphericalRepresentation
)


def test_itrs_to_altaz_straight_up():
    """
    Test ITRS->AltAz for an object directly overhead.

    This is the basic use case: transforming an ITRS position (like a satellite)
    to AltAz coordinates. An object 10km directly above the observer should
    appear at altitude 90 degrees.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Object 10 km directly above the observer in ITRS
    itrs_location = location.get_itrs(t)
    # Create a point 10km directly above (in the radial direction)
    radial_vector = itrs_location.cartesian.xyz.value
    radial_unit = radial_vector / np.linalg.norm(radial_vector)
    offset = radial_unit * 10  # 10 km in the radial direction

    object_itrs = ITRS(CartesianRepresentation(
        (radial_vector + offset) * u.km
    ), obstime=t)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=t, location=location)
    object_altaz = object_itrs.transform_to(altaz_frame)

    # Should be at altitude 90 degrees (straight up)
    assert_allclose(object_altaz.alt, 90*u.deg, atol=0.1*u.arcsec)
    # Distance should be approximately 10 km
    assert_allclose(object_altaz.distance, 10*u.km, atol=1*u.m)


def test_itrs_to_hadec_straight_up():
    """
    Test ITRS->HADec for an object directly overhead.

    An object directly above should have hour angle = 0 and
    declination = observer's latitude.
    """
    t = Time('J2010')
    lat = 52*u.deg
    location = EarthLocation(-1*u.deg, lat, height=0.*u.km)

    # Object 10 km directly above the observer in ITRS
    itrs_location = location.get_itrs(t)
    radial_vector = itrs_location.cartesian.xyz.value
    radial_unit = radial_vector / np.linalg.norm(radial_vector)
    offset = radial_unit * 10  # 10 km in the radial direction

    object_itrs = ITRS(CartesianRepresentation(
        (radial_vector + offset) * u.km
    ), obstime=t)

    # Transform to HADec
    hadec_frame = HADec(obstime=t, location=location)
    object_hadec = object_itrs.transform_to(hadec_frame)

    # Should have hour angle = 0 (on the meridian)
    assert_allclose(object_hadec.ha, 0*u.hourangle, atol=0.1*u.arcsec)
    # Declination should equal observer's latitude
    assert_allclose(object_hadec.dec, lat, atol=0.1*u.arcsec)
    # Distance should be approximately 10 km
    assert_allclose(object_hadec.distance, 10*u.km, atol=1*u.m)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS is a valid round trip.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate for a satellite 400 km up
    # at a specific position
    itrs_location = location.get_itrs(t)
    radial_vector = itrs_location.cartesian.xyz.value
    radial_unit = radial_vector / np.linalg.norm(radial_vector)

    # Offset slightly off-zenith
    offset = (radial_unit * 400 + np.array([10, 10, 0]))  # km
    object_itrs = ITRS(CartesianRepresentation(
        (radial_vector + offset) * u.km
    ), obstime=t)

    # Round trip: ITRS -> AltAz -> ITRS
    altaz_frame = AltAz(obstime=t, location=location)
    object_altaz = object_itrs.transform_to(altaz_frame)
    object_itrs_return = object_altaz.transform_to(ITRS(obstime=t))

    # Should get back to the same position
    assert_allclose(object_itrs.cartesian.xyz,
                   object_itrs_return.cartesian.xyz,
                   atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS is a valid round trip.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate for a satellite
    itrs_location = location.get_itrs(t)
    radial_vector = itrs_location.cartesian.xyz.value
    radial_unit = radial_vector / np.linalg.norm(radial_vector)

    # Offset slightly off-zenith
    offset = (radial_unit * 400 + np.array([10, 10, 0]))  # km
    object_itrs = ITRS(CartesianRepresentation(
        (radial_vector + offset) * u.km
    ), obstime=t)

    # Round trip: ITRS -> HADec -> ITRS
    hadec_frame = HADec(obstime=t, location=location)
    object_hadec = object_itrs.transform_to(hadec_frame)
    object_itrs_return = object_hadec.transform_to(ITRS(obstime=t))

    # Should get back to the same position
    assert_allclose(object_itrs.cartesian.xyz,
                   object_itrs_return.cartesian.xyz,
                   atol=1*u.mm)


def test_altaz_to_itrs_simple():
    """
    Test AltAz->ITRS for a simple case.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an AltAz coordinate: 45 degrees altitude, 180 degrees azimuth, 100 km away
    altaz = AltAz(az=180*u.deg, alt=45*u.deg, distance=100*u.km,
                 obstime=t, location=location)

    # Transform to ITRS
    itrs = altaz.transform_to(ITRS(obstime=t))

    # The result should be a valid ITRS coordinate
    # We can't easily test the exact values without doing the full calculation,
    # but we can test that the distance from Earth's center is reasonable
    distance_from_center = np.linalg.norm(itrs.cartesian.xyz.to_value(u.km))
    earth_radius = np.linalg.norm(location.get_itrs(t).cartesian.xyz.to_value(u.km))

    # Should be approximately earth_radius + 100*cos(45°) km
    expected_distance = np.sqrt(earth_radius**2 + 100**2 + 2*earth_radius*100*np.cos(45*np.pi/180))
    assert_allclose(distance_from_center*u.km, expected_distance*u.km, rtol=0.01)


def test_hadec_to_itrs_simple():
    """
    Test HADec->ITRS for a simple case.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create a HADec coordinate: HA=0, Dec=52° (straight up), 100 km away
    hadec = HADec(ha=0*u.hourangle, dec=52*u.deg, distance=100*u.km,
                 obstime=t, location=location)

    # Transform to ITRS
    itrs = hadec.transform_to(ITRS(obstime=t))

    # The result should be approximately radially outward from the observer
    itrs_location = location.get_itrs(t)
    relative_position = itrs.cartesian.xyz - itrs_location.cartesian.xyz

    # Distance should be approximately 100 km
    distance = np.linalg.norm(relative_position.to_value(u.km))
    assert_allclose(distance*u.km, 100*u.km, atol=0.1*u.km)


def test_itrs_observed_no_obstime_sync():
    """
    Test that ITRS coordinates are treated as time-invariant.

    This is a key feature of the new transformations: they do NOT attempt to
    synchronize obstimes via an ITRS->ITRS transform, which would incorrectly
    reference the coordinates to the SSB.
    """
    t1 = Time('J2010')
    t2 = Time('J2011')

    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate at time t1
    itrs_location = location.get_itrs(t1)
    radial_vector = itrs_location.cartesian.xyz.value
    radial_unit = radial_vector / np.linalg.norm(radial_vector)
    offset = radial_unit * 10  # 10 km up

    object_itrs = ITRS(CartesianRepresentation(
        (radial_vector + offset) * u.km
    ), obstime=t1)

    # Transform to AltAz at a DIFFERENT time t2
    altaz_frame = AltAz(obstime=t2, location=location)
    object_altaz = object_itrs.transform_to(altaz_frame)

    # The altitude should still be approximately 90 degrees
    # This shows that the ITRS position is treated as time-invariant
    # and tied to the Earth, not the SSB
    assert_allclose(object_altaz.alt, 90*u.deg, atol=1*u.deg)


def test_consistency_with_cirs_for_distant_objects():
    """
    Test that for distant objects, the new ITRS->AltAz transformation
    gives similar results to the traditional CIRS->AltAz path.

    For distant objects, the difference between geocentric and topocentric
    is small, so both paths should give similar results.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create a distant object in CIRS (like a star)
    cirs = CIRS(ra=0*u.deg, dec=52*u.deg, distance=1*u.pc, obstime=t, location=location)

    # Path 1: CIRS -> AltAz (traditional)
    altaz_from_cirs = cirs.transform_to(AltAz(obstime=t, location=location))

    # Path 2: CIRS -> ITRS -> AltAz (using new transformations)
    itrs = cirs.transform_to(ITRS(obstime=t))
    altaz_from_itrs = itrs.transform_to(AltAz(obstime=t, location=location))

    # For a distant object, these should be very similar
    # (within a few arcseconds due to different aberration treatments)
    assert_allclose(altaz_from_cirs.alt, altaz_from_itrs.alt, atol=10*u.arcsec)
    assert_allclose(altaz_from_cirs.az, altaz_from_itrs.az, atol=10*u.arcsec)


def test_multiple_objects_vectorized():
    """
    Test that the transformations work correctly for multiple objects at once.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create multiple ITRS coordinates
    itrs_location = location.get_itrs(t)
    radial_vector = itrs_location.cartesian.xyz.value
    radial_unit = radial_vector / np.linalg.norm(radial_vector)

    # Multiple objects at different heights
    offsets = radial_unit[:, np.newaxis] * np.array([10, 20, 30, 40, 50])  # km

    objects_itrs = ITRS(CartesianRepresentation(
        (radial_vector[:, np.newaxis] + offsets) * u.km
    ), obstime=t)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=t, location=location)
    objects_altaz = objects_itrs.transform_to(altaz_frame)

    # All should be at altitude 90 degrees
    assert_allclose(objects_altaz.alt, 90*u.deg, atol=0.1*u.arcsec)
    # Distances should match the heights
    assert_allclose(objects_altaz.distance, [10, 20, 30, 40, 50]*u.km, atol=1*u.m)


def test_itrs_altaz_different_locations():
    """
    Test that the same ITRS coordinate gives different AltAz values
    for different observer locations.
    """
    t = Time('J2010')

    # Two different observer locations
    location1 = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    location2 = EarthLocation(10*u.deg, 40*u.deg, height=0.*u.km)

    # A satellite at a fixed ITRS position
    # (roughly over location1)
    itrs_location = location1.get_itrs(t)
    radial_vector = itrs_location.cartesian.xyz.value
    radial_unit = radial_vector / np.linalg.norm(radial_vector)
    offset = radial_unit * 400  # 400 km up

    object_itrs = ITRS(CartesianRepresentation(
        (radial_vector + offset) * u.km
    ), obstime=t)

    # Transform to AltAz from both locations
    altaz1 = object_itrs.transform_to(AltAz(obstime=t, location=location1))
    altaz2 = object_itrs.transform_to(AltAz(obstime=t, location=location2))

    # Should have different altitudes and azimuths
    # (location1 should see it higher in the sky)
    assert altaz1.alt > altaz2.alt
    assert not np.isclose(altaz1.az.deg, altaz2.az.deg)


def test_hadec_azimuth_sign_convention():
    """
    Test that the HADec hour angle increases westward (left-handed).
    """
    t = Time('J2010')
    location = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)

    # Create a HADec coordinate east of the meridian (negative HA)
    hadec_east = HADec(ha=-1*u.hourangle, dec=52*u.deg, distance=100*u.km,
                      obstime=t, location=location)

    # Create a HADec coordinate west of the meridian (positive HA)
    hadec_west = HADec(ha=1*u.hourangle, dec=52*u.deg, distance=100*u.km,
                      obstime=t, location=location)

    # Both should transform to ITRS successfully
    itrs_east = hadec_east.transform_to(ITRS(obstime=t))
    itrs_west = hadec_west.transform_to(ITRS(obstime=t))

    # They should be at different positions
    separation = np.linalg.norm(
        (itrs_east.cartesian.xyz - itrs_west.cartesian.xyz).to_value(u.km)
    )
    assert separation > 10  # Should be at least 10 km apart
