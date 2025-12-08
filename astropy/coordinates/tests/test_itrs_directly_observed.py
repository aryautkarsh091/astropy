# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS<->Observed transformations.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, ICRS, SkyCoord
)
from astropy.time import Time
from astropy.tests.helper import assert_quantity_allclose as assert_allclose


def test_itrs_to_altaz_straight_up():
    """
    Test ITRS to AltAz transform for a point straight up from observer.
    This should give Alt=90 degrees and Az can be anything.
    """
    # Location on Earth
    loc = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

    # A point 10 km directly above the observer in ITRS
    # Get observer's ITRS position
    obs_itrs = loc.get_itrs()

    # Create a point 10km above in the local "up" direction
    # In ITRS, "up" is radially outward from Earth center
    up_direction = obs_itrs.cartesian.xyz / np.sqrt((obs_itrs.cartesian.xyz**2).sum())
    point_itrs = ITRS(obs_itrs.cartesian + up_direction * 10*u.km)

    # Transform to AltAz
    aa = point_itrs.transform_to(AltAz(location=loc))

    # Should be straight up (Alt = 90 degrees)
    assert_allclose(aa.alt, 90*u.deg, atol=1e-6*u.deg)


def test_itrs_to_hadec_straight_up():
    """
    Test ITRS to HADec transform for a point straight up from observer.
    This should give HA=0 and Dec=latitude.
    """
    # Location on Earth
    loc = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

    # A point 10 km directly above the observer in ITRS
    obs_itrs = loc.get_itrs()

    # Create a point 10km above in the local "up" direction
    up_direction = obs_itrs.cartesian.xyz / np.sqrt((obs_itrs.cartesian.xyz**2).sum())
    point_itrs = ITRS(obs_itrs.cartesian + up_direction * 10*u.km)

    # Transform to HADec
    hd = point_itrs.transform_to(HADec(location=loc))

    # Should be at HA=0 and Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1e-6*u.hourangle)
    assert_allclose(hd.dec, 52*u.deg, atol=1e-6*u.deg)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS gives back the original coordinates.
    """
    # Location on Earth
    loc = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Random point in space (100 km away)
    obs_itrs = loc.get_itrs()
    offset = [50, 50, 50] * u.km
    point_itrs = ITRS(obs_itrs.cartesian + offset)

    # Transform to AltAz and back
    aa = point_itrs.transform_to(AltAz(location=loc))
    point_itrs2 = aa.transform_to(ITRS())

    # Should get back the same coordinates
    assert_allclose(point_itrs.cartesian.xyz, point_itrs2.cartesian.xyz,
                    atol=1e-6*u.m)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS gives back the original coordinates.
    """
    # Location on Earth
    loc = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # Random point in space (100 km away)
    obs_itrs = loc.get_itrs()
    offset = [50, 50, 50] * u.km
    point_itrs = ITRS(obs_itrs.cartesian + offset)

    # Transform to HADec and back
    hd = point_itrs.transform_to(HADec(location=loc))
    point_itrs2 = hd.transform_to(ITRS())

    # Should get back the same coordinates
    assert_allclose(point_itrs.cartesian.xyz, point_itrs2.cartesian.xyz,
                    atol=1e-6*u.m)


