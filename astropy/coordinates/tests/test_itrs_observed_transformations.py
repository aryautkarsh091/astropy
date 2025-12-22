# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""Tests for direct ITRS<->observed transformations."""

import numpy as np
import pytest

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation
)
from astropy.tests.helper import assert_quantity_allclose


def test_itrs_to_altaz_simple():
    """
    Test a simple ITRS to AltAz transformation.

    We create an ITRS position directly above an observer and verify it
    transforms to the zenith in AltAz coordinates.
    """
    # Define observer location
    location = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)

    # Create a position 10 km directly above the observer in ITRS
    # First get the observer's ITRS position
    obs_itrs = location.get_itrs()

    # Create a point 10 km above (in the direction of the local vertical)
    # For simplicity, we'll add to the radial direction
    factor = (obs_itrs.cartesian.norm() + 10*u.km) / obs_itrs.cartesian.norm()
    zenith_itrs_cart = obs_itrs.cartesian * factor
    zenith_itrs = ITRS(zenith_itrs_cart, obstime=Time('J2000'))

    # Transform to AltAz
    altaz_frame = AltAz(obstime=Time('J2000'), location=location)
    zenith_altaz = zenith_itrs.transform_to(altaz_frame)

    # Should be at the zenith (alt=90 deg)
    # Due to the approximation above, we allow some tolerance
    assert_quantity_allclose(zenith_altaz.alt, 90*u.deg, atol=1*u.deg)


def test_itrs_to_hadec_simple():
    """
    Test a simple ITRS to HADec transformation.

    We create an ITRS position at the north celestial pole relative to an
    observer and verify it transforms to dec=90 in HADec coordinates.
    """
    # Define observer location at the north pole for simplicity
    location = EarthLocation(lat=90*u.deg, lon=0*u.deg, height=0*u.m)

    # Create a position directly above (along Earth's rotation axis)
    obs_itrs = location.get_itrs()
    factor = (obs_itrs.cartesian.norm() + 10*u.km) / obs_itrs.cartesian.norm()
    pole_itrs_cart = obs_itrs.cartesian * factor
    pole_itrs = ITRS(pole_itrs_cart, obstime=Time('J2000'))

    # Transform to HADec
    hadec_frame = HADec(obstime=Time('J2000'), location=location)
    pole_hadec = pole_itrs.transform_to(hadec_frame)

    # Should be at dec=90
    assert_quantity_allclose(pole_hadec.dec, 90*u.deg, atol=1*u.deg)


