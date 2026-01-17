# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for direct ITRS to/from Observed coordinate transformations.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec,
    CartesianRepresentation, SphericalRepresentation
)


def test_itrs_to_altaz_straight_up():
    """
    Test ITRS to AltAz for an object directly overhead.

    This is a simple case where an object at the same lat/lon as the observer
    but at a higher elevation should appear at alt=90 degrees.
    """
    # Observer location
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)

    # Object directly overhead, 10 km above observer
    # Same lat/lon, but 10 km higher
    obj = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)

    # Time (arbitrary)
    t = Time('J2010')

    # Convert object to ITRS
    itrs_obj = obj.get_itrs(t)

    # Transform to AltAz at the observer location
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

    # Should be directly overhead (alt=90 degrees)
    # Azimuth is undefined for alt=90, so we only check altitude
    assert_allclose(aa.alt, 90*u.deg, atol=0.1*u.arcsec)


def test_itrs_to_hadec_straight_up():
    """
    Test ITRS to HADec for an object directly overhead.

    An object directly overhead should have ha=0 and dec=latitude.
    """
    # Observer location
    lat = 52*u.deg
    lon = -1*u.deg
    home = EarthLocation(lat=lat, lon=lon, height=0*u.m)

    # Object directly overhead, 10 km above observer
    obj = EarthLocation(lat=lat, lon=lon, height=10*u.km)

    # Time (arbitrary)
    t = Time('J2010')

    # Convert object to ITRS
    itrs_obj = obj.get_itrs(t)

    # Transform to HADec at the observer location
    hd = itrs_obj.transform_to(HADec(obstime=t, location=home))

    # Should have ha=0 and dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=0.1*u.arcsec)
    assert_allclose(hd.dec, lat, atol=0.1*u.arcsec)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS roundtrips correctly.
    """
    # Observer location
    home = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=100*u.m)

    # Create an ITRS coordinate (satellite position, for example)
    # Use a position that's a few hundred km from Earth's center
    # in a direction that's not special
    itrs_cart = CartesianRepresentation(
        x=3000*u.km, y=4000*u.km, z=5000*u.km
    )
    t = Time('2020-01-01 12:00:00')
    itrs_orig = ITRS(itrs_cart, obstime=t)

    # Transform to AltAz
    aa = itrs_orig.transform_to(AltAz(obstime=t, location=home))

    # Transform back to ITRS
    itrs_back = aa.transform_to(ITRS(obstime=t))

    # Should match the original
    assert_allclose(itrs_orig.cartesian.xyz, itrs_back.cartesian.xyz,
                    rtol=1e-10, atol=1e-10*u.km)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS roundtrips correctly.
    """
    # Observer location
    home = EarthLocation(lat=-20*u.deg, lon=120*u.deg, height=50*u.m)

    # Create an ITRS coordinate
    itrs_cart = CartesianRepresentation(
        x=2000*u.km, y=3000*u.km, z=-1000*u.km
    )
    t = Time('2021-06-15 18:30:00')
    itrs_orig = ITRS(itrs_cart, obstime=t)

    # Transform to HADec
    hd = itrs_orig.transform_to(HADec(obstime=t, location=home))

    # Transform back to ITRS
    itrs_back = hd.transform_to(ITRS(obstime=t))

    # Should match the original
    assert_allclose(itrs_orig.cartesian.xyz, itrs_back.cartesian.xyz,
                    rtol=1e-10, atol=1e-10*u.km)


def test_itrs_time_invariance():
    """
    Test that ITRS positions are treated as time-invariant in these transforms.

    The key feature of this transformation is that changing the obstime in the
    target frame doesn't try to transform the ITRS coordinate to a different
    time, which would incorrectly reference it to the SSB.

    For an Earth-fixed ITRS coordinate, transforming to AltAz at different
    times should give the same result (since ITRS is Earth-fixed and the
    transformation doesn't attempt to account for Earth's motion through space).
    """
    # Observer location
    home = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=0*u.m)

    # Create an ITRS coordinate - use the observer's location for simplicity
    itrs_obj = home.get_itrs(Time('J2010'))

    # Transform to AltAz at two different times
    # Since ITRS is Earth-fixed, and we're not accounting for the motion
    # of the Earth in space, the same ITRS position should give similar
    # results regardless of the target obstime
    t1 = Time('J2010')
    t2 = Time('J2011')  # 1 year later

    aa_t1 = itrs_obj.transform_to(AltAz(obstime=t1, location=home))
    aa_t2 = itrs_obj.transform_to(AltAz(obstime=t2, location=home))

    # The altitude should be the same (or very close) since the ITRS position
    # is Earth-fixed and the transformation doesn't account for Earth's motion
    # This is the correct behavior for satellite tracking
    # (Small differences may occur due to numerical precision)
    assert_allclose(aa_t1.alt, aa_t2.alt, atol=0.1*u.arcsec)
    assert_allclose(aa_t1.az, aa_t2.az, atol=0.1*u.arcsec)


