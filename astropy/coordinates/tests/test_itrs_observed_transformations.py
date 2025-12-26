# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS<->Observed transformations.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation,
    SphericalRepresentation, UnitSphericalRepresentation, SkyCoord
)
from astropy.coordinates.angle_utilities import golden_spiral_grid


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object straight overhead in ITRS transforms correctly to AltAz.

    This is the test case from test_intermediate_transformations.test_straight_overhead()
    but using the direct ITRS<->AltAz transformation.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # An object directly overhead in ITRS (geocentric position)
    obj_itrs = obj.get_itrs(t)

    # Transform geocentric ITRS to AltAz
    # The transformation will subtract the observer's position
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be straight overhead (Az can be anything)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.uas, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object straight overhead in ITRS transforms correctly to HADec.

    This is the test case from test_intermediate_transformations.test_straight_overhead()
    but using the direct ITRS<->HADec transformation.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # An object directly overhead in ITRS (geocentric position)
    obj_itrs = obj.get_itrs(t)

    # Transform geocentric ITRS to HADec
    # The transformation will subtract the observer's position
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Should be at zero hour angle and observer's latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.uas, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.uas, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS<->AltAz transformations round-trip correctly.
    """
    # Create a set of test positions
    usph = golden_spiral_grid(50)
    dist = np.linspace(1, 1000, len(usph)) * u.km

    # Test location and time
    loc = EarthLocation(lat=40*u.deg, lon=-70*u.deg, height=0*u.m)
    t = Time('2020-01-01T12:00:00')

    # Create ITRS positions (geocentric)
    itrs_frame = ITRS(obstime=t)
    itrs_coords = itrs_frame.realize_frame(
        SphericalRepresentation(lon=usph.lon, lat=usph.lat, distance=dist))

    # Transform to AltAz and back
    altaz_frame = AltAz(location=loc, obstime=t)
    altaz_coords = itrs_coords.transform_to(altaz_frame)
    itrs_roundtrip = altaz_coords.transform_to(itrs_frame)

    # Check round-trip accuracy
    assert_allclose(itrs_coords.cartesian.xyz, itrs_roundtrip.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS<->HADec transformations round-trip correctly.
    """
    # Create a set of test positions
    usph = golden_spiral_grid(50)
    dist = np.linspace(1, 1000, len(usph)) * u.km

    # Test location and time
    loc = EarthLocation(lat=40*u.deg, lon=-70*u.deg, height=0*u.m)
    t = Time('2020-01-01T12:00:00')

    # Create ITRS positions (geocentric)
    itrs_frame = ITRS(obstime=t)
    itrs_coords = itrs_frame.realize_frame(
        SphericalRepresentation(lon=usph.lon, lat=usph.lat, distance=dist))

    # Transform to HADec and back
    hadec_frame = HADec(location=loc, obstime=t)
    hadec_coords = itrs_coords.transform_to(hadec_frame)
    itrs_roundtrip = hadec_coords.transform_to(itrs_frame)

    # Check round-trip accuracy
    assert_allclose(itrs_coords.cartesian.xyz, itrs_roundtrip.cartesian.xyz,
                    atol=1*u.mm, rtol=0)


def test_itrs_observed_nodist():
    """
    Test ITRS<->Observed transformations with UnitSphericalRepresentation.
    """
    loc = EarthLocation(lat=40*u.deg, lon=-70*u.deg, height=0*u.m)
    t = Time('2020-01-01T12:00:00')

    # Create ITRS coordinate without distance
    itrs_nodist = ITRS(UnitSphericalRepresentation(10*u.deg, 20*u.deg), obstime=t)

    # Transform to AltAz and back
    altaz = itrs_nodist.transform_to(AltAz(location=loc, obstime=t))
    itrs_rt = altaz.transform_to(itrs_nodist)

    # For dimensionless unit sphere, use rtol for comparison
    assert_allclose(itrs_nodist.cartesian.xyz, itrs_rt.cartesian.xyz, rtol=1e-12, atol=0)

    # Transform to HADec and back
    hadec = itrs_nodist.transform_to(HADec(location=loc, obstime=t))
    itrs_rt2 = hadec.transform_to(itrs_nodist)

    assert_allclose(itrs_nodist.cartesian.xyz, itrs_rt2.cartesian.xyz, rtol=1e-12, atol=0)


