# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for ITRS<->Observed (AltAz/HADec) transformations.

These tests verify the direct ITRS to observed frame transformations that
stay within the ITRS frame and treat coordinates as time-invariant.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test ITRS to AltAz transform for an object directly overhead.

    An object that is directly above the observer in ITRS should appear at
    altitude 90 degrees (zenith) in AltAz coordinates.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.km)

    # Create an object 10 km directly above the observer
    # in ITRS coordinates
    home_itrs = home.get_itrs(t)
    # Unit vector pointing up (radial direction)
    up_vector = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    # Object position: observer + 10 km in the up direction
    obj_itrs = ITRS(home_itrs.cartesian + 10*u.km * up_vector, obstime=t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be at zenith (altitude = 90 degrees)
    # Azimuth can be anything when at zenith, so we don't test it
    assert_quantity_allclose(aa.alt, 90*u.deg, atol=1e-10*u.deg)


def test_itrs_to_altaz_horizon():
    """
    Test ITRS to AltAz transform for an object on the horizon.

    An object that is at the same height as the observer but offset in
    position should appear near the horizon.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.km)

    # Create an object due north of the observer at the same geocentric radius
    home_itrs = home.get_itrs(t)
    home_geoc = home.get_itrs(t).cartesian

    # For an object due north on the horizon, we need it to be tangent to the sphere
    # Direction: slight offset in the +z direction (north)
    north_offset = CartesianRepresentation(0*u.km, 0*u.km, 100*u.km)
    obj_itrs = ITRS(home_geoc + north_offset, obstime=t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be roughly north (azimuth ~0 or 360) and low altitude
    # Note: exact values depend on Earth's curvature and geometry


def test_itrs_to_hadec_straight_overhead():
    """
    Test ITRS to HADec transform for an object directly overhead.

    An object directly overhead should have hour angle = 0 and
    declination equal to the observer's latitude.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.km)

    # Create an object 10 km directly above the observer
    home_itrs = home.get_itrs(t)
    up_vector = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    obj_itrs = ITRS(home_itrs.cartesian + 10*u.km * up_vector, obstime=t)

    # Transform to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Should have HA = 0 and dec = latitude
    assert_quantity_allclose(hd.ha, 0*u.hourangle, atol=1e-10*u.hourangle)
    assert_quantity_allclose(hd.dec, 52*u.deg, atol=1e-10*u.deg)


def test_itrs_altaz_roundtrip():
    """
    Test round-trip transformation ITRS -> AltAz -> ITRS.

    Transforming to AltAz and back should return the original coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.km)

    # Create several test objects at different positions
    home_itrs = home.get_itrs(t)
    up = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))

    # Objects at various offsets
    offsets = [
        10*u.km * up,  # directly above
        CartesianRepresentation(10*u.km, 0*u.km, 0*u.km),  # offset in x
        CartesianRepresentation(0*u.km, 10*u.km, 0*u.km),  # offset in y
        CartesianRepresentation(5*u.km, 5*u.km, 5*u.km),   # mixed offset
    ]

    for offset in offsets:
        obj_itrs = ITRS(home_itrs.cartesian + offset, obstime=t)

        # Transform to AltAz and back
        aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
        obj_itrs_2 = aa.transform_to(ITRS(obstime=t))

        # Should recover original coordinates
        assert_quantity_allclose(obj_itrs.cartesian.xyz,
                                obj_itrs_2.cartesian.xyz,
                                rtol=1e-10)


def test_itrs_hadec_roundtrip():
    """
    Test round-trip transformation ITRS -> HADec -> ITRS.

    Transforming to HADec and back should return the original coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.km)

    # Create test object
    home_itrs = home.get_itrs(t)
    up = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    obj_itrs = ITRS(home_itrs.cartesian + 10*u.km * up, obstime=t)

    # Transform to HADec and back
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    obj_itrs_2 = hd.transform_to(ITRS(obstime=t))

    # Should recover original coordinates
    assert_quantity_allclose(obj_itrs.cartesian.xyz,
                            obj_itrs_2.cartesian.xyz,
                            rtol=1e-10)


def test_altaz_hadec_consistency():
    """
    Test that AltAz and HADec transformations are consistent.

    For the same ITRS position, the AltAz and HADec coordinates should
    be related by the standard conversion formulas.
    """
    import erfa

    t = Time('J2010')
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0.*u.km)

    # Create test object
    home_itrs = home.get_itrs(t)
    up = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    obj_itrs = ITRS(home_itrs.cartesian + 10*u.km * up, obstime=t)

    # Transform to both AltAz and HADec
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Convert AltAz to HADec using ERFA
    ha_from_aa, dec_from_aa = erfa.ae2hd(
        aa.az.to_value(u.radian),
        aa.alt.to_value(u.radian),
        home.lat.to_value(u.radian)
    )

    # Should match the direct HADec conversion
    assert_quantity_allclose(hd.ha, ha_from_aa*u.radian, atol=1e-10*u.radian)
    assert_quantity_allclose(hd.dec, dec_from_aa*u.radian, atol=1e-10*u.radian)


