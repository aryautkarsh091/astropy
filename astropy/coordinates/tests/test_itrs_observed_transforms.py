# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for ITRS<->Observed (AltAz, HADec) transformations.

These tests verify the direct ITRS to observed transformations that stay
within the ITRS frame and treat ITRS positions as time-invariant.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS,
    CartesianRepresentation, SphericalRepresentation
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS transforms correctly to AltAz.

    This is the key test case mentioned in the issue - an object that is
    straight overhead should have alt=90 degrees.
    """
    t = Time('J2010')
    # Object 10 km above observer
    obj_location = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    observer_location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS position of object
    obj_itrs = obj_location.get_itrs(t)

    # Transform to AltAz frame centered at observer
    altaz_frame = AltAz(location=observer_location, obstime=t)
    obj_altaz = obj_itrs.transform_to(altaz_frame)

    # Should be straight overhead (alt = 90 deg)
    assert_quantity_allclose(obj_altaz.alt, 90*u.deg, atol=1*u.marcsec)
    # Distance should be 10 km
    assert_quantity_allclose(obj_altaz.distance, 10*u.km, rtol=1e-10)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS transforms correctly to HADec.

    This verifies that hour angle is 0 and declination equals latitude.
    """
    t = Time('J2010')
    # Object 10 km above observer
    obj_location = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    observer_location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get ITRS position of object
    obj_itrs = obj_location.get_itrs(t)

    # Transform to HADec frame centered at observer
    hadec_frame = HADec(location=observer_location, obstime=t)
    obj_hadec = obj_itrs.transform_to(hadec_frame)

    # Should have HA = 0 and Dec = latitude
    assert_quantity_allclose(obj_hadec.ha, 0*u.hourangle, atol=1*u.marcsec)
    assert_quantity_allclose(obj_hadec.dec, 52*u.deg, atol=1*u.marcsec)
    # Distance should be 10 km
    assert_quantity_allclose(obj_hadec.distance, 10*u.km, rtol=1e-10)


def test_itrs_to_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS round-trips correctly.
    """
    t = Time('J2015')
    observer = EarthLocation(-70*u.deg, -30*u.deg, height=2000*u.m)

    # Create an ITRS coordinate (a satellite 500 km up)
    sat_location = EarthLocation(-70*u.deg, -30*u.deg, height=502*u.km)
    itrs_original = sat_location.get_itrs(t)

    # Transform to AltAz and back
    altaz_frame = AltAz(location=observer, obstime=t)
    itrs_roundtrip = itrs_original.transform_to(altaz_frame).transform_to(itrs_original)

    # Should get back the same position
    assert_quantity_allclose(itrs_original.cartesian.xyz,
                            itrs_roundtrip.cartesian.xyz,
                            atol=1*u.mm)


def test_itrs_to_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS round-trips correctly.
    """
    t = Time('J2015')
    observer = EarthLocation(-70*u.deg, -30*u.deg, height=2000*u.m)

    # Create an ITRS coordinate (a satellite 500 km up)
    sat_location = EarthLocation(-70*u.deg, -30*u.deg, height=502*u.km)
    itrs_original = sat_location.get_itrs(t)

    # Transform to HADec and back
    hadec_frame = HADec(location=observer, obstime=t)
    itrs_roundtrip = itrs_original.transform_to(hadec_frame).transform_to(itrs_original)

    # Should get back the same position
    assert_quantity_allclose(itrs_original.cartesian.xyz,
                            itrs_roundtrip.cartesian.xyz,
                            atol=1*u.mm)


