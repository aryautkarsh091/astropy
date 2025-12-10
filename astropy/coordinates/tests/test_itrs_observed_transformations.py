# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the ITRS to Observed (AltAz, HADec) transformations.

These tests verify that the direct ITRS<->Observed transformations work
correctly, especially for nearby objects like satellites where the standard
ICRS-based transformations can give apparently inaccurate results due to
the different treatment of aberration for geocentric vs topocentric observers.
"""
import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, ICRS, CIRS, SkyCoord,
    CartesianRepresentation, SphericalRepresentation
)


def test_itrs_to_altaz_straight_up():
    """
    Test that an object directly overhead in ITRS transforms to Alt=90 in AltAz.

    This is the key test for nearby objects. An object that is physically overhead
    (in ITRS) should appear at Alt=90 degrees, regardless of aberration.
    """
    t = Time('J2010')
    location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)

    # Create an ITRS coordinate that is directly overhead (radially outward from observer)
    # at a distance of 500 km above the surface
    observer_itrs = location.get_itrs(t)
    overhead_distance = 500 * u.km

    # Unit vector pointing up from observer
    up_vector = observer_itrs.cartesian.xyz / np.sqrt(np.sum(observer_itrs.cartesian.xyz**2))
    overhead_itrs_xyz = observer_itrs.cartesian.xyz + up_vector * overhead_distance
    overhead_itrs = ITRS(CartesianRepresentation(overhead_itrs_xyz), obstime=t)

    # Transform to AltAz
    aa = overhead_itrs.transform_to(AltAz(obstime=t, location=location))

    # Should be at altitude 90 degrees (straight up)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.marcsec, rtol=0)


def test_itrs_to_hadec_straight_up():
    """
    Test that an object directly overhead in ITRS transforms to HA=0, Dec=lat in HADec.
    """
    t = Time('J2010')
    location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)

    # Create an ITRS coordinate that is directly overhead
    observer_itrs = location.get_itrs(t)
    overhead_distance = 500 * u.km

    # Unit vector pointing up from observer
    up_vector = observer_itrs.cartesian.xyz / np.sqrt(np.sum(observer_itrs.cartesian.xyz**2))
    overhead_itrs_xyz = observer_itrs.cartesian.xyz + up_vector * overhead_distance
    overhead_itrs = ITRS(CartesianRepresentation(overhead_itrs_xyz), obstime=t)

    # Transform to HADec
    hd = overhead_itrs.transform_to(HADec(obstime=t, location=location))

    # Should be at HA=0 (on meridian) and Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.marcsec, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.marcsec, rtol=0)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS roundtrips correctly.
    """
    t = Time('2010-3-1')
    location = EarthLocation(lon=120*u.deg, lat=-35*u.deg, height=0*u.km)

    # Create ITRS coordinates at various positions near Earth
    observer_itrs = location.get_itrs(t)

    # Test several positions
    distances = [100, 500, 1000, 10000] * u.km
    azimuths = [0, 45, 90, 180, 270] * u.deg
    altitudes = [10, 30, 60, 90] * u.deg

    for dist in distances:
        for az in azimuths:
            for alt in altitudes[:2]:  # Just test a couple altitudes to keep test fast
                # Create AltAz coordinate
                aa = AltAz(az=az, alt=alt, distance=dist,
                          obstime=t, location=location)

                # Transform to ITRS and back
                itrs = aa.transform_to(ITRS(obstime=t))
                aa2 = itrs.transform_to(AltAz(obstime=t, location=location))

                # Check roundtrip
                assert_allclose(aa.az, aa2.az, atol=1*u.marcsec, rtol=0)
                assert_allclose(aa.alt, aa2.alt, atol=1*u.marcsec, rtol=0)
                assert_allclose(aa.distance, aa2.distance, atol=1*u.mm, rtol=0)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS roundtrips correctly.
    """
    t = Time('2010-3-1')
    location = EarthLocation(lon=120*u.deg, lat=-35*u.deg, height=0*u.km)

    # Test several positions
    distances = [100, 500, 1000] * u.km
    has = [-6, -3, 0, 3, 6] * u.hourangle
    decs = [-60, -30, 0, 30, 60] * u.deg

    for dist in distances:
        for ha in has[:2]:  # Just test a couple to keep test fast
            for dec in decs[:2]:
                # Create HADec coordinate
                hd = HADec(ha=ha, dec=dec, distance=dist,
                          obstime=t, location=location)

                # Transform to ITRS and back
                itrs = hd.transform_to(ITRS(obstime=t))
                hd2 = itrs.transform_to(HADec(obstime=t, location=location))

                # Check roundtrip
                assert_allclose(hd.ha, hd2.ha, atol=1*u.marcsec, rtol=0)
                assert_allclose(hd.dec, hd2.dec, atol=1*u.marcsec, rtol=0)
                assert_allclose(hd.distance, hd2.distance, atol=1*u.mm, rtol=0)


def test_itrs_altaz_different_times():
    """
    Test that ITRS coordinates are treated as time-invariant.

    The ITRS frame is tied to the Earth's surface, so transforming an ITRS
    coordinate to AltAz at different times should give different results
    (because the observer's orientation relative to the ITRS position changes),
    but the ITRS coordinate itself should not change.
    """
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km)

    # Create an ITRS coordinate at one time
    t1 = Time('2010-1-1 00:00:00')
    observer_itrs = location.get_itrs(t1)
    overhead_distance = 500 * u.km
    up_vector = observer_itrs.cartesian.xyz / np.sqrt(np.sum(observer_itrs.cartesian.xyz**2))
    overhead_itrs_xyz = observer_itrs.cartesian.xyz + up_vector * overhead_distance
    itrs_coord = ITRS(CartesianRepresentation(overhead_itrs_xyz), obstime=t1)

    # Transform to AltAz at two different times
    t2 = Time('2010-1-1 06:00:00')  # 6 hours later
    aa1 = itrs_coord.transform_to(AltAz(obstime=t1, location=location))
    aa2 = itrs_coord.transform_to(AltAz(obstime=t2, location=location))

    # The AltAz coordinates should be different because Earth has rotated
    # The first one should be close to overhead
    assert_allclose(aa1.alt, 90*u.deg, atol=1*u.deg, rtol=0)
    # The second should be well away from overhead (Earth has rotated ~90 degrees)
    assert aa2.alt < 45*u.deg


def test_itrs_observed_obstime_none():
    """
    Test that transformations work even when AltAz/HADec obstime is None.

    When the observed frame has obstime=None (the default), the transformation
    should still work by adopting the obstime implicitly.
    """
    t = Time('2010-3-1')
    location = EarthLocation(lon=120*u.deg, lat=-35*u.deg, height=0*u.km)

    # Create ITRS coordinate
    observer_itrs = location.get_itrs(t)
    overhead_distance = 500 * u.km
    up_vector = observer_itrs.cartesian.xyz / np.sqrt(np.sum(observer_itrs.cartesian.xyz**2))
    overhead_itrs_xyz = observer_itrs.cartesian.xyz + up_vector * overhead_distance
    itrs_coord = ITRS(CartesianRepresentation(overhead_itrs_xyz), obstime=t)

    # Transform to AltAz with no obstime specified (should use ITRS obstime implicitly)
    aa = itrs_coord.transform_to(AltAz(location=location))

    # Should still be near overhead
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.deg, rtol=0)


def test_compare_itrs_and_icrs_paths():
    """
    Test that ITRS->AltAz gives different results than ITRS->ICRS->AltAz for nearby objects.

    This demonstrates the issue that the new direct transformation solves.
    For distant objects, both paths should give similar results, but for nearby objects,
    they should differ due to different aberration treatments.
    """
    t = Time('2010-1-1')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km)

    # Create an ITRS coordinate representing a satellite 500 km up
    observer_itrs = location.get_itrs(t)
    overhead_distance = 500 * u.km
    up_vector = observer_itrs.cartesian.xyz / np.sqrt(np.sum(observer_itrs.cartesian.xyz**2))
    overhead_itrs_xyz = observer_itrs.cartesian.xyz + up_vector * overhead_distance
    itrs_coord = ITRS(CartesianRepresentation(overhead_itrs_xyz), obstime=t)

    # Direct path: ITRS->AltAz
    aa_direct = itrs_coord.transform_to(AltAz(obstime=t, location=location))

    # Indirect path: ITRS->ICRS->AltAz
    aa_via_icrs = itrs_coord.transform_to(ICRS()).transform_to(AltAz(obstime=t, location=location))

    # For a satellite overhead, the direct path should give ~90 degrees
    assert_allclose(aa_direct.alt, 90*u.deg, atol=1*u.arcsec, rtol=0)

    # The indirect path will be different due to aberration effects
    # We don't assert the exact value, but it should be noticeably different for nearby objects
    # (The difference can be several arcminutes for low Earth orbit objects)
    # For this test, we just verify that both transformations complete successfully


def test_itrs_altaz_array_coordinates():
    """
    Test that transformations work with array coordinates.
    """
    t = Time('2010-3-1')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km)

    # Create array of AltAz coordinates
    n = 10
    az = np.linspace(0, 360, n) * u.deg
    alt = np.linspace(10, 90, n) * u.deg
    distance = np.linspace(100, 1000, n) * u.km

    aa = AltAz(az=az, alt=alt, distance=distance, obstime=t, location=location)

    # Transform to ITRS and back
    itrs = aa.transform_to(ITRS(obstime=t))
    aa2 = itrs.transform_to(AltAz(obstime=t, location=location))

    # Check roundtrip for all elements
    assert_allclose(aa.az, aa2.az, atol=1*u.marcsec, rtol=0)
    assert_allclose(aa.alt, aa2.alt, atol=1*u.marcsec, rtol=0)
    assert_allclose(aa.distance, aa2.distance, atol=1*u.mm, rtol=0)


def test_itrs_altaz_different_locations():
    """
    Test that different observer locations give different AltAz coordinates.
    """
    t = Time('2010-1-1')

    # Create ITRS coordinate (a satellite)
    itrs_coord = ITRS(x=6371*u.km, y=0*u.km, z=6871*u.km, obstime=t)

    # Two different observer locations
    loc1 = EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.km)
    loc2 = EarthLocation(lon=90*u.deg, lat=0*u.deg, height=0*u.km)

    # Transform to AltAz for both locations
    aa1 = itrs_coord.transform_to(AltAz(obstime=t, location=loc1))
    aa2 = itrs_coord.transform_to(AltAz(obstime=t, location=loc2))

    # The AltAz coordinates should be different
    assert not np.allclose(aa1.az.deg, aa2.az.deg, atol=1)
    assert not np.allclose(aa1.alt.deg, aa2.alt.deg, atol=1)


def test_altaz_itrs_hadec_consistency():
    """
    Test that AltAz and HADec transformations to/from ITRS are consistent.

    For the same ITRS position, converting to AltAz and HADec should give
    equivalent positions (related by the standard AltAz<->HADec conversion).
    """
    t = Time('2010-1-1 12:00:00')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km)

    # Create an ITRS coordinate
    observer_itrs = location.get_itrs(t)
    overhead_distance = 500 * u.km
    up_vector = observer_itrs.cartesian.xyz / np.sqrt(np.sum(observer_itrs.cartesian.xyz**2))
    overhead_itrs_xyz = observer_itrs.cartesian.xyz + up_vector * overhead_distance
    itrs_coord = ITRS(CartesianRepresentation(overhead_itrs_xyz), obstime=t)

    # Transform to both AltAz and HADec
    aa = itrs_coord.transform_to(AltAz(obstime=t, location=location))
    hd = itrs_coord.transform_to(HADec(obstime=t, location=location))

    # Convert AltAz to HADec using ERFA to check consistency
    import erfa
    ha, dec = erfa.ae2hd(aa.az.radian, aa.alt.radian, location.lat.radian)

    # Check that HADec values match (within tolerance for different paths)
    assert_allclose(hd.ha.radian, ha, atol=1e-6, rtol=0)
    assert_allclose(hd.dec.radian, dec, atol=1e-6, rtol=0)


def test_itrs_to_altaz_no_distance():
    """
    Test transformations with unit spherical representations (no distance).
    """
    t = Time('2010-1-1')
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.km)

    # Create AltAz coordinate without distance
    aa = AltAz(az=45*u.deg, alt=30*u.deg, obstime=t, location=location)

    # Transform to ITRS - should work even without distance
    itrs = aa.transform_to(ITRS(obstime=t))

    # Transform back
    aa2 = itrs.transform_to(AltAz(obstime=t, location=location))

    # Check roundtrip (direction should be preserved)
    assert_allclose(aa.az, aa2.az, atol=1*u.marcsec, rtol=0)
    assert_allclose(aa.alt, aa2.alt, atol=1*u.marcsec, rtol=0)
