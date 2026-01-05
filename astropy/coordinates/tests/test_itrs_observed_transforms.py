# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to observed frame transformations.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation,
    SphericalRepresentation
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS converts correctly to AltAz.

    This test verifies that a satellite or other object that is physically
    straight overhead (in ITRS coordinates) appears at Alt=90 deg when
    transformed to AltAz.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    # Object directly overhead at 10 km altitude
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS position of the object
    obj_itrs = obj.get_itrs(t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Check that altitude is 90 degrees (straight up)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Check that distance is approximately 10 km
    assert_allclose(aa.distance, 10*u.km, atol=10*u.m, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS converts correctly to HADec.

    This test verifies that a satellite or other object that is physically
    straight overhead (in ITRS coordinates) appears at HA=0 and Dec=latitude
    when transformed to HADec.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    # Object directly overhead at 10 km altitude
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS position of the object
    obj_itrs = obj.get_itrs(t)

    # Transform to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Check that hour angle is 0 (on meridian)
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)

    # Check that declination equals the observer's latitude
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)

    # Check that distance is approximately 10 km
    assert_allclose(hd.distance, 10*u.km, atol=10*u.m, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS round-trip works correctly.
    """
    t = Time('J2010')
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create an ITRS coordinate near the observer
    itrs_in = ITRS(CartesianRepresentation(
        x=(home.x + 5*u.km),
        y=(home.y + 5*u.km),
        z=(home.z + 10*u.km)
    ), obstime=t)

    # Round-trip through AltAz
    altaz = itrs_in.transform_to(AltAz(obstime=t, location=home))
    itrs_out = altaz.transform_to(ITRS(obstime=t))

    # Check that we get back to where we started
    assert_allclose(itrs_in.cartesian.xyz, itrs_out.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS round-trip works correctly.
    """
    t = Time('J2010')
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create an ITRS coordinate near the observer
    itrs_in = ITRS(CartesianRepresentation(
        x=(home.x + 5*u.km),
        y=(home.y + 5*u.km),
        z=(home.z + 10*u.km)
    ), obstime=t)

    # Round-trip through HADec
    hadec = itrs_in.transform_to(HADec(obstime=t, location=home))
    itrs_out = hadec.transform_to(ITRS(obstime=t))

    # Check that we get back to where we started
    assert_allclose(itrs_in.cartesian.xyz, itrs_out.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_itrs_to_altaz_multiple_objects():
    """
    Test ITRS to AltAz transformation with multiple objects.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Create multiple ITRS coordinates
    n = 10
    offsets = np.linspace(1, 20, n) * u.km

    itrs_coords = ITRS(CartesianRepresentation(
        x=home.x + offsets,
        y=home.y + offsets,
        z=home.z + offsets
    ), obstime=t)

    # Transform to AltAz
    altaz = itrs_coords.transform_to(AltAz(obstime=t, location=home))

    # Basic sanity checks
    assert altaz.alt.shape == (n,)
    assert altaz.az.shape == (n,)
    assert altaz.distance.shape == (n,)

    # All altitudes should be positive (above horizon)
    assert np.all(altaz.alt > 0*u.deg)

    # All distances should be positive
    assert np.all(altaz.distance > 0*u.km)


def test_itrs_to_hadec_multiple_objects():
    """
    Test ITRS to HADec transformation with multiple objects.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Create multiple ITRS coordinates
    n = 10
    offsets = np.linspace(1, 20, n) * u.km

    itrs_coords = ITRS(CartesianRepresentation(
        x=home.x + offsets,
        y=home.y + offsets,
        z=home.z + offsets
    ), obstime=t)

    # Transform to HADec
    hadec = itrs_coords.transform_to(HADec(obstime=t, location=home))

    # Basic sanity checks
    assert hadec.ha.shape == (n,)
    assert hadec.dec.shape == (n,)
    assert hadec.distance.shape == (n,)

    # All distances should be positive
    assert np.all(hadec.distance > 0*u.km)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time invariant.

    An ITRS coordinate at one time, when transformed to AltAz at a different
    time (but same location), should use the original ITRS position without
    any time evolution. This is the key feature of this transformation approach.
    """
    t1 = Time('J2010')
    t2 = Time('J2011')  # One year later
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create an ITRS coordinate at t1
    obj = EarthLocation(10*u.deg, 45*u.deg, height=10.*u.km)
    itrs_coord = obj.get_itrs(t1)

    # Transform to AltAz at both t1 and t2
    # Since ITRS is tied to Earth, and the object location hasn't changed,
    # the AltAz coordinates should be nearly identical (accounting for
    # small changes in Earth's orientation)
    aa1 = itrs_coord.transform_to(AltAz(obstime=t1, location=home))
    aa2 = itrs_coord.transform_to(AltAz(obstime=t2, location=home))

    # The altitude should be very similar (within arcseconds)
    # Note: there may be small differences due to polar motion changes
    assert_allclose(aa1.alt, aa2.alt, atol=10*u.arcsec, rtol=0)

    # The distance should be identical
    assert_allclose(aa1.distance, aa2.distance, atol=1*u.mm, rtol=0)


def test_altaz_to_itrs_preserves_location():
    """
    Test that transforming from AltAz to ITRS preserves the observer location.
    """
    t = Time('J2010')
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create an AltAz coordinate
    aa = AltAz(az=180*u.deg, alt=45*u.deg, distance=10*u.km,
               obstime=t, location=home)

    # Transform to ITRS
    itrs = aa.transform_to(ITRS(obstime=t))

    # The ITRS coordinate should be close to the observer location
    home_itrs = home.get_itrs(t)
    separation = np.sqrt(
        (itrs.x - home_itrs.x)**2 +
        (itrs.y - home_itrs.y)**2 +
        (itrs.z - home_itrs.z)**2
    )

    # The separation should be approximately the distance in AltAz
    assert_allclose(separation, 10*u.km, atol=100*u.m, rtol=0.01)


def test_hadec_to_itrs_preserves_location():
    """
    Test that transforming from HADec to ITRS preserves the observer location.
    """
    t = Time('J2010')
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create a HADec coordinate
    hd = HADec(ha=0*u.hourangle, dec=45*u.deg, distance=10*u.km,
               obstime=t, location=home)

    # Transform to ITRS
    itrs = hd.transform_to(ITRS(obstime=t))

    # The ITRS coordinate should be close to the observer location
    home_itrs = home.get_itrs(t)
    separation = np.sqrt(
        (itrs.x - home_itrs.x)**2 +
        (itrs.y - home_itrs.y)**2 +
        (itrs.z - home_itrs.z)**2
    )

    # The separation should be approximately the distance in HADec
    assert_allclose(separation, 10*u.km, atol=100*u.m, rtol=0.01)


def test_itrs_observed_with_spherical_representation():
    """
    Test that ITRS to observed transformations work with SphericalRepresentation.
    """
    t = Time('J2010')
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create an ITRS coordinate with spherical representation
    itrs_spherical = ITRS(SphericalRepresentation(
        lon=11*u.deg, lat=45.5*u.deg, distance=6371*u.km
    ), obstime=t)

    # Transform to AltAz
    aa = itrs_spherical.transform_to(AltAz(obstime=t, location=home))

    # Transform to HADec
    hd = itrs_spherical.transform_to(HADec(obstime=t, location=home))

    # Basic sanity checks - these should work without errors
    assert aa.alt is not None
    assert aa.az is not None
    assert aa.distance is not None

    assert hd.ha is not None
    assert hd.dec is not None
    assert hd.distance is not None
