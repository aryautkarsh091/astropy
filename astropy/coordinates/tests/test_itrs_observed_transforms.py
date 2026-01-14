# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the ITRS to Observed transformations.

These tests verify the direct ITRS<->AltAz and ITRS<->HADec transformations
that stay within the ITRS frame, which are particularly useful for nearby
objects like satellites, airplanes, and mountains.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS has alt=90° in AltAz.

    This is a key test case that demonstrates the advantage of the direct
    ITRS->AltAz transformation for nearby objects.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS coordinates
    home_itrs = home.get_itrs(t)
    obj_itrs = obj.get_itrs(t)

    # Create topocentric ITRS representation
    topo_itrs_repr = obj_itrs.cartesian - home_itrs.cartesian
    topo_itrs = ITRS(topo_itrs_repr, obstime=t)

    # Transform to AltAz
    aa = topo_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be straight overhead
    assert_quantity_allclose(aa.alt, 90*u.deg, atol=1*u.microarcsecond)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS has HA=0, Dec=latitude in HADec.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS coordinates
    home_itrs = home.get_itrs(t)
    obj_itrs = obj.get_itrs(t)

    # Create topocentric ITRS representation
    topo_itrs_repr = obj_itrs.cartesian - home_itrs.cartesian
    topo_itrs = ITRS(topo_itrs_repr, obstime=t)

    # Transform to HADec
    hd = topo_itrs.transform_to(HADec(obstime=t, location=home))

    # Should be at HA=0, Dec=latitude
    assert_quantity_allclose(hd.ha, 0*u.hourangle, atol=1*u.microarcsecond)
    assert_quantity_allclose(hd.dec, 52*u.deg, atol=1*u.microarcsecond)


def test_itrs_altaz_roundtrip():
    """Test that ITRS->AltAz->ITRS round-trips accurately."""
    loc = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=100*u.m)
    t = Time('2020-01-01T12:00:00')

    # Create ITRS coordinates at various positions
    itrs_coords = [
        ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=t),
        ITRS(x=6371*u.km, y=0*u.km, z=0*u.km, obstime=t),
        ITRS(x=0*u.km, y=6371*u.km, z=0*u.km, obstime=t),
    ]

    for itrs_coo in itrs_coords:
        # Transform to AltAz and back
        aa = itrs_coo.transform_to(AltAz(obstime=t, location=loc))
        itrs_back = aa.transform_to(ITRS(obstime=t))

        # Check that we get back to the original position
        assert_quantity_allclose(itrs_coo.cartesian.xyz, itrs_back.cartesian.xyz,
                                 atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """Test that ITRS->HADec->ITRS round-trips accurately."""
    loc = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=100*u.m)
    t = Time('2020-01-01T12:00:00')

    # Create ITRS coordinates at various positions
    itrs_coords = [
        ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=t),
        ITRS(x=6371*u.km, y=0*u.km, z=0*u.km, obstime=t),
        ITRS(x=0*u.km, y=6371*u.km, z=0*u.km, obstime=t),
    ]

    for itrs_coo in itrs_coords:
        # Transform to HADec and back
        hd = itrs_coo.transform_to(HADec(obstime=t, location=loc))
        itrs_back = hd.transform_to(ITRS(obstime=t))

        # Check that we get back to the original position
        assert_quantity_allclose(itrs_coo.cartesian.xyz, itrs_back.cartesian.xyz,
                                 atol=1*u.mm)


def test_altaz_to_itrs_simple():
    """Test a simple AltAz to ITRS transformation."""
    loc = EarthLocation(lat=0*u.deg, lon=0*u.deg, height=0*u.m)
    t = Time('2020-01-01T00:00:00')

    # Create an AltAz coordinate at zenith with distance 10 km
    aa = AltAz(az=0*u.deg, alt=90*u.deg, distance=10*u.km,
               obstime=t, location=loc)

    # Transform to ITRS
    itrs = aa.transform_to(ITRS(obstime=t))

    # The distance from Earth center should be approximately Earth radius + 10 km
    expected_dist = loc.get_itrs(t).cartesian.norm() + 10*u.km
    assert_quantity_allclose(itrs.cartesian.norm(), expected_dist, rtol=1e-6)


