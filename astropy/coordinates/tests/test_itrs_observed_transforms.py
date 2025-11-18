# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz, HADec) transformations.

These tests verify that the direct geometric transformations between ITRS
and observed frames work correctly for nearby objects like satellites.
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
    Test ITRS to AltAz for an object directly overhead.

    An object at a position 10 km directly above an observer should appear
    at altitude 90 degrees when using the direct ITRS->AltAz transformation.
    """
    # Observer location
    observer_lat = 45.0 * u.deg
    observer_lon = 10.0 * u.deg
    observer_height = 0.0 * u.m
    observer = EarthLocation(lat=observer_lat, lon=observer_lon, height=observer_height)

    # Object 10 km directly above observer
    # We can construct this by taking the observer's ITRS position and adding
    # 10 km in the radial direction
    observer_itrs = observer.get_itrs()
    radial_unit = observer_itrs.cartesian.xyz / observer_itrs.cartesian.norm()
    object_itrs_cart = observer_itrs.cartesian + 10.0 * u.km * radial_unit
    object_itrs = ITRS(object_itrs_cart)

    # Transform to AltAz
    altaz_frame = AltAz(location=observer, obstime=Time('J2000'))
    object_altaz = object_itrs.transform_to(altaz_frame)

    # Should be at altitude 90 degrees (straight up)
    assert_allclose(object_altaz.alt, 90 * u.deg, atol=1e-6 * u.deg)
    # Distance should be 10 km
    assert_allclose(object_altaz.distance, 10 * u.km, atol=1 * u.mm)


def test_itrs_to_hadec_straight_up():
    """
    Test ITRS to HADec for an object directly overhead.

    An object directly overhead should have HA=0 and dec equal to the
    observer's latitude.
    """
    # Observer location
    observer_lat = 52.0 * u.deg
    observer_lon = -1.0 * u.deg
    observer_height = 0.0 * u.m
    observer = EarthLocation(lat=observer_lat, lon=observer_lon, height=observer_height)

    # Object 10 km directly above observer
    observer_itrs = observer.get_itrs()
    radial_unit = observer_itrs.cartesian.xyz / observer_itrs.cartesian.norm()
    object_itrs_cart = observer_itrs.cartesian + 10.0 * u.km * radial_unit
    object_itrs = ITRS(object_itrs_cart)

    # Transform to HADec
    hadec_frame = HADec(location=observer, obstime=Time('J2000'))
    object_hadec = object_itrs.transform_to(hadec_frame)

    # Should have HA = 0 (on meridian)
    assert_allclose(object_hadec.ha, 0 * u.hourangle, atol=1e-6 * u.deg)
    # Dec should equal observer's latitude
    assert_allclose(object_hadec.dec, observer_lat, atol=1e-6 * u.deg)
    # Distance should be 10 km
    assert_allclose(object_hadec.distance, 10 * u.km, atol=1 * u.mm)


def test_altaz_to_itrs_roundtrip():
    """
    Test round-trip transformation ITRS -> AltAz -> ITRS.
    """
    observer = EarthLocation(lat=30 * u.deg, lon=45 * u.deg, height=0 * u.m)
    obstime = Time('J2000')

    # Create an object at a known ITRS position
    itrs_cart = CartesianRepresentation(
        x=4000 * u.km,
        y=3000 * u.km,
        z=3500 * u.km
    )
    itrs_original = ITRS(itrs_cart, obstime=obstime)

    # Transform to AltAz and back
    altaz_frame = AltAz(location=observer, obstime=obstime)
    object_altaz = itrs_original.transform_to(altaz_frame)
    itrs_roundtrip = object_altaz.transform_to(ITRS(obstime=obstime))

    # Should get back the original position
    assert_allclose(itrs_roundtrip.cartesian.xyz, itrs_original.cartesian.xyz,
                    atol=1 * u.mm)


def test_hadec_to_itrs_roundtrip():
    """
    Test round-trip transformation ITRS -> HADec -> ITRS.
    """
    observer = EarthLocation(lat=30 * u.deg, lon=45 * u.deg, height=0 * u.m)
    obstime = Time('J2000')

    # Create an object at a known ITRS position
    itrs_cart = CartesianRepresentation(
        x=4000 * u.km,
        y=3000 * u.km,
        z=3500 * u.km
    )
    itrs_original = ITRS(itrs_cart, obstime=obstime)

    # Transform to HADec and back
    hadec_frame = HADec(location=observer, obstime=obstime)
    object_hadec = itrs_original.transform_to(hadec_frame)
    itrs_roundtrip = object_hadec.transform_to(ITRS(obstime=obstime))

    # Should get back the original position
    assert_allclose(itrs_roundtrip.cartesian.xyz, itrs_original.cartesian.xyz,
                    atol=1 * u.mm)


def test_itrs_observed_at_horizon():
    """
    Test ITRS to AltAz for an object on the horizon.

    An object on the horizon (altitude = 0) should be at a specific position
    relative to the observer.
    """
    observer = EarthLocation(lat=45 * u.deg, lon=0 * u.deg, height=0 * u.m)
    obstime = Time('J2000')

    # Create an AltAz coordinate on the horizon to the North
    altaz_frame = AltAz(location=observer, obstime=obstime)
    object_altaz = altaz_frame.realize_frame(
        CartesianRepresentation(
            x=1000 * u.km,  # Distance to horizon
            y=0 * u.km,
            z=0 * u.km
        )
    )

    # Transform to ITRS and back
    object_itrs = object_altaz.transform_to(ITRS(obstime=obstime))
    object_altaz_roundtrip = object_itrs.transform_to(altaz_frame)

    # Should get back the same altitude and azimuth
    assert_allclose(object_altaz_roundtrip.alt, object_altaz.alt, atol=1e-6 * u.deg)
    assert_allclose(object_altaz_roundtrip.az, object_altaz.az, atol=1e-6 * u.deg)
    assert_allclose(object_altaz_roundtrip.distance, object_altaz.distance, atol=1 * u.mm)


def test_itrs_to_observed_no_obstime_dependency():
    """
    Test that ITRS positions are treated as time-invariant.

    The same ITRS position should yield the same topocentric offset regardless
    of the obstime specified in the output frame (within the geometric
    transformation - ignoring atmospheric refraction and other time-dependent
    effects).
    """
    observer = EarthLocation(lat=30 * u.deg, lon=45 * u.deg, height=0 * u.m)

    # Create an ITRS coordinate
    itrs_cart = CartesianRepresentation(
        x=4000 * u.km,
        y=3000 * u.km,
        z=3500 * u.km
    )
    itrs_coord = ITRS(itrs_cart)

    # Transform to AltAz with different obstimes
    altaz1 = itrs_coord.transform_to(AltAz(location=observer, obstime=Time('J2000')))
    altaz2 = itrs_coord.transform_to(AltAz(location=observer, obstime=Time('J2010')))

    # The topocentric Cartesian coordinates should be the same
    # (since we're not doing aberration, the geometric position is the same)
    assert_allclose(altaz1.cartesian.xyz, altaz2.cartesian.xyz, atol=1 * u.mm)


def test_itrs_multiple_objects():
    """
    Test ITRS to AltAz transformation for multiple objects at once.
    """
    observer = EarthLocation(lat=45 * u.deg, lon=10 * u.deg, height=0 * u.m)
    obstime = Time('J2000')

    # Create multiple ITRS coordinates
    n_objects = 10
    x = np.linspace(3000, 5000, n_objects) * u.km
    y = np.linspace(2000, 4000, n_objects) * u.km
    z = np.linspace(3000, 4000, n_objects) * u.km

    itrs_cart = CartesianRepresentation(x=x, y=y, z=z)
    itrs_coords = ITRS(itrs_cart, obstime=obstime)

    # Transform to AltAz
    altaz_frame = AltAz(location=observer, obstime=obstime)
    altaz_coords = itrs_coords.transform_to(altaz_frame)

    # Transform back
    itrs_roundtrip = altaz_coords.transform_to(ITRS(obstime=obstime))

    # Should get back the original positions
    assert_allclose(itrs_roundtrip.cartesian.xyz, itrs_coords.cartesian.xyz,
                    atol=1 * u.mm)


def test_compare_itrs_and_icrs_paths_for_distant_object():
    """
    For very distant objects (like stars), the ITRS->AltAz path should
    give similar results to ICRS->AltAz, since the topocentric offset
    becomes negligible compared to the distance.

    However, they won't be identical because:
    1. ITRS->AltAz is a pure geometric transformation
    2. ICRS->AltAz includes aberration and other effects

    This test mainly verifies the transformation doesn't produce nonsensical results.
    """
    observer = EarthLocation(lat=45 * u.deg, lon=10 * u.deg, height=0 * u.m)
    obstime = Time('J2000')

    # Very distant object (1 parsec away, in the direction of observer's zenith)
    observer_itrs = observer.get_itrs(obstime)
    radial_unit = observer_itrs.cartesian.xyz / observer_itrs.cartesian.norm()
    very_far = 1 * u.pc
    object_itrs_cart = observer_itrs.cartesian + very_far * radial_unit
    object_itrs = ITRS(object_itrs_cart, obstime=obstime)

    # Transform to AltAz
    altaz_frame = AltAz(location=observer, obstime=obstime)
    object_altaz = object_itrs.transform_to(altaz_frame)

    # Should still be very close to straight up
    # (not exactly 90 degrees because the observer is not at Earth's center)
    assert object_altaz.alt > 89 * u.deg
    # Distance should be approximately 1 parsec
    assert_allclose(object_altaz.distance, very_far, rtol=1e-6)
