# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz, HADec) transformations.

These tests verify that the direct ITRS<->Observed transformations work correctly
for Earth-fixed objects like satellites, buildings, and mountains.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec, CIRS
from astropy.tests.helper import assert_quantity_allclose as assert_allclose


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS transforms to Alt=90 in AltAz.

    This is the direct, intuitive approach that stays within ITRS, avoiding the
    complexity of geocentric vs topocentric aberration issues.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.km)

    # Object directly overhead (10 km above observer)
    obj = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10.*u.km)

    # Get ITRS coordinates for the object
    itrs_obj = obj.get_itrs(t)

    # Transform to AltAz
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

    # Should be straight overhead (Alt=90 degrees)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    # Distance should be approximately 10 km
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS transforms to HA=0, Dec=lat in HADec.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.km)

    # Object directly overhead (10 km above observer)
    obj = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10.*u.km)

    # Get ITRS coordinates for the object
    itrs_obj = obj.get_itrs(t)

    # Transform to HADec
    hd = itrs_obj.transform_to(HADec(obstime=t, location=home))

    # Should be at HA=0 (on meridian), Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec, rtol=0)
    # Distance should be approximately 10 km
    assert_allclose(hd.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_to_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS round-trips correctly.
    """
    t = Time('J2015')
    home = EarthLocation(lon=120*u.deg, lat=-35*u.deg, height=100*u.m)

    # Create an ITRS coordinate for a nearby object
    obj_loc = EarthLocation(lon=120.1*u.deg, lat=-35.1*u.deg, height=5*u.km)
    itrs_obj = obj_loc.get_itrs(t)

    # Round trip through AltAz
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))
    itrs_back = aa.transform_to(ITRS(obstime=t))

    # Should recover original position
    assert_allclose(itrs_obj.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm, rtol=0)


def test_itrs_to_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS round-trips correctly.
    """
    t = Time('J2015')
    home = EarthLocation(lon=120*u.deg, lat=-35*u.deg, height=100*u.m)

    # Create an ITRS coordinate for a nearby object
    obj_loc = EarthLocation(lon=120.1*u.deg, lat=-35.1*u.deg, height=5*u.km)
    itrs_obj = obj_loc.get_itrs(t)

    # Round trip through HADec
    hd = itrs_obj.transform_to(HADec(obstime=t, location=home))
    itrs_back = hd.transform_to(ITRS(obstime=t))

    # Should recover original position
    assert_allclose(itrs_obj.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm, rtol=0)


def test_itrs_to_altaz_multiple_objects():
    """
    Test transformation of multiple ITRS objects to AltAz simultaneously.
    """
    t = Time('J2020')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km)

    # Create multiple objects at different positions
    lons = np.array([0, 0.1, -0.1]) * u.deg
    lats = np.array([45, 45.1, 44.9]) * u.deg
    heights = np.array([1, 2, 3]) * u.km

    obj_locs = EarthLocation(lon=lons, lat=lats, height=heights)
    itrs_objs = obj_locs.get_itrs(t)

    # Transform all at once
    aa = itrs_objs.transform_to(AltAz(obstime=t, location=home))

    # Check that we got multiple results
    assert aa.alt.shape == (3,)
    assert aa.az.shape == (3,)

    # First object should be roughly overhead
    assert aa.alt[0] > 85*u.deg

    # Check distances are reasonable
    assert_allclose(aa.distance, [1, 2, 3]*u.km, atol=100*u.m, rtol=0.1)


