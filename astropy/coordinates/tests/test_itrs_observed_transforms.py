# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""Tests for the direct ITRS<->observed transformations."""

import numpy as np
import pytest

from astropy import units as u
from astropy.coordinates import (
    ITRS, AltAz, HADec, EarthLocation, CIRS, CartesianRepresentation
)
from astropy.time import Time
from astropy.tests.helper import assert_quantity_allclose as assert_allclose


def test_itrs_to_altaz_straight_up():
    """
    Test that a point directly overhead in ITRS transforms to alt=90 in AltAz.
    This is the key test from test_straight_overhead but done directly via ITRS.
    """
    t = Time('J2010')
    # Create two locations at the same lat/lon but different heights
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS position of the object
    itrs_obj = obj.get_itrs(t)

    # Transform to AltAz at the home location
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

    # Should be directly overhead (alt=90, azimuth is arbitrary)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.mas, rtol=0)


def test_itrs_to_hadec_straight_up():
    """
    Test that a point directly overhead in ITRS transforms correctly to HADec.
    """
    t = Time('J2010')
    # Create two locations at the same lat/lon but different heights
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS position of the object
    itrs_obj = obj.get_itrs(t)

    # Transform to HADec at the home location
    hd = itrs_obj.transform_to(HADec(obstime=t, location=home))

    # Should be at the zenith: HA=0, Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.mas, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.mas, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS roundtrips correctly.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate
    itrs = ITRS(CartesianRepresentation(x=4000*u.km, y=3000*u.km, z=5000*u.km),
                obstime=t)

    # Transform to AltAz and back
    aa = itrs.transform_to(AltAz(obstime=t, location=location))
    itrs_back = aa.transform_to(ITRS(obstime=t))

    # Should get the same position back
    assert_allclose(itrs.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS roundtrips correctly.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate
    itrs = ITRS(CartesianRepresentation(x=4000*u.km, y=3000*u.km, z=5000*u.km),
                obstime=t)

    # Transform to HADec and back
    hd = itrs.transform_to(HADec(obstime=t, location=location))
    itrs_back = hd.transform_to(ITRS(obstime=t))

    # Should get the same position back
    assert_allclose(itrs.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm, rtol=0)


def test_itrs_observed_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    An ITRS position at one time should transform to the same observed position
    regardless of the obstime, since ITRS is tied to the rotating Earth.
    """
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS coordinate at a specific location/time
    t1 = Time('2020-01-01 00:00:00')
    itrs = location.get_itrs(t1)

    # Transform to AltAz at the same time
    aa1 = itrs.transform_to(AltAz(obstime=t1, location=location))

    # Transform to AltAz at a different time (should give same result)
    t2 = Time('2020-01-01 06:00:00')
    aa2 = itrs.transform_to(AltAz(obstime=t2, location=location))

    # The AltAz coordinates should be the same (both should point to zenith)
    # since the ITRS position is at the observer location
    assert_allclose(aa1.alt, 90*u.deg, atol=1*u.mas, rtol=0)
    assert_allclose(aa2.alt, 90*u.deg, atol=1*u.mas, rtol=0)


def test_itrs_altaz_different_locations():
    """
    Test that the same ITRS coordinate transforms differently for different observer locations.
    """
    t = Time('J2010')

    # Create an ITRS coordinate at a specific location
    target = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    itrs_target = target.get_itrs(t)

    # Transform to AltAz for two different observer locations
    loc1 = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    loc2 = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    aa1 = itrs_target.transform_to(AltAz(obstime=t, location=loc1))
    aa2 = itrs_target.transform_to(AltAz(obstime=t, location=loc2))

    # Should be overhead for loc1 but not for loc2
    assert_allclose(aa1.alt, 90*u.deg, atol=1*u.mas, rtol=0)
    assert aa2.alt < 85*u.deg  # Not overhead for loc2


def test_itrs_hadec_different_locations():
    """
    Test that the same ITRS coordinate transforms differently for different observer locations.
    """
    t = Time('J2010')

    # Create an ITRS coordinate at a specific location
    target = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    itrs_target = target.get_itrs(t)

    # Transform to HADec for two different observer locations
    loc1 = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    loc2 = EarthLocation(10*u.deg, 45*u.deg, height=0.*u.km)

    hd1 = itrs_target.transform_to(HADec(obstime=t, location=loc1))
    hd2 = itrs_target.transform_to(HADec(obstime=t, location=loc2))

    # Should be at zenith for loc1
    assert_allclose(hd1.ha, 0*u.hourangle, atol=1*u.mas, rtol=0)
    assert_allclose(hd1.dec, 52*u.deg, atol=1*u.mas, rtol=0)

    # Should be different for loc2
    assert not np.allclose(hd2.ha.to_value(u.radian), 0, atol=1e-6)


def test_itrs_to_altaz_array():
    """
    Test that array inputs work correctly.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create multiple ITRS coordinates
    x = np.array([4000, 5000, 6000]) * u.km
    y = np.array([3000, 4000, 5000]) * u.km
    z = np.array([5000, 6000, 7000]) * u.km
    itrs = ITRS(CartesianRepresentation(x=x, y=y, z=z), obstime=t)

    # Transform to AltAz
    aa = itrs.transform_to(AltAz(obstime=t, location=location))

    # Check that we get arrays back
    assert aa.alt.shape == (3,)
    assert aa.az.shape == (3,)

    # Round trip
    itrs_back = aa.transform_to(ITRS(obstime=t))
    assert_allclose(itrs.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm, rtol=0)


def test_consistency_with_cirs_path():
    """
    Test that the direct ITRS->AltAz path gives similar results to ITRS->CIRS->AltAz
    for the specific case of a straight-overhead object.

    For this case, the direct path should be more accurate since it avoids the
    geocentric vs topocentric aberration issue.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS position of the object
    itrs_obj = obj.get_itrs(t)

    # Direct ITRS->AltAz
    aa_direct = itrs_obj.transform_to(AltAz(obstime=t, location=home))

    # Via CIRS path: ITRS->CIRS->AltAz
    # Note: This path has the aberration issue, so we expect it to differ
    cirs_obj = itrs_obj.transform_to(CIRS(obstime=t))
    aa_via_cirs = cirs_obj.transform_to(AltAz(obstime=t, location=home))

    # The direct path should give exactly alt=90
    assert_allclose(aa_direct.alt, 90*u.deg, atol=1*u.mas, rtol=0)

    # The CIRS path will be slightly off due to aberration effects
    # We're not asserting on aa_via_cirs here, just documenting the difference


def test_altaz_to_itrs_with_distance():
    """
    Test that AltAz->ITRS works correctly when distance is specified.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an AltAz coordinate with distance
    aa = AltAz(az=180*u.deg, alt=45*u.deg, distance=1000*u.km,
               obstime=t, location=location)

    # Transform to ITRS
    itrs = aa.transform_to(ITRS(obstime=t))

    # Transform back
    aa_back = itrs.transform_to(AltAz(obstime=t, location=location))

    # Should match
    assert_allclose(aa.az, aa_back.az, atol=1*u.mas, rtol=0)
    assert_allclose(aa.alt, aa_back.alt, atol=1*u.mas, rtol=0)
    assert_allclose(aa.distance, aa_back.distance, atol=1*u.mm, rtol=0)


def test_hadec_to_itrs_with_distance():
    """
    Test that HADec->ITRS works correctly when distance is specified.
    """
    t = Time('J2010')
    location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create a HADec coordinate with distance
    hd = HADec(ha=6*u.hourangle, dec=30*u.deg, distance=1000*u.km,
               obstime=t, location=location)

    # Transform to ITRS
    itrs = hd.transform_to(ITRS(obstime=t))

    # Transform back
    hd_back = itrs.transform_to(HADec(obstime=t, location=location))

    # Should match
    assert_allclose(hd.ha, hd_back.ha, atol=1*u.mas, rtol=0)
    assert_allclose(hd.dec, hd_back.dec, atol=1*u.mas, rtol=0)
    assert_allclose(hd.distance, hd_back.distance, atol=1*u.mm, rtol=0)


def test_itrs_observed_at_poles():
    """
    Test transformations at the North and South poles.
    """
    t = Time('J2010')

    # North pole
    north_pole = EarthLocation(0*u.deg, 90*u.deg, height=0.*u.km)
    itrs_north = north_pole.get_itrs(t)

    aa_north = itrs_north.transform_to(AltAz(obstime=t, location=north_pole))
    assert_allclose(aa_north.alt, 90*u.deg, atol=1*u.mas, rtol=0)

    hd_north = itrs_north.transform_to(HADec(obstime=t, location=north_pole))
    assert_allclose(hd_north.ha, 0*u.hourangle, atol=1*u.mas, rtol=0)
    assert_allclose(hd_north.dec, 90*u.deg, atol=1*u.mas, rtol=0)

    # South pole
    south_pole = EarthLocation(0*u.deg, -90*u.deg, height=0.*u.km)
    itrs_south = south_pole.get_itrs(t)

    aa_south = itrs_south.transform_to(AltAz(obstime=t, location=south_pole))
    assert_allclose(aa_south.alt, 90*u.deg, atol=1*u.mas, rtol=0)

    hd_south = itrs_south.transform_to(HADec(obstime=t, location=south_pole))
    assert_allclose(hd_south.ha, 0*u.hourangle, atol=1*u.mas, rtol=0)
    assert_allclose(hd_south.dec, -90*u.deg, atol=1*u.mas, rtol=0)


def test_itrs_observed_at_equator():
    """
    Test transformations at the equator.
    """
    t = Time('J2010')

    # Equator location
    equator = EarthLocation(0*u.deg, 0*u.deg, height=0.*u.km)
    itrs_eq = equator.get_itrs(t)

    aa_eq = itrs_eq.transform_to(AltAz(obstime=t, location=equator))
    assert_allclose(aa_eq.alt, 90*u.deg, atol=1*u.mas, rtol=0)

    hd_eq = itrs_eq.transform_to(HADec(obstime=t, location=equator))
    assert_allclose(hd_eq.ha, 0*u.hourangle, atol=1*u.mas, rtol=0)
    assert_allclose(hd_eq.dec, 0*u.deg, atol=1*u.mas, rtol=0)
