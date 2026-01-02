# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for ITRS<->Observed (AltAz, HADec) transformations.

This module tests the direct ITRS<->AltAz and ITRS<->HADec transformations
that stay entirely within the ITRS frame, treating ITRS coordinates as
time-invariant.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS, GCRS, SkyCoord
)
from astropy.tests.helper import assert_quantity_allclose


def test_itrs_to_altaz_straight_up():
    """
    Test that an object directly overhead in ITRS is at altitude 90 degrees in AltAz.

    This is a key test case from the issue - an object that is straight overhead
    in ITRS should transform to Alt=90 in AltAz.
    """
    t = Time('J2010')
    location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)

    # Create an object 10 km straight up in ITRS
    # First get the ITRS location of the observer
    itrs_location = location.get_itrs(t)

    # Object is 10km directly up in the ITRS Z direction from location
    # We need to add a vector in the radial direction
    location_spherical = itrs_location.spherical
    radial_vector = itrs_location.cartesian / itrs_location.cartesian.norm()

    # Create a position 10 km above the location
    object_itrs = ITRS(
        itrs_location.cartesian + radial_vector * 10 * u.km,
        obstime=t
    )

    # Transform to AltAz
    altaz = object_itrs.transform_to(AltAz(obstime=t, location=location))

    # Should be very close to 90 degrees altitude
    assert_quantity_allclose(altaz.alt, 90*u.deg, atol=0.01*u.deg)


def test_itrs_to_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS round-trips correctly.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.km)

    # Create an ITRS coordinate
    itrs_location = location.get_itrs(t)
    itrs_coord = ITRS(
        itrs_location.cartesian + [10, 20, 30]*u.km,
        obstime=t
    )

    # Round-trip through AltAz
    altaz = itrs_coord.transform_to(AltAz(obstime=t, location=location))
    itrs_back = altaz.transform_to(ITRS(obstime=t))

    # Should be very close to original
    assert_quantity_allclose(
        itrs_coord.cartesian.xyz,
        itrs_back.cartesian.xyz,
        atol=1e-10*u.km
    )


def test_itrs_to_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS round-trips correctly.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.km)

    # Create an ITRS coordinate
    itrs_location = location.get_itrs(t)
    itrs_coord = ITRS(
        itrs_location.cartesian + [10, 20, 30]*u.km,
        obstime=t
    )

    # Round-trip through HADec
    hadec = itrs_coord.transform_to(HADec(obstime=t, location=location))
    itrs_back = hadec.transform_to(ITRS(obstime=t))

    # Should be very close to original
    assert_quantity_allclose(
        itrs_coord.cartesian.xyz,
        itrs_back.cartesian.xyz,
        atol=1e-10*u.km
    )


def test_itrs_to_altaz_multiple_objects():
    """
    Test ITRS->AltAz transformation with multiple objects.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.km)

    # Create multiple ITRS coordinates
    itrs_location = location.get_itrs(t)
    offsets = np.array([[10, 20, 30], [5, 10, 15], [-10, -20, -30]]) * u.km
    itrs_coords = ITRS(
        itrs_location.cartesian + offsets,
        obstime=t
    )

    # Transform to AltAz
    altaz = itrs_coords.transform_to(AltAz(obstime=t, location=location))

    # Should have 3 coordinates
    assert len(altaz.alt) == 3
    assert len(altaz.az) == 3

    # Round-trip should work
    itrs_back = altaz.transform_to(ITRS(obstime=t))
    assert_quantity_allclose(
        itrs_coords.cartesian.xyz,
        itrs_back.cartesian.xyz,
        atol=1e-10*u.km
    )


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object straight overhead in ITRS has HA=0 and Dec=latitude in HADec.
    """
    t = Time('J2010')
    lat = 52*u.deg
    location = EarthLocation(lon=-1*u.deg, lat=lat, height=0*u.km)

    # Create an object straight up in ITRS
    itrs_location = location.get_itrs(t)
    radial_vector = itrs_location.cartesian / itrs_location.cartesian.norm()
    object_itrs = ITRS(
        itrs_location.cartesian + radial_vector * 10 * u.km,
        obstime=t
    )

    # Transform to HADec
    hadec = object_itrs.transform_to(HADec(obstime=t, location=location))

    # Should be at HA=0 and Dec=latitude
    assert_quantity_allclose(hadec.ha, 0*u.hourangle, atol=0.01*u.hourangle)
    assert_quantity_allclose(hadec.dec, lat, atol=0.01*u.deg)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    When transforming from ITRS to AltAz/HADec, the obstime of the ITRS frame
    should not matter - only the obstime of the output frame matters.
    """
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.km)

    # Create an ITRS coordinate at one time
    t1 = Time('J2010')
    itrs_location = location.get_itrs(t1)
    itrs_coord = ITRS(
        itrs_location.cartesian + [10, 20, 30]*u.km,
        obstime=t1
    )

    # Transform to AltAz at the same time
    altaz1 = itrs_coord.transform_to(AltAz(obstime=t1, location=location))

    # Transform to AltAz at a different time - should give same result
    # because ITRS position is treated as fixed on Earth
    t2 = Time('J2015')
    altaz2 = itrs_coord.transform_to(AltAz(obstime=t2, location=location))

    # The positions should be the same since the ITRS position is Earth-fixed
    assert_quantity_allclose(altaz1.az, altaz2.az, atol=1e-10*u.deg)
    assert_quantity_allclose(altaz1.alt, altaz2.alt, atol=1e-10*u.deg)
    assert_quantity_allclose(altaz1.distance, altaz2.distance, atol=1e-10*u.m)


def test_altaz_to_altaz_via_itrs():
    """
    Test that AltAz->ITRS->AltAz loopback transformations work.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.km)

    # Create an AltAz coordinate
    altaz1 = AltAz(
        az=180*u.deg,
        alt=45*u.deg,
        distance=10*u.km,
        obstime=t,
        location=location
    )

    # Transform to AltAz at a different time via ITRS
    t2 = Time('J2015')
    altaz2_frame = AltAz(obstime=t2, location=location)
    altaz2 = altaz1.transform_to(altaz2_frame)

    # The positions should be the same since ITRS->AltAz treats positions as Earth-fixed
    assert_quantity_allclose(altaz1.az, altaz2.az, atol=1e-10*u.deg)
    assert_quantity_allclose(altaz1.alt, altaz2.alt, atol=1e-10*u.deg)


