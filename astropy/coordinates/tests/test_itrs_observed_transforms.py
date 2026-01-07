# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to observed (AltAz, HADec) transformations.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an ITRS object directly overhead transforms to Alt=90 in AltAz.

    This is the key test case for nearby objects like satellites where we
    don't want aberration corrections.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get the ITRS position of the object
    obj_itrs = obj.get_itrs(t)

    # Transform directly to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be straight overhead (Alt=90 degrees)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Distance should be preserved (10 km)
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an ITRS object directly overhead transforms correctly to HADec.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get the ITRS position of the object
    obj_itrs = obj.get_itrs(t)

    # Transform directly to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Should be at HA=0, Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)

    # Distance should be preserved (10 km)
    assert_allclose(hd.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS roundtrip preserves coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate at some arbitrary position relative to home
    home_itrs = home.get_itrs(t)
    offset = [100, 200, 300] * u.km
    obj_itrs = ITRS(home_itrs.cartesian + offset, obstime=t)

    # Transform to AltAz and back
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    obj_itrs2 = aa.transform_to(ITRS(obstime=t))

    # Should get back the same position
    assert_allclose(obj_itrs.cartesian.xyz, obj_itrs2.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS roundtrip preserves coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate at some arbitrary position relative to home
    home_itrs = home.get_itrs(t)
    offset = [100, 200, 300] * u.km
    obj_itrs = ITRS(home_itrs.cartesian + offset, obstime=t)

    # Transform to HADec and back
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    obj_itrs2 = hd.transform_to(ITRS(obstime=t))

    # Should get back the same position
    assert_allclose(obj_itrs.cartesian.xyz, obj_itrs2.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_itrs_to_altaz_multiple_locations():
    """
    Test ITRS to AltAz transformation for multiple observer locations.
    """
    t = Time('J2010')
    # Fixed object at the equator
    obj = EarthLocation(0*u.deg, 0*u.deg, height=35786.*u.km)  # GEO satellite altitude
    obj_itrs = obj.get_itrs(t)

    # Observer at the equator
    home1 = EarthLocation(0*u.deg, 0*u.deg, height=0.*u.km)
    aa1 = obj_itrs.transform_to(AltAz(obstime=t, location=home1))
    # Should be overhead
    assert aa1.alt.value > 85  # Close to 90 degrees

    # Observer at 45 degrees latitude
    home2 = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)
    aa2 = obj_itrs.transform_to(AltAz(obstime=t, location=home2))
    # Should be lower in the sky
    assert aa2.alt.value < aa1.alt.value


def test_itrs_obstime_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant in the transform.

    This is a key feature: we don't want ITRS->ITRS transforms that move
    the coordinate through space.
    """
    t1 = Time('J2010')
    t2 = Time('J2015')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get the ITRS position of the object at time t1
    obj_itrs = obj.get_itrs(t1)

    # Transform to AltAz at two different times
    # The ITRS position should be treated as fixed on Earth
    aa1 = obj_itrs.transform_to(AltAz(obstime=t1, location=home))
    aa2 = obj_itrs.transform_to(AltAz(obstime=t2, location=home))

    # Both should give the same result (overhead)
    assert_allclose(aa1.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa2.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa1.distance, aa2.distance, atol=1*u.m, rtol=0)


def test_altaz_to_itrs_with_different_obstimes():
    """
    Test that transforming from AltAz to ITRS adopts the target frame's obstime.
    """
    t1 = Time('J2010')
    t2 = Time('J2015')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an AltAz coordinate
    aa = AltAz(az=180*u.deg, alt=45*u.deg, distance=100*u.km,
               obstime=t1, location=home)

    # Transform to ITRS with different obstime
    itrs = aa.transform_to(ITRS(obstime=t2))

    # The resulting ITRS should have the target obstime
    assert itrs.obstime == t2


def test_consistency_with_cirs_path():
    """
    Test that ITRS->AltAz is consistent with ITRS->CIRS->AltAz for
    topocentric positions.

    For truly topocentric coordinates (formed by subtracting observer location
    in ITRS), both paths should give similar results.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create a topocentric ITRS position
    home_itrs = home.get_itrs(t)
    offset = [100, 0, 100] * u.km  # Some offset from home
    obj_itrs = ITRS(home_itrs.cartesian + offset, obstime=t)

    # Direct path: ITRS -> AltAz
    aa_direct = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Via CIRS: ITRS -> CIRS -> AltAz
    cirs = obj_itrs.transform_to(CIRS(obstime=t, location=home))
    aa_via_cirs = cirs.transform_to(AltAz(obstime=t, location=home))

    # Should be reasonably close (within arcminutes due to aberration differences)
    # Note: They won't be exactly the same because the CIRS path includes
    # aberration corrections that the direct ITRS path intentionally omits
    assert_allclose(aa_direct.alt, aa_via_cirs.alt, atol=5*u.arcmin)
    assert_allclose(aa_direct.distance, aa_via_cirs.distance, rtol=1e-6)


def test_itrs_to_altaz_north_south():
    """
    Test ITRS to AltAz transformation for objects to the north and south.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Object to the north (at same longitude, higher latitude)
    obj_north = EarthLocation(0*u.deg, 60*u.deg, height=10.*u.km)
    obj_north_itrs = obj_north.get_itrs(t)
    aa_north = obj_north_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should have azimuth close to 0 (north)
    assert_allclose(aa_north.az.wrap_at(360*u.deg), 0*u.deg,
                    atol=1*u.deg, rtol=0)

    # Object to the south (at same longitude, lower latitude)
    obj_south = EarthLocation(0*u.deg, 30*u.deg, height=10.*u.km)
    obj_south_itrs = obj_south.get_itrs(t)
    aa_south = obj_south_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should have azimuth close to 180 (south)
    assert_allclose(aa_south.az, 180*u.deg, atol=1*u.deg, rtol=0)


def test_itrs_to_hadec_east_west():
    """
    Test ITRS to HADec transformation for objects to the east and west.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Object to the east (different longitude, same latitude)
    obj_east = EarthLocation(10*u.deg, 45*u.deg, height=10.*u.km)
    obj_east_itrs = obj_east.get_itrs(t)
    hd_east = obj_east_itrs.transform_to(HADec(obstime=t, location=home))

    # Should have negative hour angle (east)
    assert hd_east.ha.value < 0

    # Object to the west (different longitude, same latitude)
    obj_west = EarthLocation(-10*u.deg, 45*u.deg, height=10.*u.km)
    obj_west_itrs = obj_west.get_itrs(t)
    hd_west = obj_west_itrs.transform_to(HADec(obstime=t, location=home))

    # Should have positive hour angle (west)
    assert hd_west.ha.value > 0