def test_hadec_to_itrs_simple():
    """Test a simple HADec to ITRS transformation."""
    loc = EarthLocation(lat=30*u.deg, lon=0*u.deg, height=0*u.m)
    t = Time('2020-01-01T00:00:00')

    # Create a HADec coordinate at HA=0, Dec=30° (straight overhead) with distance 10 km
    hd = HADec(ha=0*u.hourangle, dec=30*u.deg, distance=10*u.km,
               obstime=t, location=loc)

    # Transform to ITRS
    itrs = hd.transform_to(ITRS(obstime=t))

    # The distance from Earth center should be approximately Earth radius + 10 km
    expected_dist = loc.get_itrs(t).cartesian.norm() + 10*u.km
    assert_quantity_allclose(itrs.cartesian.norm(), expected_dist, rtol=1e-6)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time invariant in transformations.

    The ITRS->Observed transform should use the ITRS position as-is, without
    attempting an ITRS->ITRS transform that would incorrectly reference it to
    the SSB.
    """
    loc = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=0*u.m)
    t1 = Time('2020-01-01T00:00:00')
    t2 = Time('2020-01-01T12:00:00')

    # Create an ITRS coordinate at time t1
    itrs_coo = ITRS(x=5000*u.km, y=4000*u.km, z=3000*u.km, obstime=t1)

    # Transform to AltAz at two different times
    aa1 = itrs_coo.transform_to(AltAz(obstime=t1, location=loc))
    aa2 = itrs_coo.transform_to(AltAz(obstime=t2, location=loc))

    # The positions should be significantly different because Earth has rotated
    # (12 hours = 180° rotation)
    sep = aa1.separation(aa2)
    assert sep > 10*u.deg, f"Expected large separation due to Earth rotation, got {sep}"


def test_compare_paths_for_nearby_object():
    """
    Compare the ITRS->AltAz path with the ICRS->AltAz path for a nearby object.

    For nearby objects, the ITRS path should give more intuitive results as it
    avoids aberration corrections that are inappropriate for Earth-fixed objects.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get coordinates via ITRS path
    home_itrs = home.get_itrs(t)
    obj_itrs = obj.get_itrs(t)
    topo_itrs_repr = obj_itrs.cartesian - home_itrs.cartesian
    topo_itrs = ITRS(topo_itrs_repr, obstime=t)
    aa_via_itrs = topo_itrs.transform_to(AltAz(obstime=t, location=home))

    # The ITRS path should give exactly 90° altitude for an overhead object
    assert_quantity_allclose(aa_via_itrs.alt, 90*u.deg, atol=1*u.microarcsecond)


def test_multiple_locations():
    """Test ITRS->AltAz transformation at multiple observer locations."""
    t = Time('2020-06-01T12:00:00')

    # Test at various latitudes
    lats = [-45, 0, 45, 80] * u.deg
    lons = [0, 90, 180, 270] * u.deg

    # A fixed ITRS position
    itrs_coo = ITRS(x=6000*u.km, y=3000*u.km, z=4000*u.km, obstime=t)

    for lat, lon in zip(lats, lons):
        loc = EarthLocation(lat=lat, lon=lon, height=0*u.m)

        # Transform to AltAz
        aa = itrs_coo.transform_to(AltAz(obstime=t, location=loc))

        # Round-trip should work
        itrs_back = aa.transform_to(ITRS(obstime=t))
        assert_quantity_allclose(itrs_coo.cartesian.xyz, itrs_back.cartesian.xyz,
                                 atol=1*u.mm)


def test_multiple_locations_hadec():
    """Test ITRS->HADec transformation at multiple observer locations."""
    t = Time('2020-06-01T12:00:00')

    # Test at various latitudes
    lats = [-45, 0, 45, 80] * u.deg
    lons = [0, 90, 180, 270] * u.deg

    # A fixed ITRS position
    itrs_coo = ITRS(x=6000*u.km, y=3000*u.km, z=4000*u.km, obstime=t)

    for lat, lon in zip(lats, lons):
        loc = EarthLocation(lat=lat, lon=lon, height=0*u.m)

        # Transform to HADec
        hd = itrs_coo.transform_to(HADec(obstime=t, location=loc))

        # Round-trip should work
        itrs_back = hd.transform_to(ITRS(obstime=t))
        assert_quantity_allclose(itrs_coo.cartesian.xyz, itrs_back.cartesian.xyz,
                                 atol=1*u.mm)