def test_itrs_to_altaz_different_locations():
    """
    Test that the same ITRS position gives different AltAz for different observers.
    """
    t = Time('J2020')
    # Satellite position in ITRS
    sat_location = EarthLocation(0*u.deg, 0*u.deg, height=400*u.km)
    sat_itrs = sat_location.get_itrs(t)

    # Two different observer locations
    observer1 = EarthLocation(0*u.deg, 0*u.deg, height=0*u.m)
    observer2 = EarthLocation(10*u.deg, 0*u.deg, height=0*u.m)

    altaz1 = sat_itrs.transform_to(AltAz(location=observer1, obstime=t))
    altaz2 = sat_itrs.transform_to(AltAz(location=observer2, obstime=t))

    # The alt/az should be different for different observer locations
    assert not np.allclose(altaz1.alt.value, altaz2.alt.value, rtol=1e-6)
    assert not np.allclose(altaz1.az.value, altaz2.az.value, rtol=1e-6)


def test_itrs_to_altaz_time_invariant():
    """
    Test that ITRS positions are treated as time-invariant.

    When transforming the same ITRS position to AltAz at different times,
    the topocentric position should only change due to Earth rotation.
    """
    # Two different times
    t1 = Time('J2020')
    t2 = Time('J2020.5')

    # Same ITRS position
    sat_location = EarthLocation(45*u.deg, 30*u.deg, height=500*u.km)
    sat_itrs = sat_location.get_itrs(t1)  # Note: using t1, but position is time-invariant

    observer = EarthLocation(45*u.deg, 30*u.deg, height=0*u.km)

    # Transform to AltAz at both times
    altaz1 = sat_itrs.transform_to(AltAz(location=observer, obstime=t1))
    altaz2 = sat_itrs.transform_to(AltAz(location=observer, obstime=t2))

    # Since the observer and object are at the same lon/lat but different heights,
    # and ITRS is treated as time-invariant, both should show the object overhead
    assert_quantity_allclose(altaz1.alt, 90*u.deg, atol=1*u.marcsec)
    assert_quantity_allclose(altaz2.alt, 90*u.deg, atol=1*u.marcsec)


def test_itrs_to_altaz_cartesian():
    """
    Test ITRS to AltAz transformation with Cartesian representation.
    """
    t = Time('J2015')
    observer = EarthLocation(0*u.deg, 45*u.deg, height=0*u.m)

    # Create ITRS coordinate with explicit Cartesian representation
    # Place it 100 km directly above observer
    obs_itrs = observer.get_itrs(t)
    offset = CartesianRepresentation(0*u.km, 0*u.km, 100*u.km)
    sat_cart = obs_itrs.cartesian + offset
    sat_itrs = ITRS(sat_cart, obstime=t)

    # Transform to AltAz
    altaz = sat_itrs.transform_to(AltAz(location=observer, obstime=t))

    # Should be straight up
    assert_quantity_allclose(altaz.alt, 90*u.deg, atol=1*u.arcsec)
    assert_quantity_allclose(altaz.distance, 100*u.km, rtol=1e-6)


def test_altaz_to_itrs_on_horizon():
    """
    Test AltAz to ITRS transformation for an object on the horizon.
    """
    t = Time('J2015')
    observer = EarthLocation(10*u.deg, 50*u.deg, height=0*u.m)

    # Object on horizon at azimuth 90 degrees (due East), 10 km away
    altaz = AltAz(az=90*u.deg, alt=0*u.deg, distance=10*u.km,
                  location=observer, obstime=t)

    # Transform to ITRS
    itrs = altaz.transform_to(ITRS(obstime=t))

    # The z-component should be approximately at Earth's surface
    # (allowing for Earth's ellipsoidal shape)
    obs_itrs = observer.get_itrs(t)

    # Check that it round-trips
    altaz_roundtrip = itrs.transform_to(altaz)
    assert_quantity_allclose(altaz.az, altaz_roundtrip.az, atol=1*u.marcsec)
    assert_quantity_allclose(altaz.alt, altaz_roundtrip.alt, atol=1*u.marcsec)
    assert_quantity_allclose(altaz.distance, altaz_roundtrip.distance, rtol=1e-10)