def test_itrs_obstime_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant in the transformation.

    This is a key feature: when transforming ITRS to observed frames, the ITRS
    position should not change with time (unlike transforms through celestial frames).
    """
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km)
    obj_loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=10*u.km)

    t1 = Time('J2000')
    t2 = Time('J2020')

    # Get ITRS at one time
    itrs_obj = obj_loc.get_itrs(t1)

    # Transform to AltAz at different obstimes
    aa1 = itrs_obj.transform_to(AltAz(obstime=t1, location=home))
    aa2 = itrs_obj.transform_to(AltAz(obstime=t2, location=home))

    # Both should show object straight overhead (ITRS position is Earth-fixed)
    assert_allclose(aa1.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)
    assert_allclose(aa2.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # Distances should be the same
    assert_allclose(aa1.distance, aa2.distance, atol=1*u.mm, rtol=0)


def test_altaz_to_hadec_via_itrs():
    """
    Test that AltAz -> ITRS -> HADec produces consistent results.
    """
    t = Time('J2015')
    home = EarthLocation(lon=15*u.deg, lat=60*u.deg, height=50*u.m)

    # Create an AltAz coordinate
    aa = AltAz(az=45*u.deg, alt=30*u.deg, distance=5*u.km,
               obstime=t, location=home)

    # Transform through ITRS to HADec
    itrs = aa.transform_to(ITRS(obstime=t))
    hd = itrs.transform_to(HADec(obstime=t, location=home))

    # Round trip back to AltAz
    aa_back = hd.transform_to(ITRS(obstime=t)).transform_to(
        AltAz(obstime=t, location=home))

    # Should recover original coordinates
    assert_allclose(aa.az, aa_back.az, atol=0.1*u.arcsec, rtol=0)
    assert_allclose(aa.alt, aa_back.alt, atol=0.1*u.arcsec, rtol=0)
    assert_allclose(aa.distance, aa_back.distance, atol=1*u.mm, rtol=0)


def test_itrs_to_altaz_no_distance():
    """
    Test transformation with UnitSphericalRepresentation (no distance).
    """
    t = Time('J2010')
    home = EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.km)

    # Create ITRS with unit spherical representation
    itrs = ITRS(x=1, y=0, z=0, representation_type='unitspherical', obstime=t)

    # Transform to AltAz
    aa = itrs.transform_to(AltAz(obstime=t, location=home))

    # Should have unit spherical representation in output
    assert hasattr(aa, 'az')
    assert hasattr(aa, 'alt')
    assert aa.distance.unit == u.dimensionless_unscaled


def test_compare_itrs_path_vs_icrs_path():
    """
    Compare ITRS->AltAz direct path with ITRS->ICRS->AltAz path for distant objects.

    For distant celestial objects, the path through ICRS should account for aberration,
    while the direct ITRS path does not. For nearby Earth-fixed objects, the direct
    ITRS path is more appropriate.
    """
    t = Time('J2015')
    home = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km)

    # For a very distant object (1 AU), the two paths should differ noticeably
    # because of aberration effects
    distant_itrs = ITRS(x=1*u.AU, y=0*u.AU, z=0*u.AU, obstime=t)

    # Direct ITRS path (no aberration correction)
    aa_direct = distant_itrs.transform_to(AltAz(obstime=t, location=home))

    # Note: The ICRS path would include aberration corrections, so we expect
    # these to differ for distant objects. This test just verifies the direct
    # path works without errors.
    assert hasattr(aa_direct, 'alt')
    assert hasattr(aa_direct, 'az')


def test_satellite_tracking_example():
    """
    Demonstrate satellite tracking use case - the primary motivation for these transforms.

    This simulates tracking a satellite in a circular orbit at ISS altitude.
    """
    # Observation time and location
    t = Time('2020-01-01T12:00:00')
    observatory = EarthLocation(lon=-70*u.deg, lat=40*u.deg, height=100*u.m)

    # Simulate satellite at ISS altitude (~400 km) in a simple circular orbit
    # Place it roughly overhead for simplicity
    satellite_loc = EarthLocation(lon=-70*u.deg, lat=40*u.deg, height=400*u.km)
    satellite_itrs = satellite_loc.get_itrs(t)

    # Transform to AltAz for tracking
    satellite_altaz = satellite_itrs.transform_to(
        AltAz(obstime=t, location=observatory))

    # Satellite should be roughly overhead
    assert satellite_altaz.alt > 80*u.deg

    # Check distance is reasonable
    assert 390*u.km < satellite_altaz.distance < 410*u.km

    # Verify we can track at different times (satellite position would change in reality,
    # but here we're just checking the transform works)
    t2 = Time('2020-01-01T12:01:00')
    satellite_altaz_later = satellite_itrs.transform_to(
        AltAz(obstime=t2, location=observatory))

    # In this simple test, position should be similar (same ITRS coords)
    # In reality, you'd update the ITRS coordinates for the satellite's motion
    assert_allclose(satellite_altaz.alt, satellite_altaz_later.alt, atol=1*u.arcsec)


def test_mountain_observation():
    """
    Test observing a fixed mountain peak - another key use case.
    """
    t = Time('2021-06-15T18:00:00')

    # Observer location
    valley_location = EarthLocation(lon=8.5*u.deg, lat=47.0*u.deg, height=400*u.m)

    # Mountain peak (e.g., a simplified Matterhorn position)
    peak_location = EarthLocation(lon=8.52*u.deg, lat=47.05*u.deg, height=4478*u.m)

    # Get ITRS coordinates for the peak
    peak_itrs = peak_location.get_itrs(t)

    # Transform to AltAz to find where to point telescope
    peak_altaz = peak_itrs.transform_to(AltAz(obstime=t, location=valley_location))

    # Peak should be visible (positive altitude)
    assert peak_altaz.alt > 0*u.deg

    # Distance should be reasonable (few km to few tens of km)
    assert 1*u.km < peak_altaz.distance < 50*u.km

    # Test that the peak stays in the same place at different times
    # (mountains don't move!)
    t2 = Time('2021-06-15T20:00:00')
    peak_altaz_later = peak_itrs.transform_to(AltAz(obstime=t2, location=valley_location))

    # Altitude and azimuth should be identical (Earth-fixed object)
    assert_allclose(peak_altaz.alt, peak_altaz_later.alt, atol=0.1*u.arcsec)
    assert_allclose(peak_altaz.az, peak_altaz_later.az, atol=0.1*u.arcsec)


def test_different_observatories():
    """
    Test that the same ITRS object appears at different alt/az from different locations.
    """
    t = Time('J2015')

    # Target: an object at a specific ITRS location
    target_loc = EarthLocation(lon=0*u.deg, lat=0*u.deg, height=100*u.km)
    target_itrs = target_loc.get_itrs(t)

    # Two different observer locations
    obs1 = EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.km)
    obs2 = EarthLocation(lon=90*u.deg, lat=0*u.deg, height=0*u.km)

    # Transform to AltAz from each location
    aa1 = target_itrs.transform_to(AltAz(obstime=t, location=obs1))
    aa2 = target_itrs.transform_to(AltAz(obstime=t, location=obs2))

    # Should be overhead from obs1
    assert aa1.alt > 85*u.deg

    # Should be on horizon from obs2
    assert aa2.alt < 5*u.deg