def test_hadec_to_hadec_via_itrs():
    """
    Test that HADec->ITRS->HADec loopback transformations work.
    """
    t = Time('J2010')
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.km)

    # Create a HADec coordinate
    hadec1 = HADec(
        ha=2*u.hourangle,
        dec=45*u.deg,
        distance=10*u.km,
        obstime=t,
        location=location
    )

    # Transform to HADec at a different time via ITRS
    t2 = Time('J2015')
    hadec2_frame = HADec(obstime=t2, location=location)
    hadec2 = hadec1.transform_to(hadec2_frame)

    # The positions should be the same since ITRS->HADec treats positions as Earth-fixed
    assert_quantity_allclose(hadec1.ha, hadec2.ha, atol=1e-10*u.hourangle)
    assert_quantity_allclose(hadec1.dec, hadec2.dec, atol=1e-10*u.deg)


def test_itrs_to_altaz_at_different_locations():
    """
    Test that the same ITRS position gives different AltAz at different locations.
    """
    t = Time('J2010')

    # Two different observer locations
    loc1 = EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.km)
    loc2 = EarthLocation(lon=90*u.deg, lat=45*u.deg, height=0*u.km)

    # A fixed ITRS position (e.g., a satellite)
    itrs_coord = ITRS(
        x=6378*u.km, y=0*u.km, z=0*u.km,
        obstime=t
    )

    # Transform to AltAz at both locations
    altaz1 = itrs_coord.transform_to(AltAz(obstime=t, location=loc1))
    altaz2 = itrs_coord.transform_to(AltAz(obstime=t, location=loc2))

    # Should be different
    assert not np.allclose(altaz1.az.deg, altaz2.az.deg)
    assert not np.allclose(altaz1.alt.deg, altaz2.alt.deg)


def test_consistency_with_existing_cirs_path():
    """
    Test that the direct ITRS<->AltAz transform gives consistent results
    with the existing ITRS->CIRS->AltAz path for the straight overhead case.

    This test is based on the test_straight_overhead test in
    test_intermediate_transformations.py.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Create an ITRS position directly overhead
    obj_itrs = obj.get_itrs(t)
    home_itrs = home.get_itrs(t)

    # Direct ITRS->AltAz transform
    altaz_direct = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Via CIRS (the old approach for comparison)
    cirs_geo = obj_itrs.transform_to(CIRS(obstime=t))
    obsrepr = home_itrs.transform_to(CIRS(obstime=t)).cartesian
    cirs_repr = cirs_geo.cartesian - obsrepr
    topocentric_cirs_frame = CIRS(obstime=t, location=home)
    cirs_topo = topocentric_cirs_frame.realize_frame(cirs_repr)
    altaz_via_cirs = cirs_topo.transform_to(AltAz(obstime=t, location=home))

    # The direct method should give alt=90 deg
    assert_quantity_allclose(altaz_direct.alt, 90*u.deg, atol=0.01*u.deg)

    # The CIRS method should also give alt=90 deg (this is what test_straight_overhead checks)
    assert_quantity_allclose(altaz_via_cirs.alt, 90*u.deg, atol=1*u.uas)


def test_itrs_altaz_different_obstimes():
    """
    Test behavior when ITRS and AltAz have different obstimes.

    The ITRS position should be treated as Earth-fixed, so the obstime
    of the ITRS frame is essentially ignored.
    """
    location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.km)

    # Create ITRS at time 1
    t1 = Time('J2000')
    itrs1 = location.get_itrs(t1)
    itrs_coord = ITRS(itrs1.cartesian + [0, 0, 10]*u.km, obstime=t1)

    # Transform to AltAz at time 2
    t2 = Time('J2010')
    altaz = itrs_coord.transform_to(AltAz(obstime=t2, location=location))

    # Transform back to ITRS at time 3
    t3 = Time('J2020')
    itrs_back = altaz.transform_to(ITRS(obstime=t3))

    # Should round-trip correctly (positions are Earth-fixed)
    assert_quantity_allclose(
        itrs_coord.cartesian.xyz,
        itrs_back.cartesian.xyz,
        atol=1e-10*u.km
    )
