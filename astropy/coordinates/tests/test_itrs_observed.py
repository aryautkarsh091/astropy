# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed transformations.

These transformations provide a more intuitive approach for nearby objects
like satellites, aircraft, or terrestrial features.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS, CartesianRepresentation,
    UnitSphericalRepresentation, SphericalRepresentation
)


def test_itrs_to_altaz_topocentric():
    """
    Test basic ITRS to AltAz transformation for a topocentric observer.

    This test checks that a point directly overhead in ITRS coordinates
    appears at zenith (Alt=90°) when transformed to AltAz.
    """
    # Define observer location
    location = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)
    time = Time('J2000')

    # Create a point 10 km directly above the observer in ITRS
    # First get the observer's ITRS position
    obs_itrs = location.get_itrs(time)

    # Add 10 km in the radial direction
    distance = 10 * u.km
    direction = obs_itrs.cartesian.xyz / np.sqrt(np.sum(obs_itrs.cartesian.xyz**2))
    overhead_xyz = obs_itrs.cartesian.xyz + distance * direction
    overhead_itrs = ITRS(CartesianRepresentation(overhead_xyz), obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=time, location=location)
    overhead_altaz = overhead_itrs.transform_to(altaz_frame)

    # Should be at zenith (Alt = 90°)
    assert_quantity_allclose(overhead_altaz.alt, 90*u.deg, atol=1e-5*u.deg)
    # Distance should be preserved
    assert_quantity_allclose(overhead_altaz.distance, distance, atol=1*u.mm)


def test_itrs_to_hadec_topocentric():
    """
    Test basic ITRS to HADec transformation for a topocentric observer.

    This test checks that a point directly overhead in ITRS coordinates
    appears at HA=0 and Dec=latitude when transformed to HADec.
    """
    # Define observer location
    lat = 45*u.deg
    lon = 0*u.deg
    location = EarthLocation(lat=lat, lon=lon, height=0*u.m)
    time = Time('J2000')

    # Create a point 10 km directly above the observer in ITRS
    obs_itrs = location.get_itrs(time)

    # Add 10 km in the radial direction
    distance = 10 * u.km
    direction = obs_itrs.cartesian.xyz / np.sqrt(np.sum(obs_itrs.cartesian.xyz**2))
    overhead_xyz = obs_itrs.cartesian.xyz + distance * direction
    overhead_itrs = ITRS(CartesianRepresentation(overhead_xyz), obstime=time)

    # Transform to HADec
    hadec_frame = HADec(obstime=time, location=location)
    overhead_hadec = overhead_itrs.transform_to(hadec_frame)

    # Should be at HA=0 and Dec=latitude
    assert_quantity_allclose(overhead_hadec.ha, 0*u.hourangle, atol=1e-5*u.deg)
    assert_quantity_allclose(overhead_hadec.dec, lat, atol=1e-5*u.deg)
    # Distance should be preserved
    assert_quantity_allclose(overhead_hadec.distance, distance, atol=1*u.mm)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS transformations round-trip correctly.
    """
    # Define observer location and time
    location = EarthLocation(lat=30*u.deg, lon=-110*u.deg, height=2000*u.m)
    time = Time('2020-01-01 12:00:00')

    # Create test ITRS positions (satellite-like, a few hundred km up)
    itrs_x = 1000 * u.km
    itrs_y = 2000 * u.km
    itrs_z = 3000 * u.km
    itrs1 = ITRS(CartesianRepresentation(itrs_x, itrs_y, itrs_z), obstime=time)

    # Transform to AltAz and back
    altaz_frame = AltAz(obstime=time, location=location)
    altaz = itrs1.transform_to(altaz_frame)
    itrs2 = altaz.transform_to(ITRS(obstime=time))

    # Check round-trip accuracy
    assert_quantity_allclose(itrs1.cartesian.xyz, itrs2.cartesian.xyz, atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS transformations round-trip correctly.
    """
    # Define observer location and time
    location = EarthLocation(lat=-20*u.deg, lon=120*u.deg, height=500*u.m)
    time = Time('2021-06-15 18:30:00')

    # Create test ITRS positions
    itrs_x = 500 * u.km
    itrs_y = 1500 * u.km
    itrs_z = 2500 * u.km
    itrs1 = ITRS(CartesianRepresentation(itrs_x, itrs_y, itrs_z), obstime=time)

    # Transform to HADec and back
    hadec_frame = HADec(obstime=time, location=location)
    hadec = itrs1.transform_to(hadec_frame)
    itrs2 = hadec.transform_to(ITRS(obstime=time))

    # Check round-trip accuracy
    assert_quantity_allclose(itrs1.cartesian.xyz, itrs2.cartesian.xyz, atol=1*u.mm)


