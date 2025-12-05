# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""Tests for direct ITRS<->Observed transformations for nearby objects.

These transformations are designed for nearby objects (satellites, airplanes,
mountains, buildings) where we want to avoid the geocentric vs topocentric
aberration issues that arise when going through ICRS/CIRS.
"""
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, SkyCoord)
from astropy.coordinates import frame_transform_graph


def test_itrs_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS transforms to Alt=90 in AltAz.

    This is the key use case for the direct ITRS<->AltAz transformation -
    nearby objects where we want simple geometric transformations without
    aberration corrections.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    # Object directly overhead at 10 km altitude
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS coordinates of the object
    obj_itrs = obj.get_itrs(t)

    # Transform to AltAz - should be directly overhead (Alt=90)
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Verify distance is preserved
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m)


def test_itrs_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS transforms correctly to HADec.

    For an object overhead, HA should be 0 and Dec should equal the latitude.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    # Object directly overhead at 10 km altitude
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS coordinates of the object
    obj_itrs = obj.get_itrs(t)

    # Transform to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)

    # Verify distance is preserved
    assert_allclose(hd.distance, 10*u.km, atol=1*u.m)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS roundtrip preserves coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(120*u.deg, -35*u.deg, height=300.*u.m)

    # Create a satellite-like ITRS position (500 km above observer)
    obj = EarthLocation(120*u.deg, -35*u.deg, height=500.*u.km)
    obj_itrs = obj.get_itrs(t)

    # Transform to AltAz and back
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    roundtrip = aa.transform_to(ITRS(obstime=t))

    # Check 3D separation
    sep = obj_itrs.separation_3d(roundtrip)
    assert_allclose(sep, 0*u.m, atol=1*u.cm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS roundtrip preserves coordinates.
    """
    t = Time('J2010')
    home = EarthLocation(120*u.deg, -35*u.deg, height=300.*u.m)

    # Create a satellite-like ITRS position (500 km above observer)
    obj = EarthLocation(120*u.deg, -35*u.deg, height=500.*u.km)
    obj_itrs = obj.get_itrs(t)

    # Transform to HADec and back
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    roundtrip = hd.transform_to(ITRS(obstime=t))

    # Check 3D separation
    sep = obj_itrs.separation_3d(roundtrip)
    assert_allclose(sep, 0*u.m, atol=1*u.cm)


def test_itrs_altaz_cardinal_directions():
    """
    Test ITRS->AltAz for objects in cardinal directions.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Object to the North at 45 deg elevation, 100 km away horizontally
    # At latitude 45°, this means the object is at ~latitude 46° at same longitude
    # Using small angle approximation: Δlat ≈ (100 km / R_earth) * (180/π)
    north_obj = EarthLocation(0*u.deg, 45.9*u.deg, height=100.*u.km)
    north_itrs = north_obj.get_itrs(t)
    aa_north = north_itrs.transform_to(AltAz(obstime=t, location=home))

    # Check it's pointing North (Az ≈ 0°) and at reasonable elevation
    # Note: exact values depend on Earth's curvature
    assert aa_north.az.deg < 10 or aa_north.az.deg > 350  # Near North
    assert 30*u.deg < aa_north.alt < 60*u.deg  # Reasonable elevation


def test_itrs_observed_time_invariance():
    """
    Test that ITRS coordinates are treated as time invariant.

    The key feature of this transformation is that it doesn't apply
    time-dependent corrections, treating ITRS coordinates as fixed
    to the Earth.
    """
    t1 = Time('J2010')
    t2 = Time('J2010') + 1*u.hour
    home = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

    # Same ITRS position
    obj = EarthLocation(0*u.deg, 45*u.deg, height=10.*u.km)
    obj_itrs = obj.get_itrs(t1)

    # Transform at two different times
    aa1 = obj_itrs.transform_to(AltAz(obstime=t1, location=home))
    aa2 = obj_itrs.transform_to(AltAz(obstime=t2, location=home))

    # Both should give the same result (object stays overhead)
    # because we're not applying time-dependent corrections
    assert_allclose(aa1.alt, aa2.alt, atol=1*u.arcsec)
    assert_allclose(aa1.distance, aa2.distance, atol=1*u.m)


def test_itrs_altaz_loopback():
    """
    Test AltAz->ITRS->AltAz loopback transformation.
    """
    t = Time('J2010')
    home = EarthLocation(120*u.deg, -35*u.deg, height=300.*u.m)

    # Create an AltAz coordinate (satellite overhead)
    aa_frame = AltAz(obstime=t, location=home)
    aa = SkyCoord(az=180*u.deg, alt=85*u.deg, distance=500*u.km, frame=aa_frame)

    # Transform through ITRS and back
    itrs = aa.transform_to(ITRS(obstime=t))
    aa_roundtrip = itrs.transform_to(aa_frame)

    # Check separation
    sep = aa.separation_3d(aa_roundtrip)
    assert_allclose(sep, 0*u.m, atol=1*u.cm)


def test_itrs_hadec_loopback():
    """
    Test HADec->ITRS->HADec loopback transformation.
    """
    t = Time('J2010')
    home = EarthLocation(120*u.deg, -35*u.deg, height=300.*u.m)

    # Create a HADec coordinate
    hd_frame = HADec(obstime=t, location=home)
    hd = SkyCoord(ha=-2*u.hourangle, dec=-30*u.deg, distance=500*u.km, frame=hd_frame)

    # Transform through ITRS and back
    itrs = hd.transform_to(ITRS(obstime=t))
    hd_roundtrip = itrs.transform_to(hd_frame)

    # Check separation
    sep = hd.separation_3d(hd_roundtrip)
    assert_allclose(sep, 0*u.m, atol=1*u.cm)


def test_itrs_altaz_direct_path():
    """
    Verify that the ITRS<->AltAz transformation uses a direct path.
    """
    # Check we have a direct transform
    trans = frame_transform_graph.get_transform(ITRS, AltAz).transforms
    assert len(trans) == 1, "Expected direct ITRS->AltAz transform"


def test_itrs_hadec_direct_path():
    """
    Verify that the ITRS<->HADec transformation uses a direct path.
    """
    # Check we have a direct transform
    trans = frame_transform_graph.get_transform(ITRS, HADec).transforms
    assert len(trans) == 1, "Expected direct ITRS->HADec transform"
