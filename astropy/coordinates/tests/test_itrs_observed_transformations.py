# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz and HADec) transformations.

These transformations stay entirely within the ITRS and are designed for observing
nearby objects like satellites, airplanes, and terrestrial features.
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
    Test that an object directly overhead in ITRS correctly transforms to Alt=90
    in AltAz. This is the intuitive case for nearby objects.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    # Object directly overhead at 10 km altitude
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get the ITRS coordinates of the object
    itrs_obj = obj.get_itrs(t)

    # Transform to AltAz
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

    # Should be at altitude 90 degrees (straight up)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    # Distance should be 10 km
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS correctly transforms to
    HA=0 and Dec=latitude in HADec.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    # Object directly overhead at 10 km altitude
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get the ITRS coordinates of the object
    itrs_obj = obj.get_itrs(t)

    # Transform to HADec
    hd = itrs_obj.transform_to(HADec(obstime=t, location=home))

    # Should be at HA=0 and Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)
    # Distance should be 10 km
    assert_allclose(hd.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS round-trip preserves coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate for an object 100 km away
    # at some arbitrary position
    itrs_cart = CartesianRepresentation(
        x=3980*u.km,
        y=10*u.km,
        z=5000*u.km
    )
    itrs_obj = ITRS(itrs_cart, obstime=t)

    # Transform to AltAz and back
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))
    itrs_back = aa.transform_to(ITRS(obstime=t))

    # Should get back the original coordinates
    assert_allclose(itrs_back.cartesian.xyz, itrs_obj.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS round-trip preserves coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate for an object 100 km away
    itrs_cart = CartesianRepresentation(
        x=3980*u.km,
        y=10*u.km,
        z=5000*u.km
    )
    itrs_obj = ITRS(itrs_cart, obstime=t)

    # Transform to HADec and back
    hd = itrs_obj.transform_to(HADec(obstime=t, location=home))
    itrs_back = hd.transform_to(ITRS(obstime=t))

    # Should get back the original coordinates
    assert_allclose(itrs_back.cartesian.xyz, itrs_obj.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_itrs_observed_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant during the
    transformation. The obstime of the observed frame is adopted, but the
    ITRS position itself does not change.
    """
    t1 = Time('J2010')
    t2 = Time('J2015')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate
    itrs_cart = CartesianRepresentation(
        x=3980*u.km,
        y=10*u.km,
        z=5000*u.km
    )
    itrs_obj = ITRS(itrs_cart, obstime=t1)

    # Transform to AltAz at two different times
    # The ITRS position should be treated as fixed, but the Earth's rotation
    # means the object will appear at different Alt/Az
    aa1 = itrs_obj.transform_to(AltAz(obstime=t1, location=home))
    aa2 = itrs_obj.transform_to(AltAz(obstime=t2, location=home))

    # The Alt/Az should be different because Earth has rotated
    # But when we transform back to ITRS, we should get the same position
    itrs_back1 = aa1.transform_to(ITRS(obstime=t1))
    itrs_back2 = aa2.transform_to(ITRS(obstime=t2))

    # Both should give us back the original ITRS position
    assert_allclose(itrs_back1.cartesian.xyz, itrs_obj.cartesian.xyz,
                    atol=1*u.mm, rtol=0)
    assert_allclose(itrs_back2.cartesian.xyz, itrs_obj.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_multiple_locations():
    """
    Test transformations work correctly for multiple observer locations.
    """
    t = Time('J2010')
    # Multiple observer locations
    locs = [
        EarthLocation(0*u.deg, 0*u.deg, height=0.*u.km),      # Equator
        EarthLocation(0*u.deg, 90*u.deg, height=0.*u.km),     # North pole
        EarthLocation(0*u.deg, -90*u.deg, height=0.*u.km),    # South pole
        EarthLocation(180*u.deg, 45*u.deg, height=0.*u.km),   # Mid-latitude
    ]

    # A fixed ITRS position
    itrs_cart = CartesianRepresentation(
        x=4000*u.km,
        y=1000*u.km,
        z=4500*u.km
    )
    itrs_obj = ITRS(itrs_cart, obstime=t)

    for loc in locs:
        # Test AltAz round-trip
        aa = itrs_obj.transform_to(AltAz(obstime=t, location=loc))
        itrs_back = aa.transform_to(ITRS(obstime=t))
        assert_allclose(itrs_back.cartesian.xyz, itrs_obj.cartesian.xyz,
                        atol=1*u.mm, rtol=0)

        # Test HADec round-trip
        hd = itrs_obj.transform_to(HADec(obstime=t, location=loc))
        itrs_back = hd.transform_to(ITRS(obstime=t))
        assert_allclose(itrs_back.cartesian.xyz, itrs_obj.cartesian.xyz,
                        atol=1*u.mm, rtol=0)


def test_satellite_tracking():
    """
    Test a realistic satellite tracking scenario.
    A satellite at 400 km altitude directly over the equator.
    """
    t = Time('J2010')
    observer = EarthLocation(0*u.deg, 0*u.deg, height=0.*u.km)

    # Satellite at 400 km altitude directly overhead
    satellite_loc = EarthLocation(0*u.deg, 0*u.deg, height=400.*u.km)
    itrs_satellite = satellite_loc.get_itrs(t)

    # Transform to AltAz
    aa = itrs_satellite.transform_to(AltAz(obstime=t, location=observer))

    # Should be directly overhead
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa.distance, 400*u.km, atol=10*u.m, rtol=0)

    # Transform back
    itrs_back = aa.transform_to(ITRS(obstime=t))
    assert_allclose(itrs_back.cartesian.xyz, itrs_satellite.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_horizon_object():
    """
    Test an object on the horizon.
    """
    t = Time('J2010')
    observer = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Object far away in the North direction (approximately on horizon)
    # For a 45 degree latitude observer, an object at the same latitude
    # but far to the North along the meridian
    distance = 1000*u.km
    # Position North of observer
    obj_lat = 45*u.deg + (distance / (6371*u.km)).to(u.rad, u.dimensionless_angles()) * u.rad
    obj_loc = EarthLocation(0*u.deg, obj_lat, height=0.*u.km)
    itrs_obj = obj_loc.get_itrs(t)

    # Transform to AltAz
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=observer))

    # Should have low altitude (not exactly 0 due to Earth's curvature)
    assert aa.alt < 10*u.deg
    assert aa.alt > -10*u.deg

    # Round-trip should preserve coordinates
    itrs_back = aa.transform_to(ITRS(obstime=t))
    assert_allclose(itrs_back.cartesian.xyz, itrs_obj.cartesian.xyz,
                    atol=1*u.m, rtol=0)


def test_array_valued_coordinates():
    """
    Test that transformations work with array-valued coordinates.
    """
    t = Time('J2010')
    observer = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Create multiple ITRS positions
    n_points = 10
    x = np.linspace(3900, 4100, n_points) * u.km
    y = np.linspace(-100, 100, n_points) * u.km
    z = np.linspace(4400, 4600, n_points) * u.km

    itrs_cart = CartesianRepresentation(x=x, y=y, z=z)
    itrs_coords = ITRS(itrs_cart, obstime=t)

    # Transform to AltAz
    aa = itrs_coords.transform_to(AltAz(obstime=t, location=observer))

    # Should have the right shape
    assert aa.shape == (n_points,)

    # Transform back
    itrs_back = aa.transform_to(ITRS(obstime=t))

    # Should get back the original coordinates
    assert_allclose(itrs_back.cartesian.xyz, itrs_coords.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_consistency_with_earth_location():
    """
    Test that transforming an EarthLocation through ITRS to observed frames
    gives sensible results.
    """
    t = Time('J2010')
    observer = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Another location 100 km to the East
    target = EarthLocation(11*u.deg, 45*u.deg, height=0.*u.km)

    # Get ITRS coordinates
    itrs_target = target.get_itrs(t)

    # Transform to AltAz
    aa = itrs_target.transform_to(AltAz(obstime=t, location=observer))

    # The target should be roughly to the East (Az ~ 90 degrees)
    # and on the horizon (low altitude)
    assert 80*u.deg < aa.az < 100*u.deg
    assert aa.alt < 10*u.deg

    # Distance should be approximately the great circle distance
    # For locations at same latitude 1 degree apart, distance is roughly
    # cos(lat) * 111 km ~ 78 km
    assert 70*u.km < aa.distance < 120*u.km
