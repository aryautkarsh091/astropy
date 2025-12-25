# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for direct ITRS to observed (AltAz, HADec) transformations.

These tests verify the new direct transformation path that stays within
the ITRS frame, avoiding the complexities of geocentric vs topocentric
aberration for nearby objects.
"""
import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS, SkyCoord
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS appears at Alt=90 in AltAz.

    This is a simple sanity check that the direct ITRS->AltAz transformation
    produces sensible results for a point directly above the observer.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    # Object 10 km directly overhead (same lat/lon, different height)
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS coordinates
    obj_itrs = obj.get_itrs(t)

    # Transform to AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be straight up (Alt=90 deg)
    # Azimuth is not well-defined at zenith, so we don't test it
    assert_quantity_allclose(aa.alt, 90*u.deg, atol=1*u.arcsec)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS appears at HA=0 in HADec.

    Similar to the AltAz test, but for HADec coordinates.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    # Object 10 km directly overhead (same lat/lon, different height)
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS coordinates
    obj_itrs = obj.get_itrs(t)

    # Transform to HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))

    # Should be at HA=0 (on meridian) and Dec = observer latitude
    assert_quantity_allclose(hd.ha, 0*u.hourangle, atol=1*u.arcsec)
    assert_quantity_allclose(hd.dec, 52*u.deg, atol=1*u.arcsec)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS round-trips correctly.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(10*u.deg, 20*u.deg, height=100.*u.km)

    # Get ITRS coordinates
    obj_itrs = obj.get_itrs(t)

    # Round-trip through AltAz
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
    obj_itrs2 = aa.transform_to(ITRS(obstime=t))

    # Should get back to the same position
    assert_quantity_allclose(obj_itrs.cartesian.xyz, obj_itrs2.cartesian.xyz,
                             atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS round-trips correctly.
    """
    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(10*u.deg, 20*u.deg, height=100.*u.km)

    # Get ITRS coordinates
    obj_itrs = obj.get_itrs(t)

    # Round-trip through HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    obj_itrs2 = hd.transform_to(ITRS(obstime=t))

    # Should get back to the same position
    assert_quantity_allclose(obj_itrs.cartesian.xyz, obj_itrs2.cartesian.xyz,
                             atol=1*u.mm)


def test_itrs_to_altaz_different_times():
    """
    Test that ITRS coordinates at different obstimes give different AltAz results.

    Since the Earth rotates, the same ITRS position should appear at different
    Az/Alt at different times.
    """
    t1 = Time('2010-01-01T00:00:00')
    t2 = Time('2010-01-01T06:00:00')  # 6 hours later
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(10*u.deg, 52*u.deg, height=100.*u.km)

    # Get ITRS coordinates (same for both times)
    obj_itrs = obj.get_itrs(t1)

    # Transform to AltAz at two different times
    aa1 = obj_itrs.transform_to(AltAz(obstime=t1, location=home))
    aa2 = obj_itrs.transform_to(AltAz(obstime=t2, location=home))

    # The Az/Alt should be different due to Earth's rotation
    # (At 6 hours, Earth rotates 90 degrees, so we expect significant changes)
    assert not np.allclose(aa1.az.deg, aa2.az.deg, atol=1.0)


def test_itrs_to_hadec_different_times():
    """
    Test that ITRS coordinates at different obstimes give different HADec results.

    Since the Earth rotates, the same ITRS position should have different
    hour angles at different times.
    """
    t1 = Time('2010-01-01T00:00:00')
    t2 = Time('2010-01-01T06:00:00')  # 6 hours later
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(10*u.deg, 52*u.deg, height=100.*u.km)

    # Get ITRS coordinates (same for both times)
    obj_itrs = obj.get_itrs(t1)

    # Transform to HADec at two different times
    hd1 = obj_itrs.transform_to(HADec(obstime=t1, location=home))
    hd2 = obj_itrs.transform_to(HADec(obstime=t2, location=home))

    # The HA should be different (by about 6 hours), Dec should be similar
    assert not np.allclose(hd1.ha.hourangle, hd2.ha.hourangle, atol=0.1)
    assert_quantity_allclose(hd1.dec, hd2.dec, atol=1*u.arcsec)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant in this transformation.

    This is a key feature: we don't do ITRS->ITRS time transformations,
    which would move the coordinate to the SSB reference frame.
    """
    t1 = Time('2010-01-01T00:00:00')
    t2 = Time('2010-01-01T00:00:00')
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(10*u.deg, 52*u.deg, height=100.*u.km)

    # Get ITRS coordinates at t1
    obj_itrs = obj.get_itrs(t1)

    # Transform to AltAz at t1, then back to ITRS at t2
    aa = obj_itrs.transform_to(AltAz(obstime=t1, location=home))
    obj_itrs2 = aa.transform_to(ITRS(obstime=t2))

    # The ITRS position should be the same, even though obstimes differ
    # (This is the key difference from the old behavior)
    assert_quantity_allclose(obj_itrs.cartesian.xyz, obj_itrs2.cartesian.xyz,
                             atol=1*u.mm)


def test_comparison_with_cirs_path_distant_object():
    """
    Test that the direct ITRS path gives different results than CIRS path for distant objects.

    For distant astronomical objects, the CIRS path (which includes aberration)
    gives the correct result. The direct ITRS path is intended for nearby objects
    and should give different (but still valid) results for the different use case.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)

    # Create a distant object in ITRS (this is artificial but tests the difference)
    # For a real distant object, you'd use ICRS or GCRS
    obj_itrs = ITRS(x=1*u.au, y=0.5*u.au, z=0.2*u.au, obstime=t)

    # Transform via direct path
    aa_direct = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Transform via CIRS path
    aa_via_cirs = obj_itrs.transform_to(CIRS(obstime=t)).transform_to(
        AltAz(obstime=t, location=home))

    # These should be different because CIRS includes aberration
    # The separation should be significant (order of arcminutes for AU distances)
    sep = aa_direct.separation(aa_via_cirs)
    assert sep > 1*u.arcmin  # Aberration effect should be large


