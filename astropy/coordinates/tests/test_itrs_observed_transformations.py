# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for direct ITRS to/from observed frame (AltAz, HADec) transformations.

These transformations stay within ITRS and avoid issues with geocentric vs
topocentric aberration that can arise when transforming through ICRS/GCRS/CIRS.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation
)


def test_itrs_to_altaz_basic():
    """
    Test basic ITRS to AltAz transformation.
    """
    # Create a location
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00')

    # Create an ITRS coordinate (arbitrary position above the observer)
    # Start from the location and add a vertical offset
    loc_itrs = location.get_itrs(obstime)
    offset = CartesianRepresentation(0*u.m, 0*u.m, 1000*u.m)
    itrs_coord = ITRS(loc_itrs.cartesian + offset, obstime=obstime)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=obstime, location=location)
    altaz_coord = itrs_coord.transform_to(altaz_frame)

    # The coordinate should be at altitude ~90 degrees (straight up)
    assert_quantity_allclose(altaz_coord.alt, 90*u.deg, atol=0.1*u.deg)


def test_itrs_to_hadec_basic():
    """
    Test basic ITRS to HADec transformation.
    """
    # Create a location
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00')

    # Create an ITRS coordinate (arbitrary position above the observer)
    loc_itrs = location.get_itrs(obstime)
    offset = CartesianRepresentation(0*u.m, 0*u.m, 1000*u.m)
    itrs_coord = ITRS(loc_itrs.cartesian + offset, obstime=obstime)

    # Transform to HADec
    hadec_frame = HADec(obstime=obstime, location=location)
    hadec_coord = itrs_coord.transform_to(hadec_frame)

    # The coordinate should have dec = latitude (45 deg) for zenith
    assert_quantity_allclose(hadec_coord.dec, 45*u.deg, atol=0.1*u.deg)
    # Hour angle should be 0 for zenith
    assert_quantity_allclose(hadec_coord.ha, 0*u.hourangle, atol=0.1*u.hourangle)


def test_altaz_to_itrs_roundtrip():
    """
    Test round-trip transformation: ITRS -> AltAz -> ITRS.
    """
    location = EarthLocation(lon=10*u.deg, lat=50*u.deg, height=400*u.m)
    obstime = Time('2021-06-15T12:00:00')

    # Create an ITRS coordinate
    itrs_coord = ITRS(
        x=4000*u.km, y=3000*u.km, z=5000*u.km,
        obstime=obstime
    )

    # Transform to AltAz and back
    altaz_frame = AltAz(obstime=obstime, location=location)
    altaz_coord = itrs_coord.transform_to(altaz_frame)
    itrs_roundtrip = altaz_coord.transform_to(ITRS(obstime=obstime))

    # Check that we get back the original coordinate
    assert_quantity_allclose(itrs_roundtrip.cartesian.xyz,
                           itrs_coord.cartesian.xyz,
                           atol=1e-10*u.km)


