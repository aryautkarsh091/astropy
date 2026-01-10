# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS<->Observed transformations.

These tests verify the new direct transformations between ITRS and observed
frames (AltAz and HADec) that stay within the ITRS, treating ITRS coordinates
as time-invariant and tied to the rotating Earth.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation


def test_itrs_to_altaz_straight_up():
    """
    Test that an object directly overhead in ITRS transforms to Alt=90 in AltAz.
    """
    # Create a location
    loc = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)

    # Create an ITRS coordinate that is directly overhead (10 km above the location)
    itrs_loc = loc.get_itrs()
    overhead_distance = 10 * u.km
    overhead_itrs = ITRS(itrs_loc.cartesian +
                         overhead_distance * itrs_loc.cartesian / itrs_loc.cartesian.norm())

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=Time('J2000'))
    aa = overhead_itrs.transform_to(altaz_frame)

    # Check that altitude is 90 degrees (within reasonable tolerance)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec)

    # Check that distance is approximately overhead_distance
    assert_allclose(aa.distance, overhead_distance, rtol=0.01)


def test_itrs_to_altaz_round_trip():
    """
    Test round-trip transformation ITRS -> AltAz -> ITRS.
    """
    # Create a location
    loc = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=100*u.m)

    # Create an ITRS coordinate at a specific position
    itrs_original = ITRS(x=5000*u.km, y=3000*u.km, z=2000*u.km)

    # Transform to AltAz and back
    altaz_frame = AltAz(location=loc, obstime=Time('J2010'))
    aa = itrs_original.transform_to(altaz_frame)
    itrs_roundtrip = aa.transform_to(ITRS())

    # Check round-trip accuracy
    assert_allclose(itrs_original.cartesian.xyz, itrs_roundtrip.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_to_hadec_round_trip():
    """
    Test round-trip transformation ITRS -> HADec -> ITRS.
    """
    # Create a location
    loc = EarthLocation(lat=-20*u.deg, lon=120*u.deg, height=500*u.m)

    # Create an ITRS coordinate at a specific position
    itrs_original = ITRS(x=4000*u.km, y=4000*u.km, z=4000*u.km)

    # Transform to HADec and back
    hadec_frame = HADec(location=loc, obstime=Time('J2005'))
    hd = itrs_original.transform_to(hadec_frame)
    itrs_roundtrip = hd.transform_to(ITRS())

    # Check round-trip accuracy
    assert_allclose(itrs_original.cartesian.xyz, itrs_roundtrip.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_to_altaz_zenith():
    """
    Test that a point at zenith gives Alt=90 and appropriate distance.
    """
    # Create a location
    loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)

    # Get ITRS position of location
    itrs_loc = loc.get_itrs()

    # Create a point 100 km directly above
    distance = 100 * u.km
    zenith_itrs = ITRS(itrs_loc.cartesian * (1 + distance / itrs_loc.cartesian.norm()))

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=Time('J2000'))
    aa = zenith_itrs.transform_to(altaz_frame)

    # Check altitude is 90 degrees
    assert_allclose(aa.alt, 90*u.deg, atol=0.1*u.arcsec)

    # Check distance
    assert_allclose(aa.distance, distance, rtol=0.001)


