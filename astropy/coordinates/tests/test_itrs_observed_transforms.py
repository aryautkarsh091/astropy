# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS<->Observed (AltAz, HADec) transformations.

These tests ensure that the direct ITRS transformations work correctly for
nearby objects like satellites, where topocentric vs geocentric differences matter.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS, GCRS
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS gives Alt=90 in AltAz.

    This is the key test case - for nearby objects (satellites, mountains, etc.),
    the direct ITRS->AltAz transform should give the correct topocentric position
    without the aberration issues that arise from going through intermediate frames.
    """
    t = Time('J2010')
    # Object at 10 km altitude directly above the observer
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    obj_itrs = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km).get_itrs(t)

    # Transform to AltAz - should be directly overhead
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Check that altitude is 90 degrees (azimuth can be anything when overhead)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Check distance is approximately the height difference
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS gives correct HADec coordinates.

    For an object overhead, HA should be 0 and Dec should equal the latitude.
    """
    t = Time('J2010')
    # Object at 10 km altitude directly above the observer
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    obj_itrs = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km).get_itrs(t)

    # Transform to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Check that HA is 0 and Dec equals latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)

    # Check distance is approximately the height difference
    assert_allclose(hd.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS round-trips correctly.
    """
    t = Time('J2010')
    home = EarthLocation(120*u.deg, -35*u.deg, height=0.*u.km)

    # Create an ITRS coordinate at various positions
    lon = np.array([120, 121, 119, 120]) * u.deg
    lat = np.array([-35, -36, -34, -35]) * u.deg
    height = np.array([100, 200, 150, 50]) * u.km

    for lo, la, h in zip(lon, lat, height):
        obj_itrs = EarthLocation(lo, la, height=h).get_itrs(t)

        # Transform to AltAz and back
        aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
        obj_itrs2 = aa.transform_to(ITRS(obstime=t))

        # Check round-trip accuracy
        assert_allclose(obj_itrs.cartesian.xyz, obj_itrs2.cartesian.xyz,
                       atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS round-trips correctly.
    """
    t = Time('J2010')
    home = EarthLocation(120*u.deg, -35*u.deg, height=0.*u.km)

    # Create an ITRS coordinate at various positions
    lon = np.array([120, 121, 119, 120]) * u.deg
    lat = np.array([-35, -36, -34, -35]) * u.deg
    height = np.array([100, 200, 150, 50]) * u.km

    for lo, la, h in zip(lon, lat, height):
        obj_itrs = EarthLocation(lo, la, height=h).get_itrs(t)

        # Transform to HADec and back
        hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
        obj_itrs2 = hd.transform_to(ITRS(obstime=t))

        # Check round-trip accuracy
        assert_allclose(obj_itrs.cartesian.xyz, obj_itrs2.cartesian.xyz,
                       atol=1*u.mm, rtol=0)


def test_itrs_observed_different_times():
    """
    Test that ITRS coordinates are treated as time-invariant.

    The key feature of the direct ITRS transform is that it doesn't attempt
    to sync obstimes, since ITRS coordinates are tied to the Earth's surface.
    """
    t1 = Time('J2010')
    t2 = Time('J2015')
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)

    # Object at a fixed location on Earth
    obj_loc = EarthLocation(1*u.deg, 53*u.deg, height=10.*u.km)
    obj_itrs_t1 = obj_loc.get_itrs(t1)
    obj_itrs_t2 = obj_loc.get_itrs(t2)

    # The ITRS coordinates should be essentially the same
    # (small differences due to tectonic motion, etc. are ignored here)
    assert_allclose(obj_itrs_t1.cartesian.xyz, obj_itrs_t2.cartesian.xyz,
                   atol=1*u.m, rtol=1e-6)

    # Transform to AltAz at different times
    # Since the object is at a fixed Earth location, AltAz should be similar
    # at both times (modulo Earth rotation)
    aa1 = obj_itrs_t1.transform_to(AltAz(obstime=t1, location=home))
    aa2 = obj_itrs_t2.transform_to(AltAz(obstime=t2, location=home))

    # At least distance should be the same
    assert_allclose(aa1.distance, aa2.distance, atol=1*u.m, rtol=0)