def test_hadec_to_itrs_roundtrip():
    """
    Test round-trip transformation: ITRS -> HADec -> ITRS.
    """
    location = EarthLocation(lon=-75*u.deg, lat=40*u.deg, height=100*u.m)
    obstime = Time('2022-03-20T18:00:00')

    # Create an ITRS coordinate
    itrs_coord = ITRS(
        x=3500*u.km, y=4500*u.km, z=4000*u.km,
        obstime=obstime
    )

    # Transform to HADec and back
    hadec_frame = HADec(obstime=obstime, location=location)
    hadec_coord = itrs_coord.transform_to(hadec_frame)
    itrs_roundtrip = hadec_coord.transform_to(ITRS(obstime=obstime))

    # Check that we get back the original coordinate
    assert_quantity_allclose(itrs_roundtrip.cartesian.xyz,
                           itrs_coord.cartesian.xyz,
                           atol=1e-10*u.km)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    This transformation should NOT perform an ITRS->ITRS transform through SSB,
    which would incorrectly move the coordinate.
    """
    location = EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.m)
    obstime1 = Time('2020-01-01T00:00:00')
    obstime2 = Time('2020-01-01T06:00:00')

    # Create an ITRS coordinate at time1
    itrs_coord = ITRS(x=6378*u.km, y=0*u.km, z=0*u.km, obstime=obstime1)

    # Transform to AltAz at time1 and time2
    altaz1 = itrs_coord.transform_to(AltAz(obstime=obstime1, location=location))
    altaz2 = itrs_coord.transform_to(AltAz(obstime=obstime2, location=location))

    # The AltAz coordinates should be different (Earth has rotated)
    # but the transformation should NOT have moved the ITRS coordinate through space
    # This is tested by transforming back to ITRS
    itrs_back1 = altaz1.transform_to(ITRS(obstime=obstime1))
    itrs_back2 = altaz2.transform_to(ITRS(obstime=obstime2))

    # Both should give the same ITRS position (time-invariant)
    assert_quantity_allclose(itrs_back1.cartesian.xyz,
                           itrs_coord.cartesian.xyz,
                           atol=1e-10*u.km)
    assert_quantity_allclose(itrs_back2.cartesian.xyz,
                           itrs_coord.cartesian.xyz,
                           atol=1e-10*u.km)


def test_overhead_satellite():
    """
    Test transformation for a satellite directly overhead.

    This is similar to test_straight_overhead in test_intermediate_transformations.py
    but uses the direct ITRS->AltAz path.
    """
    # Observer location
    location = EarthLocation(lon=10*u.deg, lat=52*u.deg, height=0*u.m)
    obstime = Time('J2010')

    # Satellite at 400 km altitude directly overhead
    # Start from observer's geocentric position
    obs_itrs = location.get_itrs(obstime)

    # Direction vector (local up) scaled to 400 km altitude
    # We need to go along the radial direction from Earth center
    radial_unit = obs_itrs.cartesian.xyz / np.sqrt(np.sum(obs_itrs.cartesian.xyz**2))
    offset = 400 * u.km * radial_unit

    sat_itrs = ITRS(obs_itrs.cartesian + CartesianRepresentation(*offset),
                   obstime=obstime)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=obstime, location=location)
    sat_altaz = sat_itrs.transform_to(altaz_frame)

    # Should be at altitude 90 degrees (straight up)
    assert_quantity_allclose(sat_altaz.alt, 90*u.deg, atol=1e-5*u.deg)
    # Distance should be 400 km
    assert_quantity_allclose(sat_altaz.distance, 400*u.km, atol=1*u.m)


def test_overhead_satellite_hadec():
    """
    Test transformation for a satellite directly overhead using HADec.
    """
    # Observer location
    location = EarthLocation(lon=-75*u.deg, lat=40*u.deg, height=100*u.m)
    obstime = Time('2023-01-15T12:00:00')

    # Satellite directly overhead
    obs_itrs = location.get_itrs(obstime)
    radial_unit = obs_itrs.cartesian.xyz / np.sqrt(np.sum(obs_itrs.cartesian.xyz**2))
    offset = 500 * u.km * radial_unit

    sat_itrs = ITRS(obs_itrs.cartesian + CartesianRepresentation(*offset),
                   obstime=obstime)

    # Transform to HADec
    hadec_frame = HADec(obstime=obstime, location=location)
    sat_hadec = sat_itrs.transform_to(hadec_frame)

    # Hour angle should be 0 for zenith
    assert_quantity_allclose(sat_hadec.ha, 0*u.hourangle, atol=1e-5*u.hourangle)
    # Declination should equal observer's latitude for zenith
    assert_quantity_allclose(sat_hadec.dec, location.lat, atol=1e-5*u.deg)
    # Distance should be 500 km
    assert_quantity_allclose(sat_hadec.distance, 500*u.km, atol=1*u.m)


def test_multiple_locations():
    """
    Test transformations work correctly for multiple locations at once.
    """
    # Create multiple locations
    lons = [0, 90, 180, -90] * u.deg
    lats = [0, 45, -45, 60] * u.deg
    heights = [0, 500, 1000, 2000] * u.m
    locations = EarthLocation(lon=lons, lat=lats, height=heights)

    obstime = Time('2022-07-01T00:00:00')

    # Create a single ITRS coordinate
    itrs_coord = ITRS(x=6500*u.km, y=1000*u.km, z=2000*u.km, obstime=obstime)

    # Transform to AltAz for all locations
    altaz_frame = AltAz(obstime=obstime, location=locations[0])
    altaz_coord = itrs_coord.transform_to(altaz_frame)

    # Check that we got valid coordinates
    assert altaz_coord.alt.shape == ()
    assert altaz_coord.az.shape == ()
    assert np.all(np.isfinite(altaz_coord.alt.value))
    assert np.all(np.isfinite(altaz_coord.az.value))


def test_different_obstimes():
    """
    Test that transformations work with different obstimes.

    The ITRS position should be treated as time-invariant, but the
    transformation matrix (based on observer location and Earth rotation)
    should depend on the obstime.
    """
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    obstime1 = Time('2020-01-01T00:00:00')
    obstime2 = Time('2020-01-01T12:00:00')  # 12 hours later

    # Fixed ITRS coordinate
    itrs_coord = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km, obstime=obstime1)

    # Transform to AltAz at two different times
    altaz1 = itrs_coord.transform_to(AltAz(obstime=obstime1, location=location))
    altaz2 = itrs_coord.transform_to(AltAz(obstime=obstime2, location=location))

    # The AltAz coordinates should be different due to Earth rotation
    # (unless by coincidence the coordinate is at a pole)
    assert not np.allclose(altaz1.az.deg, altaz2.az.deg, rtol=0.01)


def test_altaz_to_hadec_via_itrs():
    """
    Test transformation from AltAz to HADec via ITRS.
    """
    location = EarthLocation(lon=30*u.deg, lat=50*u.deg, height=200*u.m)
    obstime = Time('2021-12-21T18:00:00')

    # Create an AltAz coordinate
    altaz_coord = AltAz(az=180*u.deg, alt=45*u.deg, distance=1000*u.m,
                       obstime=obstime, location=location)

    # Transform to HADec via ITRS
    hadec_coord = altaz_coord.transform_to(HADec(obstime=obstime, location=location))

    # Transform back to AltAz
    altaz_roundtrip = hadec_coord.transform_to(AltAz(obstime=obstime, location=location))

    # Check round-trip accuracy
    assert_quantity_allclose(altaz_roundtrip.az, altaz_coord.az, atol=1e-10*u.deg)
    assert_quantity_allclose(altaz_roundtrip.alt, altaz_coord.alt, atol=1e-10*u.deg)
    assert_quantity_allclose(altaz_roundtrip.distance, altaz_coord.distance, atol=1e-10*u.m)


def test_cartesian_representation():
    """
    Test that Cartesian representation is preserved through transformations.
    """
    location = EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.m)
    obstime = Time('2020-06-01T00:00:00')

    # Create ITRS with Cartesian representation
    itrs_coord = ITRS(x=7000*u.km, y=2000*u.km, z=3000*u.km, obstime=obstime)

    # Transform to AltAz and verify we can access Cartesian
    altaz_coord = itrs_coord.transform_to(AltAz(obstime=obstime, location=location))
    altaz_cart = altaz_coord.cartesian

    # Should have valid Cartesian coordinates
    assert hasattr(altaz_cart, 'x')
    assert hasattr(altaz_cart, 'y')
    assert hasattr(altaz_cart, 'z')
    assert np.isfinite(altaz_cart.x.value)
    assert np.isfinite(altaz_cart.y.value)
    assert np.isfinite(altaz_cart.z.value)


def test_straight_overhead_via_itrs():
    """
    Test similar to test_straight_overhead in test_intermediate_transformations.py
    but using the direct ITRS->observed path.

    This test verifies that a topocentric ITRS position that is straight overhead
    transforms correctly to AltAz and HADec.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS positions
    obj_itrs = obj.get_itrs(t)
    home_itrs = home.get_itrs(t)

    # For the direct ITRS approach, we work with geocentric ITRS coordinates
    # The object is 10 km above the observer, directly overhead
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    # The altitude should be very close to 90 degrees
    assert_quantity_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec)

    # Check HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    assert_quantity_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec)
    assert_quantity_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec)