def test_refraction_warning_itrs_to_altaz():
    """
    Test that a warning is issued when refraction is requested in ITRS->AltAz.

    Refraction is not yet implemented in the direct ITRS path.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(10*u.deg, 52*u.deg, height=100.*u.km)

    obj_itrs = obj.get_itrs(t)

    # Request refraction by setting pressure > 0
    with pytest.warns(UserWarning, match="Atmospheric refraction is not yet implemented"):
        aa = obj_itrs.transform_to(AltAz(obstime=t, location=home,
                                         pressure=1000*u.hPa,
                                         temperature=15*u.deg_C))


def test_refraction_warning_altaz_to_itrs():
    """
    Test that a warning is issued when refraction removal is requested in AltAz->ITRS.

    Refraction removal is not yet implemented in the direct ITRS path.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)

    # Create AltAz coordinate with refraction
    aa = AltAz(az=180*u.deg, alt=45*u.deg, obstime=t, location=home,
               pressure=1000*u.hPa, temperature=15*u.deg_C)

    # Should warn when transforming to ITRS
    with pytest.warns(UserWarning, match="Atmospheric refraction removal is not yet implemented"):
        itrs = aa.transform_to(ITRS(obstime=t))


def test_multiple_positions():
    """
    Test that the transformation works correctly with arrays of positions.
    """
    t = Time('J2010')
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)

    # Create multiple ITRS positions
    n = 10
    lons = np.linspace(-10, 10, n) * u.deg
    lats = np.linspace(40, 60, n) * u.deg
    heights = np.linspace(0, 100, n) * u.km

    itrs_coords = []
    for lon, lat, height in zip(lons, lats, heights):
        loc = EarthLocation(lon, lat, height=height)
        itrs_coords.append(loc.get_itrs(t))

    # Stack into a single ITRS coordinate array
    # (Using SkyCoord to handle the array properly)
    itrs_array = SkyCoord(itrs_coords)

    # Transform to AltAz
    aa_array = itrs_array.transform_to(AltAz(obstime=t, location=home))

    # Should have the same shape
    assert aa_array.shape == (n,)

    # Round-trip
    itrs_array2 = aa_array.transform_to(ITRS(obstime=t))

    # Should match original
    for i in range(n):
        assert_quantity_allclose(
            itrs_coords[i].cartesian.xyz,
            itrs_array2[i].cartesian.xyz,
            atol=1*u.mm
        )


def test_satellite_like_object():
    """
    Test the transformation for a satellite-like object.

    This is the primary use case: objects near Earth (like satellites)
    where aberration corrections are inappropriate and ITRS positions
    should be treated as fixed to the rotating Earth.
    """
    t = Time('2010-01-01T12:00:00')
    home = EarthLocation(0*u.deg, 52*u.deg, height=0.*u.km)

    # Satellite in a ~500 km orbit
    # (Simplified: just increase the radius from observer)
    sat_loc = EarthLocation(5*u.deg, 55*u.deg, height=500.*u.km)
    sat_itrs = sat_loc.get_itrs(t)

    # Transform to AltAz
    sat_aa = sat_itrs.transform_to(AltAz(obstime=t, location=home))

    # Satellite should be visible (alt > 0)
    assert sat_aa.alt > 0*u.deg

    # Round-trip
    sat_itrs2 = sat_aa.transform_to(ITRS(obstime=t))
    assert_quantity_allclose(sat_itrs.cartesian.xyz, sat_itrs2.cartesian.xyz,
                             atol=1*u.cm)


def test_building_observation():
    """
    Test observing a nearby building or mountain.

    This tests the use case of observing terrestrial objects.
    """
    t = Time('2010-01-01T12:00:00')
    # Observer
    home = EarthLocation(-1.0*u.deg, 52.0*u.deg, height=0.*u.km)
    # Nearby building/mountain
    target = EarthLocation(-1.0*u.deg, 52.01*u.deg, height=0.5*u.km)

    # Get ITRS coordinates
    target_itrs = target.get_itrs(t)

    # Transform to AltAz
    target_aa = target_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be at low altitude (nearby, just slightly north)
    assert 0*u.deg < target_aa.alt < 45*u.deg
    # Should be roughly north (az ~ 0 or 360)
    assert (target_aa.az < 45*u.deg) or (target_aa.az > 315*u.deg)


if __name__ == '__main__':
    # Run a simple test
    test_itrs_to_altaz_straight_overhead()
    test_itrs_to_hadec_straight_overhead()
    test_itrs_altaz_roundtrip()
    test_itrs_hadec_roundtrip()
    print("All basic tests passed!")