def test_itrs_altaz_multiple_locations():
    """
    Test that the same ITRS position gives different AltAz at different observer locations.
    """
    t = Time('J2010')

    # Object at a fixed ITRS position
    obj_loc = EarthLocation(0*u.deg, 45*u.deg, height=100.*u.km)
    obj_itrs = obj_loc.get_itrs(t)

    # Observers at different locations
    loc1 = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)
    loc2 = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Transform to AltAz from each location
    aa1 = obj_itrs.transform_to(AltAz(obstime=t, location=loc1))
    aa2 = obj_itrs.transform_to(AltAz(obstime=t, location=loc2))

    # Should be overhead at loc1
    assert_allclose(aa1.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Should NOT be overhead at loc2
    assert aa2.alt < 89*u.deg


def test_itrs_hadec_multiple_locations():
    """
    Test that the same ITRS position gives different HADec at different observer locations.
    """
    t = Time('J2010')

    # Object at a fixed ITRS position
    obj_loc = EarthLocation(0*u.deg, 45*u.deg, height=100.*u.km)
    obj_itrs = obj_loc.get_itrs(t)

    # Observers at different locations
    loc1 = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)
    loc2 = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    # Transform to HADec from each location
    hd1 = obj_itrs.transform_to(HADec(obstime=t, location=loc1))
    hd2 = obj_itrs.transform_to(HADec(obstime=t, location=loc2))

    # Should be at HA=0, Dec=45 at loc1
    assert_allclose(hd1.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd1.dec, 45*u.deg, atol=1*u.arcsec, rtol=0)

    # Should have different HA at loc2 (longitude difference)
    assert abs(hd2.ha - hd1.ha) > 0.1*u.hourangle


def test_itrs_observed_horizon():
    """
    Test objects at the horizon.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Create an object on the horizon (altitude = 0)
    # This requires some geometric calculation
    # For simplicity, we test that an object far to the East is at low altitude
    obj_loc = EarthLocation(90*u.deg, 45*u.deg, height=0.*u.km)
    obj_itrs = obj_loc.get_itrs(t)

    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be at low altitude (not exactly 0 due to curvature, but should be < 10 deg)
    assert aa.alt < 10*u.deg
    assert aa.alt > -10*u.deg  # Accounting for Earth's curvature


def test_compare_itrs_via_cirs():
    """
    Compare the direct ITRS->AltAz transform with the ITRS->CIRS->AltAz route
    for distant objects.

    For very distant objects, both routes should give similar results.
    For nearby objects, they will differ due to aberration treatment.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)

    # Test with a somewhat distant object (1000 km altitude)
    obj_loc = EarthLocation(1*u.deg, 53*u.deg, height=1000.*u.km)
    obj_itrs = obj_loc.get_itrs(t)

    # Direct ITRS->AltAz
    aa_direct = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Via CIRS
    obj_cirs = obj_itrs.transform_to(CIRS(obstime=t, location=home))
    aa_via_cirs = obj_cirs.transform_to(AltAz(obstime=t, location=home))

    # For objects at 1000 km, differences should be small but measurable
    # We just verify that both transforms succeed and give reasonable results
    assert aa_direct.alt > 60*u.deg  # Should be at high altitude
    assert aa_via_cirs.alt > 60*u.deg

    # Distances should be similar
    assert_allclose(aa_direct.distance, aa_via_cirs.distance, rtol=0.01)


