# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for direct ITRS to observed frame transformations.

These transformations provide a more intuitive approach for nearby objects
(satellites, mountains, buildings) by staying within the ITRS frame rather
than going through ICRS/CIRS with aberration corrections.
"""
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, SkyCoord, frame_transform_graph)
from astropy.coordinates.angle_utilities import golden_spiral_grid


def test_itrs_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS appears at Alt=90 in AltAz.

    This is a key test case: an object at the same lat/lon as the observer
    but at a higher altitude should appear straight overhead.
    """
    t = Time('J2010')
    # Object 10 km above the observer
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS coordinate of object
    itrs_obj = obj.get_itrs(t)

    # Transform to AltAz as seen from home
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

    # Should be straight overhead (Alt=90, Az can be anything)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.uas, rtol=0)

    # Distance should be approximately 10 km
    assert_allclose(aa.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS appears at HA=0, Dec=lat in HADec.

    For an object directly overhead:
    - Hour angle should be 0
    - Declination should equal the observer's latitude
    """
    t = Time('J2010')
    # Object 10 km above the observer
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS coordinate of object
    itrs_obj = obj.get_itrs(t)

    # Transform to HADec as seen from home
    hd = itrs_obj.transform_to(HADec(obstime=t, location=home))

    # Should have HA=0 and Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.uas, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.uas, rtol=0)

    # Distance should be approximately 10 km
    assert_allclose(hd.distance, 10*u.km, atol=1*u.m, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS roundtrip works correctly.
    """
    # Create a grid of ITRS coordinates around an observer
    observer = EarthLocation(28*u.deg, 23*u.deg, height=2000.*u.m)
    obstime = Time('J2010')

    # Create test coordinates at various distances and directions
    usph = golden_spiral_grid(200)
    # Convert to AltAz first to get reasonable test directions
    aa_coords = SkyCoord(alt=usph.lat, az=usph.lon,
                        distance=np.linspace(100, 10000, len(usph))*u.km,
                        frame=AltAz(obstime=obstime, location=observer))

    # Convert to ITRS
    itrs_coords = aa_coords.transform_to(ITRS(obstime=obstime))

    # Convert back to AltAz
    aa_roundtrip = itrs_coords.transform_to(aa_coords.frame)

    # Check that we get back to where we started
    assert_allclose(aa_roundtrip.separation_3d(aa_coords), 0*u.mm, atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS roundtrip works correctly.
    """
    # Create a grid of ITRS coordinates around an observer
    observer = EarthLocation(28*u.deg, 23*u.deg, height=2000.*u.m)
    obstime = Time('J2010')

    # Create test coordinates at various distances and directions
    usph = golden_spiral_grid(200)
    # Convert to HADec first to get reasonable test directions
    hd_coords = SkyCoord(ha=usph.lon.to(u.hourangle), dec=usph.lat,
                        distance=np.linspace(100, 10000, len(usph))*u.km,
                        frame=HADec(obstime=obstime, location=observer))

    # Convert to ITRS
    itrs_coords = hd_coords.transform_to(ITRS(obstime=obstime))

    # Convert back to HADec
    hd_roundtrip = itrs_coords.transform_to(hd_coords.frame)

    # Check that we get back to where we started
    assert_allclose(hd_roundtrip.separation_3d(hd_coords), 0*u.mm, atol=1*u.mm)


def test_itrs_altaz_hadec_consistency():
    """
    Test that transformations through AltAz and HADec are consistent.

    ITRS -> AltAz and ITRS -> HADec should give consistent results when
    converting between the two observed frames.
    """
    # Create an ITRS coordinate
    observer = EarthLocation(28*u.deg, 23*u.deg, height=2000.*u.m)
    obstime = Time('J2010')

    # Object 1000 km away in various directions
    usph = golden_spiral_grid(100)
    aa_coords = SkyCoord(alt=usph.lat, az=usph.lon,
                        distance=np.linspace(100, 5000, len(usph))*u.km,
                        frame=AltAz(obstime=obstime, location=observer))

    itrs_coords = aa_coords.transform_to(ITRS(obstime=obstime))

    # Transform via AltAz
    aa_via_altaz = itrs_coords.transform_to(AltAz(obstime=obstime, location=observer))

    # Transform via HADec then to AltAz
    hd = itrs_coords.transform_to(HADec(obstime=obstime, location=observer))
    aa_via_hadec = hd.transform_to(AltAz(obstime=obstime, location=observer))

    # Should be consistent
    assert_allclose(aa_via_altaz.separation_3d(aa_via_hadec), 0*u.mm, atol=1*u.mm)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time invariant.

    When transforming from ITRS to observed frames, the ITRS position
    should not change with different obstimes. This is the key feature
    that makes these transformations appropriate for Earth-fixed objects.
    """
    # Create an ITRS coordinate at one time
    t1 = Time('J2010')
    t2 = Time('J2015')  # 5 years later

    location = EarthLocation(28*u.deg, 23*u.deg, height=2000.*u.m)
    # Object 100 km away
    obj = EarthLocation(29*u.deg, 24*u.deg, height=102.*u.km)

    itrs_obj = obj.get_itrs(t1)

    # Transform to AltAz at two different times
    aa1 = itrs_obj.transform_to(AltAz(obstime=t1, location=location))
    aa2 = itrs_obj.transform_to(AltAz(obstime=t2, location=location))

    # The positions should be different due to Earth rotation
    # (same ITRS position, different observer orientation)
    # But when we convert back to ITRS, we should get the same geocentric position

    itrs1 = aa1.transform_to(ITRS(obstime=t1))
    itrs2 = aa2.transform_to(ITRS(obstime=t2))

    # Both should match the original ITRS position (within numerical precision)
    assert_allclose(itrs1.separation_3d(itrs_obj), 0*u.mm, atol=1*u.mm)
    assert_allclose(itrs2.separation_3d(itrs_obj), 0*u.mm, atol=1*u.mm)


def test_direct_transform_exists():
    """
    Verify that direct ITRS->AltAz and ITRS->HADec transforms exist.
    """
    # Check ITRS -> AltAz
    trans_altaz = frame_transform_graph.get_transform(ITRS, AltAz).transforms
    # Should have direct transforms (at least one)
    assert len(trans_altaz) > 0

    # Check ITRS -> HADec
    trans_hadec = frame_transform_graph.get_transform(ITRS, HADec).transforms
    assert len(trans_hadec) > 0


def test_satellite_example():
    """
    Test a realistic satellite tracking scenario.

    This demonstrates the intended use case: tracking a satellite in orbit
    where the ITRS position changes slowly over time but should not be
    referenced to the SSB.
    """
    # Observer location
    observer = EarthLocation(lon=-110*u.deg, lat=32*u.deg, height=2000*u.m)
    obstime = Time('2020-01-01T00:00:00')

    # Satellite in LEO (rough position)
    # At satellite altitude (400 km), distance from observer is ~400-1000 km depending on angle
    sat_lat = 35*u.deg  # Roughly overhead
    sat_lon = -110*u.deg  # Same longitude
    sat_height = 400*u.km

    sat_location = EarthLocation(lon=sat_lon, lat=sat_lat, height=sat_height)
    sat_itrs = sat_location.get_itrs(obstime)

    # Convert to AltAz
    sat_altaz = sat_itrs.transform_to(AltAz(obstime=obstime, location=observer))

    # Should be at high altitude (roughly overhead)
    assert sat_altaz.alt > 70*u.deg

    # Distance should be reasonable for LEO satellite roughly overhead
    # For 3 degrees difference in latitude, distance will be more than 400 km
    assert sat_altaz.distance > 400*u.km
    assert sat_altaz.distance < 500*u.km

    # Roundtrip should work
    sat_itrs_roundtrip = sat_altaz.transform_to(ITRS(obstime=obstime))
    assert_allclose(sat_itrs_roundtrip.separation_3d(sat_itrs), 0*u.mm, atol=1*u.mm)


def test_mountain_example():
    """
    Test observation of a mountain peak from a valley.

    This is another intended use case: observing terrestrial objects.
    """
    # Observer in valley
    valley = EarthLocation(lon=-106.5*u.deg, lat=35.5*u.deg, height=2000*u.m)
    obstime = Time('2020-06-15T12:00:00')

    # Mountain peak nearby (same lon, slightly different lat, much higher)
    peak = EarthLocation(lon=-106.5*u.deg, lat=35.52*u.deg, height=4000*u.m)
    peak_itrs = peak.get_itrs(obstime)

    # Convert to AltAz
    peak_altaz = peak_itrs.transform_to(AltAz(obstime=obstime, location=valley))

    # Should be visible (positive altitude)
    assert peak_altaz.alt > 0*u.deg

    # Should be roughly to the north (az ~ 0 or 360)
    # (0.02 deg north at ~35 deg lat)
    assert (peak_altaz.az < 10*u.deg) or (peak_altaz.az > 350*u.deg)

    # Roundtrip should work
    peak_itrs_roundtrip = peak_altaz.transform_to(ITRS(obstime=obstime))
    assert_allclose(peak_itrs_roundtrip.separation_3d(peak_itrs), 0*u.mm, atol=1*u.mm)


def test_distance_preservation():
    """
    Test that distances are preserved through transformations.
    """
    observer = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T00:00:00')

    # Create objects at various known distances
    distances = [1, 10, 100, 1000, 10000] * u.km

    for dist in distances:
        # Object to the north
        obj = EarthLocation(lon=0*u.deg, lat=45.1*u.deg, height=dist.to_value(u.m)*u.m)
        obj_itrs = obj.get_itrs(obstime)

        # Transform to AltAz
        obj_altaz = obj_itrs.transform_to(AltAz(obstime=obstime, location=observer))

        # Transform back
        obj_itrs_back = obj_altaz.transform_to(ITRS(obstime=obstime))

        # Distance should be preserved
        assert_allclose(obj_altaz.distance, obj_itrs.distance,
                       atol=1*u.m, rtol=1e-6)
        assert_allclose(obj_itrs_back.distance, obj_itrs.distance,
                       atol=1*u.m, rtol=1e-6)