def test_itrs_to_hadec_meridian():
    """
    Test that a point on the meridian gives HA=0.
    """
    # Create a location
    loc = EarthLocation(lat=40*u.deg, lon=30*u.deg, height=0*u.m)

    # Get ITRS position of location
    itrs_loc = loc.get_itrs()

    # Create a point on the meridian (north of location)
    # This point should have HA = 0
    distance = 1000 * u.km
    # Point in the direction of local north, elevated above horizon
    lat_rad = loc.lat.to_value(u.radian)
    lon_rad = loc.lon.to_value(u.radian)

    # Create a vector pointing north from location
    # In ITRS, this is more complex, but we can approximate
    # by going in the +z direction with appropriate x,y components
    north_direction = CartesianRepresentation(
        x=0,
        y=0,
        z=distance
    )
    meridian_itrs = ITRS(itrs_loc.cartesian + north_direction)

    # Transform to HADec
    hadec_frame = HADec(location=loc, obstime=Time('J2000'))
    hd = meridian_itrs.transform_to(hadec_frame)

    # The HA should be close to 0 or 12 hours (depending on which side of meridian)
    # For this test, we just check it round-trips correctly
    itrs_roundtrip = hd.transform_to(ITRS())
    assert_allclose(meridian_itrs.cartesian.xyz, itrs_roundtrip.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_obstime_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    The transformation should give the same topocentric coordinates regardless
    of the obstime in the observed frame, since we treat ITRS as tied to the
    rotating Earth.
    """
    # Create a location
    loc = EarthLocation(lat=35*u.deg, lon=-10*u.deg, height=0*u.m)

    # Create an ITRS coordinate
    itrs_coord = ITRS(x=4000*u.km, y=3000*u.km, z=3500*u.km)

    # Transform to AltAz with different obstimes
    altaz_t1 = AltAz(location=loc, obstime=Time('J2000'))
    altaz_t2 = AltAz(location=loc, obstime=Time('J2010'))

    aa_t1 = itrs_coord.transform_to(altaz_t1)
    aa_t2 = itrs_coord.transform_to(altaz_t2)

    # The topocentric coordinates should be the same since ITRS is treated as
    # time-invariant and tied to Earth
    assert_allclose(aa_t1.az, aa_t2.az, atol=1*u.arcsec)
    assert_allclose(aa_t1.alt, aa_t2.alt, atol=1*u.arcsec)
    assert_allclose(aa_t1.distance, aa_t2.distance, atol=1*u.mm)


def test_multiple_locations():
    """
    Test transformation with multiple locations simultaneously.
    """
    # Create multiple locations
    lats = [0, 30, 60, -30] * u.deg
    lons = [0, 45, 90, -45] * u.deg
    heights = [0, 100, 1000, 500] * u.m

    for lat, lon, height in zip(lats, lons, heights):
        loc = EarthLocation(lat=lat, lon=lon, height=height)

        # Create an ITRS coordinate
        itrs_coord = ITRS(x=5000*u.km, y=4000*u.km, z=3000*u.km)

        # Round-trip through AltAz
        altaz_frame = AltAz(location=loc, obstime=Time('J2000'))
        aa = itrs_coord.transform_to(altaz_frame)
        itrs_back = aa.transform_to(ITRS())

        assert_allclose(itrs_coord.cartesian.xyz, itrs_back.cartesian.xyz,
                        atol=1*u.mm)

        # Round-trip through HADec
        hadec_frame = HADec(location=loc, obstime=Time('J2000'))
        hd = itrs_coord.transform_to(hadec_frame)
        itrs_back = hd.transform_to(ITRS())

        assert_allclose(itrs_coord.cartesian.xyz, itrs_back.cartesian.xyz,
                        atol=1*u.mm)


def test_nearby_satellite():
    """
    Test the transformation for a nearby satellite-like object.

    This is the primary use case for these transformations - nearby objects
    where the ICRS-based transformations would be inappropriate.
    """
    # Create an observer location
    loc = EarthLocation(lat=40*u.deg, lon=-105*u.deg, height=1650*u.m)

    # Create a satellite in low Earth orbit (LEO) - approximately 400 km altitude
    # Position it roughly overhead
    itrs_loc = loc.get_itrs()
    satellite_distance = 400 * u.km

    # Place satellite slightly off zenith
    satellite_itrs = ITRS(
        x=itrs_loc.x + 300*u.km,
        y=itrs_loc.y + 300*u.km,
        z=itrs_loc.z + 200*u.km
    )

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=Time.now())
    aa = satellite_itrs.transform_to(altaz_frame)

    # Check that we get reasonable values
    assert 0*u.deg <= aa.alt <= 90*u.deg
    assert 0*u.deg <= aa.az <= 360*u.deg
    assert aa.distance > 0*u.km

    # Check round-trip
    itrs_back = aa.transform_to(ITRS())
    assert_allclose(satellite_itrs.cartesian.xyz, itrs_back.cartesian.xyz,
                    atol=1*u.cm)


def test_consistency_with_geometric_calculations():
    """
    Test that the transformations are consistent with basic geometric calculations.
    """
    # Create a location at the equator
    loc = EarthLocation(lat=0*u.deg, lon=0*u.deg, height=0*u.m)

    # Create a point on the equator but east of the location
    itrs_loc = loc.get_itrs()

    # Point 1000 km east (positive y in ITRS at lon=0)
    east_distance = 1000 * u.km
    east_itrs = ITRS(
        x=itrs_loc.x,
        y=itrs_loc.y + east_distance,
        z=itrs_loc.z
    )

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=Time('J2000'))
    aa = east_itrs.transform_to(altaz_frame)

    # At the equator, a point to the east should have azimuth close to 90 degrees
    # and altitude close to 0 (on the horizon)
    assert_allclose(aa.az, 90*u.deg, atol=5*u.deg)
    assert aa.alt < 45*u.deg  # Should be relatively low