def test_itrs_observed_arrays():
    """
    Test that array inputs work correctly.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Create array of ITRS positions
    n = 10
    lon = np.linspace(-10, 10, n) * u.deg
    lat = np.linspace(35, 55, n) * u.deg
    height = np.linspace(10, 100, n) * u.km

    # Create ITRS coordinates as an array
    itrs_list = [EarthLocation(lo, la, height=h).get_itrs(t)
                 for lo, la, h in zip(lon, lat, height)]

    # Stack them into a single coordinate object
    from astropy.coordinates import CartesianRepresentation
    xyz = np.array([c.cartesian.xyz.value for c in itrs_list]).T * itrs_list[0].cartesian.xyz.unit
    itrs_array = ITRS(CartesianRepresentation(xyz[0], xyz[1], xyz[2]), obstime=t)

    # Transform to AltAz
    aa = itrs_array.transform_to(AltAz(obstime=t, location=home))

    # Verify we got an array result
    assert aa.shape == (n,)
    assert len(aa.alt) == n

    # Transform back
    itrs_back = aa.transform_to(ITRS(obstime=t))

    # Check round-trip
    assert_allclose(itrs_array.cartesian.xyz, itrs_back.cartesian.xyz,
                   atol=1*u.mm, rtol=0)


def test_itrs_to_altaz_north_pole():
    """
    Test transformation at the North Pole.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 90*u.deg, height=0.*u.km)

    # Object above the North Pole
    obj_loc = EarthLocation(0*u.deg, 90*u.deg, height=10.*u.km)
    obj_itrs = obj_loc.get_itrs(t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be overhead
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_to_altaz_south_pole():
    """
    Test transformation at the South Pole.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, -90*u.deg, height=0.*u.km)

    # Object above the South Pole
    obj_loc = EarthLocation(0*u.deg, -90*u.deg, height=10.*u.km)
    obj_itrs = obj_loc.get_itrs(t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be overhead
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_to_altaz_equator():
    """
    Test transformation at the equator.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 0*u.deg, height=0.*u.km)

    # Object above the equator
    obj_loc = EarthLocation(0*u.deg, 0*u.deg, height=10.*u.km)
    obj_itrs = obj_loc.get_itrs(t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be overhead
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_direct_approach_vs_cirs():
    """
    Demonstrate the direct ITRS approach for nearby objects.

    This test shows the key advantage of the direct ITRS->AltAz transformation:
    it gives the correct topocentric position for nearby objects without the
    complications of geocentric vs topocentric aberration that arise when going
    through CIRS or other intermediate frames.

    This is the simplified version of test_straight_overhead from
    test_intermediate_transformations.py, showing that the direct ITRS approach
    is much more intuitive for nearby objects.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # The direct approach: just get the ITRS position and transform
    obj_itrs = obj.get_itrs(t)
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Check AltAz - object should be directly overhead
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)

    # Check HADec - should be at HA=0, Dec=latitude
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_satellite_like_object():
    """
    Test a satellite-like scenario at ISS altitude (~400 km).

    This demonstrates the use case that motivated this transformation:
    observing satellites and other nearby objects from the ground.
    """
    t = Time('2020-01-01T12:00:00')
    # Ground station
    ground = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Satellite passing nearly overhead
    sat_loc = EarthLocation(lon=10*u.deg, lat=46*u.deg, height=400*u.km)
    sat_itrs = sat_loc.get_itrs(t)

    # Transform to observer's AltAz frame
    sat_altaz = sat_itrs.transform_to(AltAz(obstime=t, location=ground))

    # Satellite should be at high altitude
    assert sat_altaz.alt > 80*u.deg
    assert sat_altaz.alt < 90*u.deg  # Not exactly overhead due to lat difference

    # Distance should be reasonable for a satellite
    assert sat_altaz.distance > 400*u.km
    assert sat_altaz.distance < 450*u.km  # A bit more due to slant distance

    # Round-trip should work
    sat_itrs_back = sat_altaz.transform_to(ITRS(obstime=t))
    assert_allclose(sat_itrs.cartesian.xyz, sat_itrs_back.cartesian.xyz,
                   atol=1*u.mm, rtol=0)