def test_itrs_observed_matrix_shapes():
    """
    Test that the transformation matrices have the correct shape.
    """
    from astropy.coordinates.builtin_frames.itrs_observed_transforms import (
        itrs_to_observed_mat
    )

    home = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=0*u.m)
    t = Time('2020-01-01')

    # Test AltAz
    aa_frame = AltAz(obstime=t, location=home)
    mat_aa = itrs_to_observed_mat(aa_frame)
    assert mat_aa.shape == (3, 3)

    # Test HADec
    hd_frame = HADec(obstime=t, location=home)
    mat_hd = itrs_to_observed_mat(hd_frame)
    assert mat_hd.shape == (3, 3)


def test_altaz_on_horizon():
    """
    Test conversion for an object on the horizon.
    """
    # Observer location
    home = EarthLocation(lat=0*u.deg, lon=0*u.deg, height=0*u.m)

    # Create an ITRS position that should be on the horizon
    # At the equator, looking east (90 deg azimuth)
    # A point on the horizon in the east direction
    # Distance from center of Earth is approximately Earth's radius
    R_earth = 6378.137 * u.km  # WGS84 equatorial radius

    # Position on horizon to the east
    # At equator, lon=0, an object at lon=0.1 deg on the surface
    # would be to the east
    obj_east = EarthLocation(lat=0*u.deg, lon=0.1*u.deg, height=0*u.m)

    t = Time('2020-01-01 00:00:00')
    itrs_obj = obj_east.get_itrs(t)

    # Transform to AltAz
    aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

    # Should have alt close to 0 (on horizon)
    assert_allclose(aa.alt, 0*u.deg, atol=1*u.deg)


def test_direct_transform_consistency():
    """
    Test that the direct ITRS->AltAz transform is internally consistent.

    This test verifies basic geometric relationships without comparing to
    the CIRS path (which is fundamentally different due to aberration).
    """
    # Observer location
    home = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)
    t = Time('J2010')

    # Create ITRS coordinates for several positions around the observer
    positions = []
    for az_val in [0, 90, 180, 270]:
        for alt_val in [30, 60]:
            # Create a position at a given az/alt from the observer
            aa_test = AltAz(az=az_val*u.deg, alt=alt_val*u.deg,
                          distance=1000*u.km, obstime=t, location=home)
            # Convert to ITRS and back
            itrs_test = aa_test.transform_to(ITRS(obstime=t))
            aa_back = itrs_test.transform_to(AltAz(obstime=t, location=home))

            # Should roundtrip accurately
            assert_allclose(aa_test.az, aa_back.az, atol=1*u.arcsec)
            assert_allclose(aa_test.alt, aa_back.alt, atol=1*u.arcsec)
            assert_allclose(aa_test.distance, aa_back.distance, rtol=1e-10)


def test_nearby_satellite():
    """
    Test transformation for a satellite position, which is the main use case.
    """
    # Observer location (example: tracking station)
    station = EarthLocation(lat=28.5*u.deg, lon=-80.6*u.deg, height=0*u.m)

    # Satellite in low Earth orbit
    # Position in ITRS (example values)
    sat_itrs = ITRS(
        x=5000*u.km,
        y=3000*u.km,
        z=3000*u.km,
        obstime=Time('2020-01-01 00:00:00')
    )

    # Transform to AltAz to get viewing angles from the station
    aa = sat_itrs.transform_to(AltAz(obstime=sat_itrs.obstime, location=station))

    # Basic sanity checks
    assert aa.alt.deg >= -90 and aa.alt.deg <= 90
    assert aa.az.deg >= 0 and aa.az.deg <= 360
    assert aa.distance.to(u.km).value > 0

    # Verify roundtrip
    sat_itrs_back = aa.transform_to(ITRS(obstime=sat_itrs.obstime))
    assert_allclose(sat_itrs.cartesian.xyz, sat_itrs_back.cartesian.xyz,
                    rtol=1e-10, atol=1e-6*u.km)


def test_obstime_none_handling():
    """
    Test that transformations work when AltAz/HADec frames have obstime=None.

    When obstime is None (the default for AltAz/HADec), the transformation
    should adopt the ITRS obstime.
    """
    home = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=0*u.m)

    # ITRS coordinate with a specific time
    t = Time('2020-06-15 12:00:00')
    itrs_obj = ITRS(
        x=5000*u.km, y=4000*u.km, z=4000*u.km,
        obstime=t
    )

    # Transform to AltAz with obstime=None (default)
    aa = itrs_obj.transform_to(AltAz(location=home))  # obstime defaults to None

    # Should work without error
    assert aa.alt.unit == u.deg
    assert aa.az.unit == u.deg

    # Roundtrip should also work
    itrs_back = aa.transform_to(ITRS(obstime=t))
    assert_allclose(itrs_obj.cartesian.xyz, itrs_back.cartesian.xyz,
                    rtol=1e-10, atol=1e-6*u.km)