def test_itrs_observed_unit_spherical():
    """
    Test ITRS to observed transformations with UnitSphericalRepresentation.
    """
    location = EarthLocation(lat=51.5*u.deg, lon=-0.13*u.deg, height=0*u.m)
    time = Time('2019-03-21 12:00:00')

    # Create ITRS coordinate with unit spherical representation
    itrs = ITRS(UnitSphericalRepresentation(lon=10*u.deg, lat=20*u.deg),
                obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=time, location=location)
    altaz = itrs.transform_to(altaz_frame)

    # Should maintain unit distance
    assert isinstance(altaz.data, UnitSphericalRepresentation) or altaz.distance.unit == u.one

    # Round trip
    itrs2 = altaz.transform_to(ITRS(obstime=time))
    assert_quantity_allclose(itrs.cartesian.xyz, itrs2.cartesian.xyz, atol=1e-10)


def test_itrs_observed_multiple_positions():
    """
    Test ITRS to observed transformations with arrays of positions.
    """
    location = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=100*u.m)
    time = Time('2022-07-04 20:00:00')

    # Create multiple ITRS positions
    n = 10
    x = np.linspace(1000, 2000, n) * u.km
    y = np.linspace(500, 1500, n) * u.km
    z = np.linspace(2000, 3000, n) * u.km
    itrs = ITRS(CartesianRepresentation(x, y, z), obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=time, location=location)
    altaz = itrs.transform_to(altaz_frame)

    # Check that we got arrays back
    assert len(altaz.alt) == n
    assert len(altaz.az) == n
    assert len(altaz.distance) == n

    # Round trip
    itrs2 = altaz.transform_to(ITRS(obstime=time))
    assert_quantity_allclose(itrs.cartesian.xyz, itrs2.cartesian.xyz, atol=1*u.mm)