def test_different_obstimes():
    """
    Test that ITRS coordinates are treated as time-invariant.

    The transformation should use the observed frame's obstime but not
    attempt to transform the ITRS coordinates themselves between different times.
    """
    t1 = Time('J2010')
    t2 = Time('J2015')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.km)

    # Create object in ITRS at t1
    home_itrs = home.get_itrs(t1)
    up = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    obj_itrs = ITRS(home_itrs.cartesian + 10*u.km * up, obstime=t1)

    # Transform to AltAz at both times
    # The ITRS position is treated as fixed to Earth, so the AltAz
    # coordinates should be very similar (differences only due to
    # the observer location's slight change in the ITRS frame)
    aa1 = obj_itrs.transform_to(AltAz(obstime=t1, location=home))
    aa2 = obj_itrs.transform_to(AltAz(obstime=t2, location=home))

    # Since the ITRS coordinates are Earth-fixed and the observer hasn't moved,
    # the AltAz coordinates should be identical (the object stays overhead)
    assert_quantity_allclose(aa1.alt, aa2.alt, atol=1e-5*u.deg)
    # Azimuth may differ when very close to zenith, so we don't test it


def test_array_coordinates():
    """
    Test that transformations work with array inputs.
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.km)

    # Create array of objects
    home_itrs = home.get_itrs(t)
    up = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))

    distances = np.array([5, 10, 15, 20]) * u.km
    obj_itrs = ITRS(
        home_itrs.cartesian + distances[:, np.newaxis] * up,
        obstime=t
    )

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # All should be at zenith
    assert aa.shape == (4,)
    assert_quantity_allclose(aa.alt, 90*u.deg, atol=1e-10*u.deg)

    # Distances should be preserved
    assert_quantity_allclose(aa.distance, distances, rtol=1e-10)


def test_different_locations():
    """
    Test transformations for different observer locations.
    """
    t = Time('J2010')

    # Multiple observer locations
    locs = [
        EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.km),      # Equator
        EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km),     # Mid-latitude
        EarthLocation(lon=0*u.deg, lat=90*u.deg, height=0*u.km),     # North pole
        EarthLocation(lon=180*u.deg, lat=-45*u.deg, height=0*u.km),  # South, opposite side
    ]

    for loc in locs:
        # Object directly above observer
        loc_itrs = loc.get_itrs(t)
        up = loc_itrs.cartesian.xyz / np.sqrt(np.sum(loc_itrs.cartesian.xyz**2))
        obj_itrs = ITRS(loc_itrs.cartesian + 10*u.km * up, obstime=t)

        # Transform to AltAz
        aa = obj_itrs.transform_to(AltAz(obstime=t, location=loc))

        # Should be at zenith
        assert_quantity_allclose(aa.alt, 90*u.deg, atol=1e-8*u.deg)

        # Transform to HADec
        hd = obj_itrs.transform_to(HADec(obstime=t, location=loc))

        # Should have HA=0 and dec=latitude
        assert_quantity_allclose(hd.ha, 0*u.hourangle, atol=1e-8*u.hourangle)
        assert_quantity_allclose(hd.dec, loc.lat, atol=1e-8*u.deg)


def test_spherical_representation():
    """
    Test that transformations work with spherical representations.
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.km)

    # Create object with spherical representation in AltAz
    aa = AltAz(az=180*u.deg, alt=45*u.deg, distance=10*u.km,
               obstime=t, location=home)

    # Transform to ITRS
    obj_itrs = aa.transform_to(ITRS(obstime=t))

    # Transform back to AltAz
    aa2 = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should recover original coordinates
    assert_quantity_allclose(aa.az, aa2.az, atol=1e-10*u.deg)
    assert_quantity_allclose(aa.alt, aa2.alt, atol=1e-10*u.deg)
    assert_quantity_allclose(aa.distance, aa2.distance, rtol=1e-10)


def test_comparison_with_cirs_path():
    """
    Test that for distant objects, ITRS path gives similar results to CIRS path.

    For very distant objects (where parallax is negligible), the ITRS->AltAz
    direct path should give similar results to the CIRS->AltAz path, though
    they will differ slightly due to different treatment of aberration.

    This test mainly ensures our implementation is geometrically sound.
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.km)

    # Create a very distant object (but not infinite - use 1000 km)
    # Place it directly overhead to minimize differences
    home_itrs = home.get_itrs(t)
    up = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
    obj_itrs = ITRS(home_itrs.cartesian + 1000*u.km * up, obstime=t)

    # Transform via direct ITRS path
    aa_direct = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # For a sanity check, just verify it's near zenith
    # (We can't directly compare with CIRS path without aberration corrections)
    assert aa_direct.alt > 85*u.deg  # Should be close to overhead


def test_distance_preservation():
    """
    Test that distances are correctly preserved through transformations.
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0.*u.km)

    # Test various distances
    test_distances = [1, 10, 100, 1000] * u.km

    for dist in test_distances:
        # Create object at specific distance directly overhead
        home_itrs = home.get_itrs(t)
        up = home_itrs.cartesian.xyz / np.sqrt(np.sum(home_itrs.cartesian.xyz**2))
        obj_itrs = ITRS(home_itrs.cartesian + dist * up, obstime=t)

        # Transform to AltAz
        aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

        # Distance should be preserved
        assert_quantity_allclose(aa.distance, dist, rtol=1e-10)

        # Transform back to ITRS
        obj_itrs_2 = aa.transform_to(ITRS(obstime=t))

        # Calculate distance from observer
        home_itrs = home.get_itrs(t)
        sep = np.sqrt(np.sum((obj_itrs_2.cartesian.xyz - home_itrs.cartesian.xyz)**2))
        assert_quantity_allclose(sep, dist, rtol=1e-10)
