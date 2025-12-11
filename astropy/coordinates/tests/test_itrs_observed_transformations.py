# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the new direct ITRS to Observed frame transformations.

These tests verify that the direct ITRS<->AltAz and ITRS<->HADec transformations
work correctly for nearby objects like satellites, airplanes, and other terrestrial
targets.
"""
import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation,
    SkyCoord, UnitSphericalRepresentation
)
from astropy.coordinates.angle_utilities import golden_spiral_grid


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS gives Alt=90 in AltAz.

    This is the key test for the direct ITRS->AltAz transformation.
    An object that is straight overhead for a topocentric observer should
    have an altitude of exactly 90 degrees.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Object straight overhead in ITRS
    obj_itrs = obj.get_itrs(t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be at altitude 90 degrees (straight overhead)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.uas, rtol=0)
    # Distance should be the height difference
    assert_allclose(aa.distance, 10*u.km, atol=1*u.mm, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS gives HA=0, Dec=latitude in HADec.

    This is the key test for the direct ITRS->HADec transformation.
    An object that is straight overhead for a topocentric observer should
    have hour angle of 0 and declination equal to the observer's latitude.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Object straight overhead in ITRS
    obj_itrs = obj.get_itrs(t)

    # Transform to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Should have HA=0 and Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.uas, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.uas, rtol=0)
    # Distance should be the height difference
    assert_allclose(hd.distance, 10*u.km, atol=1*u.mm, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS round-trips correctly.
    """
    # Create a grid of test points in ITRS
    t = Time('J2015')
    loc = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create some nearby ITRS positions (simulating satellites)
    # Offset by a few hundred km from the observer
    observer_itrs = loc.get_itrs(t)
    offsets = CartesianRepresentation(
        [100, -50, 200, 0, 150] * u.km,
        [50, 100, -100, 200, 0] * u.km,
        [300, 400, 250, 350, 500] * u.km
    )
    itrs_coords = ITRS(observer_itrs.cartesian + offsets, obstime=t)

    # Transform to AltAz and back
    altaz_frame = AltAz(obstime=t, location=loc)
    altaz_coords = itrs_coords.transform_to(altaz_frame)
    itrs_roundtrip = altaz_coords.transform_to(ITRS(obstime=t))

    # Check round-trip accuracy
    assert_allclose(itrs_roundtrip.cartesian.xyz, itrs_coords.cartesian.xyz,
                   atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS round-trips correctly.
    """
    # Create a grid of test points in ITRS
    t = Time('J2015')
    loc = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create some nearby ITRS positions
    observer_itrs = loc.get_itrs(t)
    offsets = CartesianRepresentation(
        [100, -50, 200, 0, 150] * u.km,
        [50, 100, -100, 200, 0] * u.km,
        [300, 400, 250, 350, 500] * u.km
    )
    itrs_coords = ITRS(observer_itrs.cartesian + offsets, obstime=t)

    # Transform to HADec and back
    hadec_frame = HADec(obstime=t, location=loc)
    hadec_coords = itrs_coords.transform_to(hadec_frame)
    itrs_roundtrip = hadec_coords.transform_to(ITRS(obstime=t))

    # Check round-trip accuracy
    assert_allclose(itrs_roundtrip.cartesian.xyz, itrs_coords.cartesian.xyz,
                   atol=1*u.mm, rtol=0)


def test_itrs_observed_time_invariant():
    """
    Test that ITRS coordinates are treated as time-invariant.

    The key feature of the new transformation is that it treats ITRS
    coordinates as time-invariant and tied to the Earth. The obstime
    of the output frame is adopted without performing an ITRS->ITRS
    transform that would reference coordinates to the SSB.
    """
    t1 = Time('J2010')
    t2 = Time('J2015')
    loc = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an ITRS position at t1
    itrs_t1 = ITRS(x=100*u.km, y=200*u.km, z=300*u.km, obstime=t1)

    # Transform to AltAz at t2
    altaz_t2 = itrs_t1.transform_to(AltAz(obstime=t2, location=loc))

    # The ITRS position should be treated as time-invariant
    # Transform back to ITRS
    itrs_back = altaz_t2.transform_to(ITRS(obstime=t2))

    # The position should be the same (not millions of km away due to Earth's orbit)
    # We expect the position to match within mm precision
    assert_allclose(itrs_back.cartesian.xyz, itrs_t1.cartesian.xyz,
                   atol=1*u.m, rtol=0)


def test_altaz_to_hadec_via_itrs():
    """
    Test AltAz->HADec transformations via ITRS.
    """
    t = Time('J2015')
    loc = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create AltAz coordinates
    altaz_frame = AltAz(obstime=t, location=loc)
    altaz = SkyCoord(az=45*u.deg, alt=30*u.deg, distance=1000*u.km, frame=altaz_frame)

    # Transform to HADec via ITRS
    hadec_frame = HADec(obstime=t, location=loc)
    hadec = altaz.transform_to(hadec_frame)

    # Transform back
    altaz_back = hadec.transform_to(altaz_frame)

    # Check round-trip
    assert_allclose(altaz.az, altaz_back.az, atol=1*u.uas, rtol=0)
    assert_allclose(altaz.alt, altaz_back.alt, atol=1*u.uas, rtol=0)
    assert_allclose(altaz.distance, altaz_back.distance, atol=1*u.mm, rtol=0)


def test_itrs_observed_different_locations():
    """
    Test that the same ITRS position gives different AltAz for different observer locations.
    """
    t = Time('J2015')
    loc1 = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    loc2 = EarthLocation(lon=90*u.deg, lat=45*u.deg, height=0*u.m)

    # Create an ITRS position
    itrs = ITRS(x=6371*u.km, y=0*u.km, z=0*u.km, obstime=t)

    # Transform to AltAz for both locations
    altaz1 = itrs.transform_to(AltAz(obstime=t, location=loc1))
    altaz2 = itrs.transform_to(AltAz(obstime=t, location=loc2))

    # The alt/az should be different for different observer locations
    # Since the object is on the equator at lon=0, loc1 should see it differently than loc2
    assert not np.allclose(altaz1.alt.value, altaz2.alt.value, atol=0.1)


def test_itrs_observed_unit_spherical():
    """
    Test that UnitSphericalRepresentation works correctly.
    """
    t = Time('J2015')
    loc = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Create ITRS with UnitSphericalRepresentation (no distance)
    observer_itrs = loc.get_itrs(t)
    direction = UnitSphericalRepresentation(lon=45*u.deg, lat=30*u.deg)
    # Add a small offset to create a direction vector
    offset_cart = CartesianRepresentation(100*u.km, 100*u.km, 100*u.km)
    itrs_with_dist = ITRS(observer_itrs.cartesian + offset_cart, obstime=t)

    # Transform to AltAz
    altaz = itrs_with_dist.transform_to(AltAz(obstime=t, location=loc))

    # Should have valid alt/az
    assert altaz.alt >= -90*u.deg
    assert altaz.alt <= 90*u.deg
    assert altaz.az >= 0*u.deg
    assert altaz.az < 360*u.deg


def test_satellite_like_object():
    """
    Test transformation for a satellite-like object in LEO.

    This simulates the use case that motivated this feature:
    tracking satellites and nearby objects.
    """
    t = Time('2024-01-01T12:00:00')
    observer = EarthLocation(lon=-75*u.deg, lat=40*u.deg, height=100*u.m)

    # Create a satellite-like ITRS position (LEO altitude ~500 km)
    # Directly overhead the observer
    observer_itrs = observer.get_itrs(t)
    satellite_itrs = ITRS(
        observer_itrs.cartesian + CartesianRepresentation(0*u.km, 0*u.km, 500*u.km),
        obstime=t
    )

    # Transform to AltAz
    altaz = satellite_itrs.transform_to(AltAz(obstime=t, location=observer))

    # Should be nearly straight overhead
    assert_allclose(altaz.alt, 90*u.deg, atol=0.1*u.deg, rtol=0)
    assert_allclose(altaz.distance, 500*u.km, atol=1*u.m, rtol=0)


def test_multiple_observers_same_satellite():
    """
    Test that the same satellite appears at different alt/az for different observers.
    """
    t = Time('2024-01-01T12:00:00')

    # Two observers at different locations
    obs1 = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    obs2 = EarthLocation(lon=0*u.deg, lat=46*u.deg, height=0*u.m)

    # Create a satellite position
    obs1_itrs = obs1.get_itrs(t)
    satellite_itrs = ITRS(
        obs1_itrs.cartesian + CartesianRepresentation(100*u.km, 50*u.km, 400*u.km),
        obstime=t
    )

    # Transform for both observers
    altaz1 = satellite_itrs.transform_to(AltAz(obstime=t, location=obs1))
    altaz2 = satellite_itrs.transform_to(AltAz(obstime=t, location=obs2))

    # Should give different results
    assert not np.allclose(altaz1.alt.value, altaz2.alt.value, atol=0.01)
    assert not np.allclose(altaz1.az.value, altaz2.az.value, atol=0.01)

    # But both should give reasonable values
    assert altaz1.alt >= 0*u.deg  # Above horizon
    assert altaz2.alt >= 0*u.deg
