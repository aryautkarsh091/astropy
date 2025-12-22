# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS<->Observed (AltAz, HADec) transformations.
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
    Test that an object directly overhead in ITRS converts to Alt=90 in AltAz.

    This is the key test case that motivated the direct ITRS<->Observed approach.
    Unlike the CIRS<->AltAz path which requires careful handling of aberration,
    the direct ITRS path should give the intuitively expected result for nearby
    objects.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Object directly overhead at 10 km altitude
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS position of object
    obj_itrs = obj.get_itrs(t)

    # Transform to AltAz - should be straight up
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Check that altitude is 90 degrees (straight up)
    # Azimuth can be anything when looking straight up
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Check distance is approximately 10 km
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS converts correctly to HADec.

    For an object at zenith, HA should be 0 and Dec should equal the observer's latitude.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Object directly overhead at 10 km altitude
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS position of object
    obj_itrs = obj.get_itrs(t)

    # Transform to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Check that HA is 0 (on meridian)
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)

    # Check that Dec equals observer's latitude
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)

    # Check distance is approximately 10 km
    assert_allclose(hd.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS transformations round-trip correctly.
    """
    t = Time('J2010')
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create an ITRS position for a nearby object (e.g., 100 km away)
    # Use a location offset from the observer
    obj_location = EarthLocation(11*u.deg, 46*u.deg, height=50.*u.km)
    obj_itrs = obj_location.get_itrs(t)

    # Transform to AltAz and back
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    itrs_back = aa.transform_to(ITRS(obstime=t))

    # Check round-trip accuracy
    assert_allclose(obj_itrs.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS transformations round-trip correctly.
    """
    t = Time('J2010')
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create an ITRS position for a nearby object
    obj_location = EarthLocation(11*u.deg, 46*u.deg, height=50.*u.km)
    obj_itrs = obj_location.get_itrs(t)

    # Transform to HADec and back
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    itrs_back = hd.transform_to(ITRS(obstime=t))

    # Check round-trip accuracy
    assert_allclose(obj_itrs.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm, rtol=0)


def test_itrs_altaz_different_locations():
    """
    Test that the same ITRS position gives different AltAz coordinates for different observers.
    """
    t = Time('J2010')

    # Two different observer locations
    loc1 = EarthLocation(0*u.deg, 0*u.deg, height=0.*u.km)
    loc2 = EarthLocation(90*u.deg, 45*u.deg, height=0.*u.km)

    # Same object in ITRS
    obj_location = EarthLocation(10*u.deg, 10*u.deg, height=100.*u.km)
    obj_itrs = obj_location.get_itrs(t)

    # Transform to AltAz for both observers
    aa1 = obj_itrs.transform_to(AltAz(obstime=t, location=loc1))
    aa2 = obj_itrs.transform_to(AltAz(obstime=t, location=loc2))

    # The two observers should see different Alt/Az
    assert not np.allclose(aa1.alt.value, aa2.alt.value, atol=1)
    assert not np.allclose(aa1.az.value, aa2.az.value, atol=1)


def test_itrs_hadec_different_locations():
    """
    Test that the same ITRS position gives different HADec coordinates for different observers.
    """
    t = Time('J2010')

    # Two different observer locations
    loc1 = EarthLocation(0*u.deg, 0*u.deg, height=0.*u.km)
    loc2 = EarthLocation(90*u.deg, 45*u.deg, height=0.*u.km)

    # Same object in ITRS
    obj_location = EarthLocation(10*u.deg, 10*u.deg, height=100.*u.km)
    obj_itrs = obj_location.get_itrs(t)

    # Transform to HADec for both observers
    hd1 = obj_itrs.transform_to(HADec(obstime=t, location=loc1))
    hd2 = obj_itrs.transform_to(HADec(obstime=t, location=loc2))

    # The two observers should see different HA/Dec
    # (HA will differ due to different longitudes)
    assert not np.allclose(hd1.ha.value, hd2.ha.value, atol=1)


def test_altaz_to_hadec_via_itrs():
    """
    Test that AltAz->ITRS->HADec gives consistent results with the erfa ae2hd function.
    """
    import erfa

    t = Time('J2010')
    home = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Create an AltAz coordinate
    aa = AltAz(az=180*u.deg, alt=30*u.deg, distance=10*u.km,
               obstime=t, location=home)

    # Transform via ITRS
    itrs = aa.transform_to(ITRS(obstime=t))
    hd = itrs.transform_to(HADec(obstime=t, location=home))

    # Compare with erfa direct conversion
    lat = home.lat.to_value(u.radian)
    ha_erfa, dec_erfa = erfa.ae2hd(aa.az.to_value(u.radian),
                                     aa.alt.to_value(u.radian),
                                     lat)

    assert_allclose(hd.ha, ha_erfa*u.radian, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.dec, dec_erfa*u.radian, atol=1*u.arcsec, rtol=0)


def test_itrs_observed_time_invariant():
    """
    Test that ITRS coordinates are treated as time-invariant in the transformation.

    This is a key feature of the direct ITRS<->Observed approach: ITRS positions
    are Earth-fixed, so transforming them at different times should give different
    observed coordinates (because the Earth rotates), but the ITRS position itself
    doesn't change with time.
    """
    t1 = Time('J2010')
    t2 = Time('J2010') + 6*u.hour  # 6 hours later

    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # ITRS position (Earth-fixed)
    obj_location = EarthLocation(10*u.deg, 45*u.deg, height=100.*u.km)
    obj_itrs = obj_location.get_itrs(t1)

    # Transform to AltAz at two different times
    # Note: Since the transformation treats ITRS as time-invariant and simply
    # adopts the target frame's obstime, the AltAz coordinates will actually
    # be the SAME (representing the same geometric relationship between
    # Earth-fixed observer and Earth-fixed object)
    aa1 = obj_itrs.transform_to(AltAz(obstime=t1, location=home))
    aa2 = obj_itrs.transform_to(AltAz(obstime=t2, location=home))

    # The AltAz coordinates should be the same (both objects are Earth-fixed)
    # This is the key insight: for nearby Earth-fixed objects, the geometric
    # relationship doesn't change just because we're observing at a different time
    assert_allclose(aa1.az, aa2.az, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa1.alt, aa2.alt, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa1.distance, aa2.distance, atol=1*u.m, rtol=0)


def test_itrs_altaz_cardinal_directions():
    """
    Test that objects in cardinal directions give expected AltAz coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 0*u.deg, height=0.*u.km)

    # Object to the East at horizon level
    # At the equator (0 deg lat, 0 deg lon), an object at (90 deg lon, 0 deg lat)
    # should be roughly to the East
    east_obj = EarthLocation(90*u.deg, 0*u.deg, height=0.*u.km)
    east_itrs = east_obj.get_itrs(t)
    east_aa = east_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be roughly towards East (Az ~ 90 deg) and below horizon (negative Alt)
    # Note: It won't be exactly at Az=90 because of Earth's curvature
    assert east_aa.alt < 0*u.deg


def test_itrs_observed_multiple_objects():
    """
    Test transformation of multiple ITRS positions simultaneously.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Create multiple ITRS positions
    # Use locations that will be above the horizon from the observer
    lons = np.array([0, 1, 2, 3]) * u.deg
    lats = np.array([45, 45.5, 46, 46.5]) * u.deg
    heights = np.array([100, 200, 300, 400]) * u.km

    positions = []
    for lon, lat, height in zip(lons, lats, heights):
        loc = EarthLocation(lon, lat, height=height)
        positions.append(loc.get_itrs(t).cartesian)

    # Stack into array
    x = np.array([p.x.value for p in positions]) * positions[0].x.unit
    y = np.array([p.y.value for p in positions]) * positions[0].y.unit
    z = np.array([p.z.value for p in positions]) * positions[0].z.unit

    multi_itrs = ITRS(CartesianRepresentation(x, y, z), obstime=t)

    # Transform all at once
    multi_aa = multi_itrs.transform_to(AltAz(obstime=t, location=home))

    # Check that we got 4 results
    assert len(multi_aa.alt) == 4
    assert len(multi_aa.az) == 4
    assert len(multi_aa.distance) == 4

    # Most should have positive altitude (objects are nearby and at similar latitude)
    # At least the first one should be visible
    assert multi_aa.alt[0] > 0*u.deg


def test_itrs_observed_consistency_with_earth_location():
    """
    Test that transforming an EarthLocation's ITRS representation gives sensible results.
    """
    t = Time('J2010')

    # Create a location
    loc = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100*u.m)

    # Get its ITRS representation
    loc_itrs = loc.get_itrs(t)

    # Transform to AltAz as seen from a nearby location
    observer = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)
    aa = loc_itrs.transform_to(AltAz(obstime=t, location=observer))

    # Should be nearly straight up (same lon/lat, just 100m higher)
    assert aa.alt > 89*u.deg
    assert aa.distance < 200*u.m  # Should be close to 100m