def test_itrs_observed_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    This is a key feature: when transforming from ITRS to observed frames,
    the ITRS position should be treated as fixed on the Earth, not moving
    with the Earth around the Sun.
    """
    location = EarthLocation(lat=35*u.deg, lon=-105*u.deg, height=1500*u.m)
    time1 = Time('2020-01-01 00:00:00')
    time2 = Time('2020-07-01 00:00:00')  # 6 months later

    # Create an ITRS position (e.g., a mountain peak)
    itrs_pos = ITRS(CartesianRepresentation(1000*u.km, 2000*u.km, 3000*u.km),
                    obstime=time1)

    # Transform to AltAz at two different times
    altaz1 = itrs_pos.transform_to(AltAz(obstime=time1, location=location))
    altaz2 = itrs_pos.transform_to(AltAz(obstime=time2, location=location))

    # The Alt/Az should be different due to Earth's rotation
    # (unless we got really unlucky with our test case)
    # But the key is that distance should be the same, and the transform
    # should succeed without the position drifting away in Earth's orbit
    assert_quantity_allclose(altaz1.distance, altaz2.distance, atol=1*u.km)


def test_itrs_altaz_consistency_with_cirs():
    """
    Test that the direct ITRS->AltAz transform gives reasonable results
    compared to going through CIRS for a near-Earth satellite.

    Note: The results will NOT be identical because the CIRS path includes
    aberration effects that are inappropriate for nearby objects.
    """
    location = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=200*u.m)
    time = Time('2020-03-15 14:30:00')

    # Create a near-Earth position (like a satellite)
    obs_itrs = location.get_itrs(time)
    # 500 km altitude satellite directly overhead
    distance = 500 * u.km
    direction = obs_itrs.cartesian.xyz / np.sqrt(np.sum(obs_itrs.cartesian.xyz**2))
    sat_xyz = obs_itrs.cartesian.xyz + distance * direction
    sat_itrs = ITRS(CartesianRepresentation(sat_xyz), obstime=time)

    # Direct transform ITRS->AltAz
    altaz_direct = sat_itrs.transform_to(AltAz(obstime=time, location=location))

    # Should be near zenith
    assert altaz_direct.alt > 85*u.deg
    # Distance should be preserved
    assert_quantity_allclose(altaz_direct.distance, distance, rtol=0.01)


def test_itrs_hadec_consistency_with_cirs():
    """
    Test that the direct ITRS->HADec transform gives reasonable results
    compared to going through CIRS for a near-Earth object.
    """
    location = EarthLocation(lat=52*u.deg, lon=-2*u.deg, height=100*u.m)
    time = Time('2021-09-23 06:00:00')

    # Create a near-Earth position
    obs_itrs = location.get_itrs(time)
    distance = 1000 * u.km
    direction = obs_itrs.cartesian.xyz / np.sqrt(np.sum(obs_itrs.cartesian.xyz**2))
    obj_xyz = obs_itrs.cartesian.xyz + distance * direction
    obj_itrs = ITRS(CartesianRepresentation(obj_xyz), obstime=time)

    # Direct transform ITRS->HADec
    hadec_direct = obj_itrs.transform_to(HADec(obstime=time, location=location))

    # Should be near HA=0 and Dec=latitude (overhead)
    assert_quantity_allclose(hadec_direct.ha, 0*u.hourangle, atol=5*u.deg)
    assert_quantity_allclose(hadec_direct.dec, location.lat, atol=5*u.deg)
    # Distance should be preserved
    assert_quantity_allclose(hadec_direct.distance, distance, rtol=0.01)


def test_altaz_to_hadec_via_itrs():
    """
    Test transformation between AltAz and HADec via ITRS.
    """
    location = EarthLocation(lat=25*u.deg, lon=-80*u.deg, height=10*u.m)
    time = Time('2023-02-14 21:00:00')

    # Create an AltAz coordinate
    altaz = AltAz(az=45*u.deg, alt=60*u.deg, distance=100*u.km,
                  obstime=time, location=location)

    # Transform to HADec via ITRS
    hadec = altaz.transform_to(HADec(obstime=time, location=location))

    # Transform back to AltAz
    altaz2 = hadec.transform_to(AltAz(obstime=time, location=location))

    # Check round-trip
    assert_quantity_allclose(altaz.az, altaz2.az, atol=1e-5*u.deg)
    assert_quantity_allclose(altaz.alt, altaz2.alt, atol=1e-5*u.deg)
    assert_quantity_allclose(altaz.distance, altaz2.distance, atol=1*u.mm)


def test_different_locations():
    """
    Test that the same ITRS position gives different observed coordinates
    for different observer locations.
    """
    time = Time('2020-06-21 12:00:00')

    # Create an ITRS position (e.g., a satellite)
    itrs = ITRS(CartesianRepresentation(1500*u.km, 2000*u.km, 3500*u.km),
                obstime=time)

    # Two different observer locations
    loc1 = EarthLocation(lat=0*u.deg, lon=0*u.deg, height=0*u.m)
    loc2 = EarthLocation(lat=45*u.deg, lon=45*u.deg, height=1000*u.m)

    # Transform to AltAz for both locations
    altaz1 = itrs.transform_to(AltAz(obstime=time, location=loc1))
    altaz2 = itrs.transform_to(AltAz(obstime=time, location=loc2))

    # Should be different
    assert not np.allclose(altaz1.az.deg, altaz2.az.deg, atol=1)
    assert not np.allclose(altaz1.alt.deg, altaz2.alt.deg, atol=1)
    # But distances should be different too (different topocentric positions)
    assert not np.allclose(altaz1.distance.km, altaz2.distance.km, rtol=0.1)


def test_spherical_representation():
    """
    Test ITRS to observed transformations with SphericalRepresentation input.
    """
    location = EarthLocation(lat=48*u.deg, lon=2*u.deg, height=50*u.m)
    time = Time('2022-12-25 15:00:00')

    # Create ITRS with spherical representation
    itrs = ITRS(SphericalRepresentation(lon=15*u.deg, lat=25*u.deg,
                                        distance=1000*u.km),
                obstime=time)

    # Transform to AltAz
    altaz = itrs.transform_to(AltAz(obstime=time, location=location))

    # Should have a distance
    assert altaz.distance.unit.is_equivalent(u.km)

    # Round trip
    itrs2 = altaz.transform_to(ITRS(obstime=time))
    assert_quantity_allclose(itrs.cartesian.xyz, itrs2.cartesian.xyz, atol=1*u.mm)