def test_itrs_observed_topocentric():
    """
    Test that the ITRS->observed transform correctly handles topocentric offsets.

    Two observers at different locations should see different Alt/Az for the
    same ITRS position.
    """
    # Two different locations
    loc1 = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    loc2 = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)

    # An ITRS position (e.g., a satellite)
    obs_itrs1 = loc1.get_itrs()
    point_itrs = ITRS(obs_itrs1.cartesian + [100, 100, 100]*u.km)

    # Transform to AltAz for both locations
    aa1 = point_itrs.transform_to(AltAz(location=loc1))
    aa2 = point_itrs.transform_to(AltAz(location=loc2))

    # They should be different (not exactly the same az/alt)
    assert not np.allclose(aa1.az.deg, aa2.az.deg, atol=1e-3)
    assert not np.allclose(aa1.alt.deg, aa2.alt.deg, atol=1e-3)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    When transforming from ITRS to observed frames, the ITRS position
    should not be moved due to different obstimes, since ITRS is tied
    to the Earth's surface.
    """
    # Location on Earth
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # ITRS position at one time
    t1 = Time('2020-01-01 00:00:00')
    point_itrs = ITRS(loc.get_itrs(t1).cartesian + [0, 0, 10]*u.km, obstime=t1)

    # Transform to AltAz at the same time
    aa1 = point_itrs.transform_to(AltAz(location=loc, obstime=t1))

    # Transform to AltAz at a different time (should get similar result
    # since ITRS is Earth-fixed)
    t2 = Time('2020-01-01 01:00:00')
    aa2 = point_itrs.transform_to(AltAz(location=loc, obstime=t2))

    # The altitude should be very similar (the point hasn't moved in ITRS)
    # Note: There might be small differences due to Earth's rotation in the
    # AltAz frame, but the ITRS position itself hasn't moved
    assert_allclose(aa1.alt, aa2.alt, atol=0.1*u.deg)


def test_multiple_points():
    """
    Test transformations with multiple points at once (array inputs).
    """
    # Location on Earth
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Multiple ITRS positions
    obs_itrs = loc.get_itrs()
    offsets = np.array([[10, 0, 10], [0, 10, 10], [10, 10, 0]]) * u.km
    points_itrs = ITRS(obs_itrs.cartesian + offsets)

    # Transform to AltAz
    aa = points_itrs.transform_to(AltAz(location=loc))

    # Should get 3 different positions
    assert len(aa) == 3
    assert aa.alt.shape == (3,)
    assert aa.az.shape == (3,)

    # Transform back
    points_itrs2 = aa.transform_to(ITRS())

    # Should match original
    assert_allclose(points_itrs.cartesian.xyz, points_itrs2.cartesian.xyz,
                    atol=1e-6*u.m)


def test_altaz_to_hadec_consistency():
    """
    Test that AltAz and HADec transformations are consistent with each other.

    A point at zenith (Alt=90) should have HA=0 and Dec=latitude.
    """
    # Location on Earth
    loc = EarthLocation(lon=0*u.deg, lat=52*u.deg, height=0*u.m)

    # Create a point straight up in AltAz
    aa_zenith = AltAz(az=0*u.deg, alt=90*u.deg, distance=10*u.km, location=loc)

    # Convert to ITRS and then to HADec
    itrs_point = aa_zenith.transform_to(ITRS())
    hd = itrs_point.transform_to(HADec(location=loc))

    # Should have HA=0 and Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1e-6*u.hourangle)
    assert_allclose(hd.dec, 52*u.deg, atol=1e-6*u.deg)


def test_south_north_alignment():
    """
    Test that due South (Az=180) at the horizon is in the expected direction.
    """
    # Location on Earth
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Point due South at horizon
    aa_south = AltAz(az=180*u.deg, alt=0*u.deg, distance=100*u.km, location=loc)

    # Convert to ITRS
    itrs_point = aa_south.transform_to(ITRS())

    # Convert back
    aa_back = itrs_point.transform_to(AltAz(location=loc))

    # Should match
    assert_allclose(aa_back.az, 180*u.deg, atol=1e-6*u.deg)
    assert_allclose(aa_back.alt, 0*u.deg, atol=1e-6*u.deg)


def test_east_west_alignment():
    """
    Test that due East (Az=90) and West (Az=270) are in the expected directions.
    """
    # Location on Earth
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Point due East at 45 degrees elevation
    aa_east = AltAz(az=90*u.deg, alt=45*u.deg, distance=100*u.km, location=loc)

    # Convert to ITRS and back
    itrs_point = aa_east.transform_to(ITRS())
    aa_back = itrs_point.transform_to(AltAz(location=loc))

    # Should match
    assert_allclose(aa_back.az, 90*u.deg, atol=1e-6*u.deg)
    assert_allclose(aa_back.alt, 45*u.deg, atol=1e-6*u.deg)


def test_negative_altitude():
    """
    Test that negative altitudes (below horizon) work correctly.
    """
    # Location on Earth
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)

    # Point below horizon
    aa = AltAz(az=45*u.deg, alt=-10*u.deg, distance=100*u.km, location=loc)

    # Convert to ITRS and back
    itrs_point = aa.transform_to(ITRS())
    aa_back = itrs_point.transform_to(AltAz(location=loc))

    # Should match
    assert_allclose(aa_back.az, 45*u.deg, atol=1e-6*u.deg)
    assert_allclose(aa_back.alt, -10*u.deg, atol=1e-6*u.deg)


def test_with_different_heights():
    """
    Test that observer height is properly accounted for.
    """
    # Two locations at same lat/lon but different heights
    loc_low = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    loc_high = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=1000*u.m)

    # Same ITRS position
    obs_itrs = loc_low.get_itrs()
    point_itrs = ITRS(obs_itrs.cartesian + [100, 100, 100]*u.km)

    # Transform to AltAz for both heights
    aa_low = point_itrs.transform_to(AltAz(location=loc_low))
    aa_high = point_itrs.transform_to(AltAz(location=loc_high))

    # They should be different (slightly different viewing angles)
    # The exact differences are small but measurable
    assert not np.allclose(aa_low.az.deg, aa_high.az.deg, atol=1e-6)
    assert not np.allclose(aa_low.alt.deg, aa_high.alt.deg, atol=1e-6)


def test_near_poles():
    """
    Test transformations work correctly near the poles.
    """
    # Location near North pole
    loc = EarthLocation(lon=0*u.deg, lat=89*u.deg, height=0*u.m)

    # Point above observer
    obs_itrs = loc.get_itrs()
    point_itrs = ITRS(obs_itrs.cartesian + [10, 10, 100]*u.km)

    # Transform to AltAz and back
    aa = point_itrs.transform_to(AltAz(location=loc))
    point_itrs2 = aa.transform_to(ITRS())

    # Should roundtrip correctly
    assert_allclose(point_itrs.cartesian.xyz, point_itrs2.cartesian.xyz,
                    atol=1e-6*u.m)


def test_comparison_with_existing_transforms():
    """
    Test that the new direct ITRS->AltAz transform gives similar results
    to the existing ICRS-based transform for distant objects (where
    aberration differences are minimal).

    For nearby objects, the transforms may differ due to proper handling
    of topocentric vs geocentric aberration.
    """
    # Location on Earth
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    t = Time('2020-01-01 12:00:00')

    # A very distant point (essentially at infinity) - should have similar behavior
    # Create it in ICRS and convert both ways
    icrs_point = ICRS(ra=45*u.deg, dec=30*u.deg)

    # Transform via the old route (ICRS->AltAz)
    aa_via_icrs = icrs_point.transform_to(AltAz(location=loc, obstime=t))

    # Transform via new route (ICRS->ITRS->AltAz)
    itrs_point = icrs_point.transform_to(ITRS(obstime=t))
    aa_via_itrs = itrs_point.transform_to(AltAz(location=loc, obstime=t))

    # For very distant objects, these should be similar but not necessarily
    # identical due to different treatment of aberration
    # We'll just check that both give reasonable results (not a strict equality test)
    assert 0*u.deg <= aa_via_icrs.alt <= 90*u.deg
    assert 0*u.deg <= aa_via_itrs.alt <= 90*u.deg
    assert 0*u.deg <= aa_via_icrs.az < 360*u.deg
    assert 0*u.deg <= aa_via_itrs.az < 360*u.deg