def test_hadec_to_itrs_at_meridian():
    """
    Test HADec to ITRS transformation for an object at the meridian.
    """
    t = Time('J2015')
    observer = EarthLocation(10*u.deg, 50*u.deg, height=0*u.m)

    # Object at meridian (HA=0), at observer's latitude, 10 km away
    hadec = HADec(ha=0*u.hourangle, dec=50*u.deg, distance=10*u.km,
                  location=observer, obstime=t)

    # Transform to ITRS and back
    itrs = hadec.transform_to(ITRS(obstime=t))
    hadec_roundtrip = itrs.transform_to(hadec)

    assert_quantity_allclose(hadec.ha, hadec_roundtrip.ha, atol=1*u.marcsec)
    assert_quantity_allclose(hadec.dec, hadec_roundtrip.dec, atol=1*u.marcsec)
    assert_quantity_allclose(hadec.distance, hadec_roundtrip.distance, rtol=1e-10)


def test_consistency_with_cirs_for_overhead_object():
    """
    Test that the new ITRS->AltAz transform gives similar results to CIRS->AltAz
    for an overhead object (where topocentric aberration is minimal).

    This tests the approach mentioned in test_straight_overhead() from the
    intermediate transformations tests.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Method 1: Direct ITRS->AltAz (new approach)
    obj_itrs = obj.get_itrs(t)
    aa_direct = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Method 2: Via topocentric CIRS (old approach)
    # An object that appears straight overhead - FOR A GEOCENTRIC OBSERVER.
    cirs_geo = obj.get_itrs(t).transform_to(CIRS(obstime=t))
    # now get the Geocentric CIRS position of observatory
    obsrepr = home.get_itrs(t).transform_to(CIRS(obstime=t)).cartesian
    # topocentric CIRS position of a straight overhead object
    cirs_repr = cirs_geo.cartesian - obsrepr
    # create a CIRS object that appears straight overhead for a TOPOCENTRIC OBSERVER
    topocentric_cirs_frame = CIRS(obstime=t, location=home)
    cirs_topo = topocentric_cirs_frame.realize_frame(cirs_repr)
    # Check AltAz
    aa_via_cirs = cirs_topo.transform_to(AltAz(obstime=t, location=home))

    # Both methods should give very similar results for this nearby object
    # (differences may exist due to aberration corrections in CIRS path)
    assert_quantity_allclose(aa_direct.alt, aa_via_cirs.alt, atol=1*u.arcsec)


def test_multiple_coordinates():
    """
    Test transformation with multiple coordinates at once (array handling).
    """
    t = Time('J2020')
    observer = EarthLocation(0*u.deg, 45*u.deg, height=0*u.m)

    # Create multiple ITRS positions
    n_points = 10
    lons = np.linspace(0, 10, n_points) * u.deg
    lats = np.linspace(40, 50, n_points) * u.deg
    heights = np.linspace(100, 1000, n_points) * u.km

    # Get ITRS positions for all points
    itrs_coords = []
    for lon, lat, height in zip(lons, lats, heights):
        loc = EarthLocation(lon, lat, height=height)
        itrs_coords.append(loc.get_itrs(t).cartesian)

    # Create single ITRS object with all positions
    all_cart = CartesianRepresentation(
        x=[c.x for c in itrs_coords],
        y=[c.y for c in itrs_coords],
        z=[c.z for c in itrs_coords]
    )
    itrs_multi = ITRS(all_cart, obstime=t)

    # Transform to AltAz
    altaz = itrs_multi.transform_to(AltAz(location=observer, obstime=t))

    # Check that we got array results
    assert len(altaz.alt) == n_points
    assert len(altaz.az) == n_points

    # Check round-trip
    itrs_roundtrip = altaz.transform_to(itrs_multi)
    assert_quantity_allclose(itrs_multi.cartesian.xyz,
                            itrs_roundtrip.cartesian.xyz,
                            atol=1*u.mm)