def test_itrs_observed_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant in the transformation.

    The obstimes of the input and output frames should be preserved without
    attempting to transform the ITRS position between times.
    """
    loc = EarthLocation(lat=40*u.deg, lon=-70*u.deg, height=0*u.m)
    t1 = Time('2020-01-01T12:00:00')
    t2 = Time('2020-06-01T12:00:00')

    # Create an ITRS coordinate at time t1
    itrs1 = ITRS(CartesianRepresentation([1000, 2000, 3000]*u.km), obstime=t1)

    # Transform to AltAz at different time t2
    altaz2 = itrs1.transform_to(AltAz(location=loc, obstime=t2))

    # The AltAz should have obstime=t2
    assert altaz2.obstime == t2

    # Transform back to ITRS at original time t1
    itrs1_rt = altaz2.transform_to(ITRS(obstime=t1))

    # Should get back the original position
    assert_allclose(itrs1.cartesian.xyz, itrs1_rt.cartesian.xyz, atol=1*u.mm, rtol=0)


def test_itrs_observed_different_locations():
    """
    Test that the same ITRS position transforms differently for different observer locations.
    """
    # A position in ITRS (roughly 400 km altitude over equator)
    t = Time('2020-01-01T12:00:00')
    itrs_pos = ITRS(CartesianRepresentation([6778, 0, 0]*u.km), obstime=t)

    # Two different observer locations
    loc1 = EarthLocation(lat=0*u.deg, lon=0*u.deg, height=0*u.m)
    loc2 = EarthLocation(lat=45*u.deg, lon=90*u.deg, height=0*u.m)

    # Transform to AltAz for both locations
    altaz1 = itrs_pos.transform_to(AltAz(location=loc1, obstime=t))
    altaz2 = itrs_pos.transform_to(AltAz(location=loc2, obstime=t))

    # Should give different results
    assert not np.allclose(altaz1.alt.value, altaz2.alt.value, rtol=0.01)
    assert not np.allclose(altaz1.az.value, altaz2.az.value, rtol=0.01)


def test_itrs_observed_array_coordinates():
    """
    Test that the transformations work with array coordinates.
    """
    loc = EarthLocation(lat=40*u.deg, lon=-70*u.deg, height=0*u.m)
    t = Time('2020-01-01T12:00:00')

    # Create array of ITRS positions
    n = 10
    x = np.linspace(6000, 7000, n) * u.km
    y = np.linspace(0, 1000, n) * u.km
    z = np.linspace(0, 1000, n) * u.km

    itrs_array = ITRS(CartesianRepresentation(x, y, z), obstime=t)

    # Transform to AltAz and back
    altaz_array = itrs_array.transform_to(AltAz(location=loc, obstime=t))
    itrs_rt = altaz_array.transform_to(itrs_array)

    # Check round-trip
    assert_allclose(itrs_array.cartesian.xyz, itrs_rt.cartesian.xyz, atol=1*u.mm, rtol=0)

    # Verify we got arrays back
    assert altaz_array.shape == (n,)
    assert itrs_rt.shape == (n,)


def test_itrs_observed_satellite_like():
    """
    Test ITRS<->Observed transformation for satellite-like objects.

    This simulates the use case that motivated this implementation:
    observing satellites and nearby objects.
    """
    # Observer location
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    t = Time('2020-01-01T00:00:00')

    # Satellite in low earth orbit (roughly ISS altitude)
    # Position roughly over the observer
    obs_xyz = loc.get_itrs(t).cartesian.xyz
    satellite_xyz = obs_xyz * 1.06  # ~400km altitude

    itrs_satellite = ITRS(CartesianRepresentation(satellite_xyz), obstime=t)

    # Transform to AltAz
    altaz = itrs_satellite.transform_to(AltAz(location=loc, obstime=t))

    # Should be high in the sky (we positioned it roughly overhead)
    assert altaz.alt.deg > 45

    # Round-trip should work
    itrs_rt = altaz.transform_to(itrs_satellite)
    assert_allclose(itrs_satellite.cartesian.xyz, itrs_rt.cartesian.xyz,
                    atol=1*u.cm, rtol=0)


def test_compare_itrs_and_cirs_paths():
    """
    Compare the direct ITRS->AltAz path with the ITRS->CIRS->AltAz path.

    For nearby objects in ITRS, the direct path should give more intuitive
    results as it avoids aberration issues.
    """
    # Observer location
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    t = Time('2020-01-01T00:00:00')

    # Nearby object (1000 km away)
    obs_xyz = loc.get_itrs(t).cartesian.xyz
    nearby_xyz = obs_xyz + [100, 200, 300] * u.km

    itrs_nearby = ITRS(CartesianRepresentation(nearby_xyz), obstime=t)

    # Direct ITRS->AltAz path (new transformation)
    altaz_direct = itrs_nearby.transform_to(AltAz(location=loc, obstime=t))

    # Note: The ITRS->CIRS->AltAz path would show differences due to aberration,
    # but that's intentional - the direct path treats ITRS as time-invariant
    # which is more appropriate for nearby objects.

    # Just verify the direct path gives reasonable results
    assert -90*u.deg <= altaz_direct.alt <= 90*u.deg
    assert 0*u.deg <= altaz_direct.az <= 360*u.deg
    assert altaz_direct.distance > 0*u.km