def test_altaz_to_itrs_roundtrip():
    """
    Test round-trip transformation ITRS -> AltAz -> ITRS.
    """
    location = EarthLocation(lat=30*u.deg, lon=-100*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00')

    # Create an ITRS coordinate
    itrs_cart = CartesianRepresentation(x=1000*u.km, y=2000*u.km, z=3000*u.km)
    itrs_original = ITRS(itrs_cart, obstime=obstime)

    # Transform to AltAz and back
    altaz = itrs_original.transform_to(AltAz(obstime=obstime, location=location))
    itrs_roundtrip = altaz.transform_to(ITRS(obstime=obstime))

    # Check positions match
    assert_quantity_allclose(itrs_original.cartesian.xyz,
                            itrs_roundtrip.cartesian.xyz,
                            rtol=1e-10)


def test_hadec_to_itrs_roundtrip():
    """
    Test round-trip transformation ITRS -> HADec -> ITRS.
    """
    location = EarthLocation(lat=45*u.deg, lon=50*u.deg, height=100*u.m)
    obstime = Time('2015-06-15T12:00:00')

    # Create an ITRS coordinate
    itrs_cart = CartesianRepresentation(x=500*u.km, y=1500*u.km, z=2500*u.km)
    itrs_original = ITRS(itrs_cart, obstime=obstime)

    # Transform to HADec and back
    hadec = itrs_original.transform_to(HADec(obstime=obstime, location=location))
    itrs_roundtrip = hadec.transform_to(ITRS(obstime=obstime))

    # Check positions match
    assert_quantity_allclose(itrs_original.cartesian.xyz,
                            itrs_roundtrip.cartesian.xyz,
                            rtol=1e-10)


def test_itrs_obstime_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    The ITRS position should transform to the same observed position
    regardless of the obstime in the ITRS frame, as long as the observed
    frame's obstime is the same.
    """
    location = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=0*u.m)
    obstime1 = Time('2020-01-01T00:00:00')
    obstime2 = Time('2020-06-01T00:00:00')

    # Create ITRS coordinates with different obstimes but same position
    itrs_cart = CartesianRepresentation(x=1000*u.km, y=2000*u.km, z=3000*u.km)
    itrs1 = ITRS(itrs_cart, obstime=obstime1)
    itrs2 = ITRS(itrs_cart, obstime=obstime2)

    # Transform both to AltAz with the same target obstime
    target_obstime = Time('2020-03-15T12:00:00')
    altaz_frame = AltAz(obstime=target_obstime, location=location)

    altaz1 = itrs1.transform_to(altaz_frame)
    altaz2 = itrs2.transform_to(altaz_frame)

    # The results should be identical since ITRS is treated as time-invariant
    assert_quantity_allclose(altaz1.az, altaz2.az, rtol=1e-10)
    assert_quantity_allclose(altaz1.alt, altaz2.alt, rtol=1e-10)
    assert_quantity_allclose(altaz1.distance, altaz2.distance, rtol=1e-10)


def test_nearby_object_satellite():
    """
    Test transformation of a nearby object like a satellite.

    This is the primary use case that motivated this transformation -
    observing satellites, airplanes, and other nearby objects.
    """
    # Observer location
    location = EarthLocation(lat=51.5*u.deg, lon=-0.1*u.deg, height=0*u.m)
    obstime = Time('2022-01-01T12:00:00')

    # Satellite position: 400 km altitude, roughly overhead
    obs_itrs = location.get_itrs(obstime)

    # Create satellite position ~400 km above observer
    satellite_distance = obs_itrs.cartesian.norm() + 400*u.km
    direction = obs_itrs.cartesian / obs_itrs.cartesian.norm()
    satellite_itrs = ITRS(direction * satellite_distance, obstime=obstime)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=obstime, location=location)
    satellite_altaz = satellite_itrs.transform_to(altaz_frame)

    # Satellite should be at high altitude (near zenith) and distance ~400 km
    assert satellite_altaz.alt > 80*u.deg
    assert_quantity_allclose(satellite_altaz.distance, 400*u.km, rtol=0.1)


def test_compare_with_cirs_path():
    """
    Compare ITRS->AltAz direct transform with ITRS->CIRS->AltAz path.

    For nearby objects, the direct path should give similar but not identical
    results due to different treatment of aberration.
    """
    from astropy.coordinates import CIRS

    location = EarthLocation(lat=40*u.deg, lon=-100*u.deg, height=0*u.m)
    obstime = Time('2021-03-20T12:00:00')

    # Create an ITRS position representing a nearby object
    obs_itrs = location.get_itrs(obstime)
    object_itrs = ITRS(obs_itrs.cartesian * 1.01, obstime=obstime)  # 1% further out

    # Direct path: ITRS -> AltAz
    altaz_direct = object_itrs.transform_to(AltAz(obstime=obstime, location=location))

    # Indirect path: ITRS -> CIRS -> AltAz
    cirs = object_itrs.transform_to(CIRS(obstime=obstime, location=location))
    altaz_indirect = cirs.transform_to(AltAz(obstime=obstime, location=location))

    # The results should be close but not identical for nearby objects
    # This is expected due to different aberration treatment
    # For very close objects, differences can be significant (arcminutes)
    # We just verify both transforms complete successfully
    assert altaz_direct.alt is not None
    assert altaz_indirect.alt is not None


def test_vector_transformation():
    """
    Test that transformations work with arrays of coordinates.
    """
    location = EarthLocation(lat=35*u.deg, lon=-120*u.deg, height=0*u.m)
    obstime = Time('2023-01-01T00:00:00')

    # Create multiple ITRS positions
    x = np.array([1000, 2000, 3000]) * u.km
    y = np.array([1500, 2500, 3500]) * u.km
    z = np.array([2000, 3000, 4000]) * u.km
    itrs_cart = CartesianRepresentation(x=x, y=y, z=z)
    itrs_coords = ITRS(itrs_cart, obstime=obstime)

    # Transform to AltAz
    altaz = itrs_coords.transform_to(AltAz(obstime=obstime, location=location))

    # Verify we get arrays back
    assert len(altaz.alt) == 3
    assert len(altaz.az) == 3
    assert len(altaz.distance) == 3

    # Round trip
    itrs_back = altaz.transform_to(ITRS(obstime=obstime))
    assert_quantity_allclose(itrs_coords.cartesian.xyz,
                            itrs_back.cartesian.xyz,
                            rtol=1e-10)


def test_different_locations():
    """
    Test that the same ITRS position transforms differently for different observer locations.
    """
    obstime = Time('2020-07-01T18:00:00')

    # Create an ITRS position
    itrs_cart = CartesianRepresentation(x=2000*u.km, y=3000*u.km, z=4000*u.km)
    itrs_coord = ITRS(itrs_cart, obstime=obstime)

    # Two different observer locations
    location1 = EarthLocation(lat=0*u.deg, lon=0*u.deg, height=0*u.m)
    location2 = EarthLocation(lat=45*u.deg, lon=90*u.deg, height=0*u.m)

    # Transform to AltAz for both locations
    altaz1 = itrs_coord.transform_to(AltAz(obstime=obstime, location=location1))
    altaz2 = itrs_coord.transform_to(AltAz(obstime=obstime, location=location2))

    # The observed positions should be different
    assert not np.allclose(altaz1.alt.value, altaz2.alt.value)
    assert not np.allclose(altaz1.az.value, altaz2.az.value)


def test_hadec_hour_angle_wrapping():
    """
    Test that HADec hour angle is properly wrapped to [-12h, 12h].
    """
    location = EarthLocation(lat=50*u.deg, lon=10*u.deg, height=0*u.m)
    obstime = Time('2019-12-31T23:59:59')

    # Create an ITRS position
    itrs_cart = CartesianRepresentation(x=1000*u.km, y=2000*u.km, z=3000*u.km)
    itrs_coord = ITRS(itrs_cart, obstime=obstime)

    # Transform to HADec
    hadec = itrs_coord.transform_to(HADec(obstime=obstime, location=location))

    # Hour angle should be wrapped
    assert hadec.ha >= -180*u.deg
    assert hadec.ha <= 180*u.deg

    # Round trip should work
    itrs_back = hadec.transform_to(ITRS(obstime=obstime))
    assert_quantity_allclose(itrs_coord.cartesian.xyz,
                            itrs_back.cartesian.xyz,
                            rtol=1e-10)


def test_straight_overhead_itrs():
    """
    Test the direct ITRS->observed transformation for an object directly overhead.

    This is similar to test_straight_overhead in test_intermediate_transformations.py
    but uses the direct ITRS->AltAz/HADec path instead of going through CIRS.

    An object at a given ITRS position directly above an observer should appear
    at the zenith in AltAz coordinates and at HA=0, dec=observer_lat in HADec.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS positions
    obj_itrs = obj.get_itrs(t)
    home_itrs = home.get_itrs(t)

    # For the direct ITRS->observed transformation, we can directly use the
    # ITRS position of the object overhead
    # Check AltAz - object should be at the zenith
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    # Since the object is directly overhead in ITRS coordinates,
    # it should be at high altitude (close to 90 degrees)
    assert_quantity_allclose(aa.alt, 90*u.deg, atol=1*u.arcmin)

    # Check HADec - object should be at HA=0, dec=observer_lat
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    # The hour angle should be close to 0
    assert_quantity_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcmin)
    # The declination should be close to the observer's latitude
    assert_quantity_allclose(hd.dec, 52*u.deg, atol=1*u.arcmin)
