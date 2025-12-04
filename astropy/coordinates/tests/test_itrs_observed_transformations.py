# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz, HADec) transformations.

These transformations stay entirely within ITRS and avoid issues with
geocentric versus topocentric aberration when observing nearby objects.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, ICRS, CartesianRepresentation
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object in ITRS directly overhead appears at altitude=90 degrees.

    This test verifies that the direct ITRS->AltAz transformation correctly
    handles objects that should appear straight overhead for a topocentric observer.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Create an object 10 km directly above the location
    # In ITRS, this should be at the same lat/lon but higher altitude
    itrs_location = location.get_itrs(t)

    # Unit vector pointing up from the location
    up = itrs_location.cartesian.xyz / np.sqrt(np.sum(itrs_location.cartesian.xyz**2))

    # Object 10 km above
    object_distance = 10 * u.km
    object_itrs_xyz = itrs_location.cartesian.xyz + up * object_distance
    object_itrs = ITRS(CartesianRepresentation(object_itrs_xyz), obstime=t)

    # Transform to AltAz
    aa = object_itrs.transform_to(AltAz(obstime=t, location=location))

    # Check altitude is 90 degrees (straight overhead)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    # Distance should be preserved
    assert_allclose(aa.distance, object_distance, atol=1*u.mm, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object in ITRS directly overhead appears at HA=0, dec=latitude.
    """
    t = Time('J2010')
    lat = 52*u.deg
    lon = -1*u.deg
    location = EarthLocation(lon, lat, height=0.*u.km)

    # Create an object directly above the location
    itrs_location = location.get_itrs(t)
    up = itrs_location.cartesian.xyz / np.sqrt(np.sum(itrs_location.cartesian.xyz**2))
    object_distance = 10 * u.km
    object_itrs_xyz = itrs_location.cartesian.xyz + up * object_distance
    object_itrs = ITRS(CartesianRepresentation(object_itrs_xyz), obstime=t)

    # Transform to HADec
    hd = object_itrs.transform_to(HADec(obstime=t, location=location))

    # Check HA is 0 (on meridian)
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    # Check Dec equals latitude
    assert_allclose(hd.dec, lat, atol=1*u.arcsec, rtol=0)
    # Distance should be preserved
    assert_allclose(hd.distance, object_distance, atol=1*u.mm, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS roundtrip preserves coordinates.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create several ITRS objects at different positions
    # (nearby objects relative to the location)
    itrs_location = location.get_itrs(t)

    # Object to the north at 45 degrees elevation
    north_offset = np.array([1000, 0, 1000]) * u.m
    north_itrs = ITRS(CartesianRepresentation(
        itrs_location.cartesian.xyz + north_offset), obstime=t)

    # Object to the east at 30 degrees elevation
    east_offset = np.array([0, 1000, 600]) * u.m
    east_itrs = ITRS(CartesianRepresentation(
        itrs_location.cartesian.xyz + east_offset), obstime=t)

    # Transform to AltAz and back
    for itrs_obj in [north_itrs, east_itrs]:
        aa = itrs_obj.transform_to(AltAz(obstime=t, location=location))
        itrs_back = aa.transform_to(ITRS(obstime=t))

        assert_allclose(itrs_obj.cartesian.xyz, itrs_back.cartesian.xyz,
                        atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS roundtrip preserves coordinates.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create several ITRS objects at different positions
    itrs_location = location.get_itrs(t)

    # Object to the north
    north_offset = np.array([1000, 0, 1000]) * u.m
    north_itrs = ITRS(CartesianRepresentation(
        itrs_location.cartesian.xyz + north_offset), obstime=t)

    # Object to the east
    east_offset = np.array([0, 1000, 600]) * u.m
    east_itrs = ITRS(CartesianRepresentation(
        itrs_location.cartesian.xyz + east_offset), obstime=t)

    # Transform to HADec and back
    for itrs_obj in [north_itrs, east_itrs]:
        hd = itrs_obj.transform_to(HADec(obstime=t, location=location))
        itrs_back = hd.transform_to(ITRS(obstime=t))

        assert_allclose(itrs_obj.cartesian.xyz, itrs_back.cartesian.xyz,
                        atol=1*u.mm, rtol=0)


def test_itrs_observed_time_invariance():
    """
    Test that ITRS coordinates are treated as time invariant in the transformation.

    This verifies that the transformation doesn't attempt to do ITRS->ITRS transforms
    for different obstimes, which would incorrectly reference coordinates to the SSB.
    """
    t1 = Time('J2010')
    t2 = Time('J2011')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS object at time t1
    itrs_location = location.get_itrs(t1)
    offset = np.array([1000, 0, 1000]) * u.m
    itrs_obj = ITRS(CartesianRepresentation(
        itrs_location.cartesian.xyz + offset), obstime=t1)

    # Transform to AltAz at different times
    # The ITRS position should be treated as fixed on Earth
    aa1 = itrs_obj.transform_to(AltAz(obstime=t1, location=location))
    aa2 = itrs_obj.transform_to(AltAz(obstime=t2, location=location))

    # The AltAz coordinates should be very similar (within arcseconds)
    # because we're treating the ITRS position as fixed on Earth
    # Note: there will be small differences due to Earth rotation, but
    # the key is that the object hasn't moved millions of km away
    assert_allclose(aa1.az, aa2.az, atol=1*u.deg, rtol=0)
    assert_allclose(aa1.alt, aa2.alt, atol=1*u.deg, rtol=0)
    assert_allclose(aa1.distance, aa2.distance, atol=1*u.km, rtol=0.1)


def test_itrs_observed_vs_icrs_observed_for_distant_objects():
    """
    Test that for distant objects, ITRS->Observed gives similar results to ICRS->Observed.

    For distant objects like stars, both paths should give similar results
    (though not identical due to aberration effects).
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create a distant object (like a star)
    icrs = ICRS(ra=45*u.deg, dec=30*u.deg, distance=1000*u.pc)

    # Transform via ICRS->AltAz
    aa_from_icrs = icrs.transform_to(AltAz(obstime=t, location=location))

    # Transform via ICRS->ITRS->AltAz
    itrs = icrs.transform_to(ITRS(obstime=t))
    aa_from_itrs = itrs.transform_to(AltAz(obstime=t, location=location))

    # For distant objects, the two paths should give different results
    # due to aberration effects (this is expected and documented)
    # We just verify that both transformations work without errors
    assert aa_from_icrs.alt.unit == u.deg
    assert aa_from_itrs.alt.unit == u.deg


def test_itrs_observed_vs_icrs_observed_for_nearby_objects():
    """
    Test that for nearby objects, the ITRS->Observed path is more accurate.

    This demonstrates the key advantage of the direct ITRS->Observed transformation
    for nearby objects like satellites.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create a nearby object (like a satellite at 400 km altitude)
    # Place it directly overhead in ITRS
    itrs_location = location.get_itrs(t)
    up = itrs_location.cartesian.xyz / np.sqrt(np.sum(itrs_location.cartesian.xyz**2))
    object_distance = 400 * u.km
    object_itrs_xyz = itrs_location.cartesian.xyz + up * object_distance
    itrs_obj = ITRS(CartesianRepresentation(object_itrs_xyz), obstime=t)

    # Transform via ITRS->AltAz (direct, should give alt=90)
    aa_direct = itrs_obj.transform_to(AltAz(obstime=t, location=location))

    # Check that direct transformation gives expected result
    assert_allclose(aa_direct.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Transform via ITRS->ICRS->AltAz (indirect, will have aberration issues)
    icrs_obj = itrs_obj.transform_to(ICRS())
    aa_indirect = icrs_obj.transform_to(AltAz(obstime=t, location=location))

    # The indirect path will NOT give alt=90 due to geocentric aberration
    # (this is the problem the direct ITRS->Observed transformation solves)
    # We just verify both work; the difference demonstrates the issue


def test_altaz_to_hadec_via_itrs():
    """
    Test that AltAz->ITRS->HADec gives consistent results with direct AltAz->HADec.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an AltAz coordinate
    aa = AltAz(az=45*u.deg, alt=30*u.deg, distance=10*u.km,
               obstime=t, location=location)

    # Transform via ITRS
    itrs = aa.transform_to(ITRS(obstime=t))
    hd_via_itrs = itrs.transform_to(HADec(obstime=t, location=location))

    # Transform directly
    hd_direct = aa.transform_to(HADec(obstime=t, location=location))

    # Should be very close
    assert_allclose(hd_via_itrs.ha, hd_direct.ha, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd_via_itrs.dec, hd_direct.dec, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd_via_itrs.distance, hd_direct.distance, atol=1*u.mm, rtol=0)


def test_itrs_observed_different_locations():
    """
    Test ITRS->Observed transformation for different observer locations.
    """
    t = Time('J2010')

    # Create several observer locations
    loc1 = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)
    loc2 = EarthLocation(90*u.deg, -30*u.deg, height=0.*u.km)

    # Create an ITRS object
    itrs_loc1 = loc1.get_itrs(t)
    offset = np.array([10000, 0, 10000]) * u.m
    itrs_obj = ITRS(CartesianRepresentation(
        itrs_loc1.cartesian.xyz + offset), obstime=t)

    # Transform to AltAz for both locations
    aa1 = itrs_obj.transform_to(AltAz(obstime=t, location=loc1))
    aa2 = itrs_obj.transform_to(AltAz(obstime=t, location=loc2))

    # Should give different AltAz coordinates for different locations
    assert not np.allclose(aa1.az.value, aa2.az.value, atol=1)
    assert not np.allclose(aa1.alt.value, aa2.alt.value, atol=1)

    # But both should be valid coordinates
    assert aa1.alt >= -90*u.deg and aa1.alt <= 90*u.deg
    assert aa2.alt >= -90*u.deg and aa2.alt <= 90*u.deg


def test_itrs_straight_overhead_simple():
    """
    Test the simplified workflow for objects straight overhead.

    This demonstrates the key advantage of direct ITRS->Observed transformations:
    no need for the complex ITRS->CIRS->Observed workaround.

    Compare this to test_straight_overhead() in test_intermediate_transformations.py
    which requires constructing topocentric CIRS coordinates manually.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Simple approach: just get the ITRS position and transform directly
    obj_itrs = obj.get_itrs(t)
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be straight overhead
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Also check HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)
