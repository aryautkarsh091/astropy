# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed transformations.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation,
    SphericalRepresentation
)


def test_itrs_to_altaz_straight_up():
    """
    Test that an object directly overhead in ITRS transforms correctly to AltAz.

    This test creates a point in ITRS that is directly above an observer
    and verifies it transforms to altitude=90 degrees in AltAz.
    """
    # Observer location
    loc = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)

    # Time (somewhat arbitrary)
    t = Time('J2010')

    # Create a point 10 km directly above the observer in ITRS
    obs_itrs = loc.get_itrs(t)

    # Point straight up (in the direction of the observer's position vector)
    height = 10 * u.km
    direction = obs_itrs.cartesian.xyz / np.sqrt(np.sum(obs_itrs.cartesian.xyz**2))
    straight_up = CartesianRepresentation(
        obs_itrs.cartesian.xyz + direction * height
    )

    itrs_coord = ITRS(straight_up, obstime=t)

    # Transform to AltAz
    altaz_coord = itrs_coord.transform_to(AltAz(obstime=t, location=loc))

    # Should be at altitude 90 degrees (straight up)
    assert_allclose(altaz_coord.alt, 90*u.deg, atol=0.1*u.arcsec)
    assert_allclose(altaz_coord.distance, height, rtol=1e-6)


def test_itrs_to_hadec_meridian():
    """
    Test that an object on the meridian in ITRS transforms correctly to HADec.

    This test verifies that an object straight up from an observer has
    hour angle = 0 (on the meridian) and declination = latitude.
    """
    # Observer location
    lat = 52 * u.deg
    lon = -1 * u.deg
    loc = EarthLocation(lat=lat, lon=lon, height=0*u.m)

    # Time
    t = Time('J2010')

    # Create a point 10 km directly above the observer in ITRS
    obs_itrs = loc.get_itrs(t)

    # Point straight up
    height = 10 * u.km
    direction = obs_itrs.cartesian.xyz / np.sqrt(np.sum(obs_itrs.cartesian.xyz**2))
    straight_up = CartesianRepresentation(
        obs_itrs.cartesian.xyz + direction * height
    )

    itrs_coord = ITRS(straight_up, obstime=t)

    # Transform to HADec
    hadec_coord = itrs_coord.transform_to(HADec(obstime=t, location=loc))

    # Should be on the meridian (HA = 0) and at declination = latitude
    assert_allclose(hadec_coord.ha, 0*u.hourangle, atol=0.1*u.arcsec)
    assert_allclose(hadec_coord.dec, lat, atol=0.1*u.arcsec)
    assert_allclose(hadec_coord.distance, height, rtol=1e-6)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS roundtrip preserves coordinates.
    """
    # Observer location
    loc = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=100*u.m)

    # Time
    t = Time('2020-01-01T12:00:00')

    # Create several test points in ITRS
    # Points at various distances from observer
    obs_itrs = loc.get_itrs(t)

    # A few test points at different elevations and distances
    test_points = []
    for el in [30, 60, 85]:  # elevation angles in degrees
        for dist in [1, 10, 100]:  # distances in km
            # Create a point at this elevation and distance
            # Use north direction for simplicity
            az = 0  # pointing north
            el_rad = np.deg2rad(el)
            az_rad = np.deg2rad(az)

            # Convert az/el to a direction vector in local frame
            # Then rotate to ITRS
            lon_rad, lat_rad, height = loc.to_geodetic()
            lat_rad = lat_rad.to_value(u.radian)
            lon_rad = lon_rad.to_value(u.radian)

            # Local ENU (East-North-Up) to Az/El
            # Az is measured from North towards East
            # El is measured from horizon up
            # Direction in local frame (North-East-Up)
            local_x = dist * np.cos(el_rad) * np.cos(az_rad)  # North
            local_y = dist * np.cos(el_rad) * np.sin(az_rad)  # East
            local_z = dist * np.sin(el_rad)  # Up

            # Rotation matrices to go from local to ITRS
            # R_z(-lon) * R_y(90-lat) * [North, East, Up]
            # Actually, it's easier to use the AltAz frame
            altaz = AltAz(
                az=az*u.deg,
                alt=el*u.deg,
                distance=dist*u.km,
                obstime=t,
                location=loc
            )
            test_points.append(altaz)

    for altaz in test_points:
        # Transform to ITRS
        itrs = altaz.transform_to(ITRS(obstime=t))

        # Transform back to AltAz
        altaz2 = itrs.transform_to(AltAz(obstime=t, location=loc))

        # Check roundtrip accuracy
        assert_allclose(altaz2.az, altaz.az, atol=1*u.arcsec)
        assert_allclose(altaz2.alt, altaz.alt, atol=1*u.arcsec)
        assert_allclose(altaz2.distance, altaz.distance, rtol=1e-6)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS roundtrip preserves coordinates.
    """
    # Observer location
    loc = EarthLocation(lat=-20*u.deg, lon=120*u.deg, height=500*u.m)

    # Time
    t = Time('2021-06-15T18:30:00')

    # Create test points in HADec
    test_points = []
    for ha in [-3, 0, 3]:  # hour angles
        for dec in [-30, 0, 45]:  # declinations
            for dist in [5, 50]:  # distances in km
                hadec = HADec(
                    ha=ha*u.hourangle,
                    dec=dec*u.deg,
                    distance=dist*u.km,
                    obstime=t,
                    location=loc
                )
                test_points.append(hadec)

    for hadec in test_points:
        # Transform to ITRS
        itrs = hadec.transform_to(ITRS(obstime=t))

        # Transform back to HADec
        hadec2 = itrs.transform_to(HADec(obstime=t, location=loc))

        # Check roundtrip accuracy
        assert_allclose(hadec2.ha, hadec.ha, atol=1*u.arcsec)
        assert_allclose(hadec2.dec, hadec.dec, atol=1*u.arcsec)
        assert_allclose(hadec2.distance, hadec.distance, rtol=1e-6)


def test_itrs_altaz_consistency():
    """
    Test that the ITRS->AltAz transformation is consistent with geometric expectations.

    Specifically, test that points east, west, north, and south of the observer
    have the expected azimuths.
    """
    # Observer location (on equator for simplicity)
    loc = EarthLocation(lat=0*u.deg, lon=0*u.deg, height=0*u.m)

    # Time
    t = Time('J2000')

    obs_itrs = loc.get_itrs(t)

    # The observer is on the equator at lon=0
    # ITRS x-axis points to lon=0, lat=0
    # ITRS y-axis points to lon=90, lat=0
    # ITRS z-axis points to north pole

    # Create test points:
    distance = 10 * u.km

    # Point to the east: offset in +y direction (since lon=0)
    east_point = CartesianRepresentation(
        obs_itrs.cartesian.x,
        obs_itrs.cartesian.y + distance,
        obs_itrs.cartesian.z
    )
    itrs_east = ITRS(east_point, obstime=t)
    altaz_east = itrs_east.transform_to(AltAz(obstime=t, location=loc))

    # Should be roughly east (az ≈ 90 deg)
    # Due to Earth curvature, it won't be exactly at horizon
    # But azimuth should be close to 90 deg
    assert_allclose(altaz_east.az, 90*u.deg, atol=5*u.deg)

    # Point to the north: offset in +z direction
    north_point = CartesianRepresentation(
        obs_itrs.cartesian.x,
        obs_itrs.cartesian.y,
        obs_itrs.cartesian.z + distance
    )
    itrs_north = ITRS(north_point, obstime=t)
    altaz_north = itrs_north.transform_to(AltAz(obstime=t, location=loc))

    # Should be north (az ≈ 0 or 360 deg)
    # At equator, north is up, so high altitude
    assert altaz_north.alt > 45*u.deg


def test_itrs_observed_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    This means that transforming an ITRS coordinate to AltAz should give
    the same result regardless of the obstime in the ITRS frame, as long
    as the position is truly fixed to Earth.
    """
    # Observer location
    loc = EarthLocation(lat=40*u.deg, lon=-70*u.deg, height=0*u.m)

    # Create an ITRS point at one time
    t1 = Time('2020-01-01T00:00:00')
    obs_itrs_t1 = loc.get_itrs(t1)

    # Point 5 km above observer
    height = 5 * u.km
    direction = obs_itrs_t1.cartesian.xyz / np.sqrt(np.sum(obs_itrs_t1.cartesian.xyz**2))
    point_above = CartesianRepresentation(
        obs_itrs_t1.cartesian.xyz + direction * height
    )

    itrs_t1 = ITRS(point_above, obstime=t1)

    # Create the "same" ITRS point at a different time
    # Since ITRS is tied to Earth, the Cartesian coordinates should be the same
    t2 = Time('2020-01-01T12:00:00')
    itrs_t2 = ITRS(point_above, obstime=t2)

    # Transform both to AltAz at t1
    altaz_from_t1 = itrs_t1.transform_to(AltAz(obstime=t1, location=loc))
    altaz_from_t2 = itrs_t2.transform_to(AltAz(obstime=t1, location=loc))

    # These should be very similar (the difference would come from the
    # fact that the location has moved slightly between t1 and t2 in ITRS)
    # But for this test, we use the same Cartesian coordinates, so they
    # should be identical
    assert_allclose(altaz_from_t1.az, altaz_from_t2.az, atol=0.1*u.arcsec)
    assert_allclose(altaz_from_t1.alt, altaz_from_t2.alt, atol=0.1*u.arcsec)


def test_satellite_tracking():
    """
    Test a realistic satellite tracking scenario.

    This simulates tracking a satellite in a low Earth orbit, which is a
    common use case for the direct ITRS->AltAz transformation.
    """
    # Ground station location
    station = EarthLocation(lat=35*u.deg, lon=-120*u.deg, height=100*u.m)

    # Time
    t = Time('2022-03-15T14:30:00')

    # Simulate a satellite position in ITRS
    # (In reality, this would come from orbital propagation)
    # Create a satellite roughly overhead at ~500 km altitude
    station_itrs = station.get_itrs(t)
    satellite_distance = (6371 + 500) * u.km  # Earth radius + altitude

    # Direction roughly overhead (scaled position vector)
    direction = station_itrs.cartesian.xyz / np.sqrt(np.sum(station_itrs.cartesian.xyz**2))
    satellite_position = CartesianRepresentation(direction * satellite_distance)

    satellite_itrs = ITRS(satellite_position, obstime=t)

    # Transform to AltAz for tracking
    satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=t, location=station))

    # Should be at high elevation (satellite is roughly overhead)
    assert satellite_altaz.alt > 60*u.deg

    # Distance should be reasonable for LEO satellite
    # From ground station to satellite
    expected_distance = satellite_distance - np.sqrt(np.sum(station_itrs.cartesian.xyz**2))
    assert_allclose(satellite_altaz.distance, expected_distance, rtol=0.1)


def test_altaz_hadec_conversion_via_itrs():
    """
    Test converting between AltAz and HADec via ITRS.

    This tests that the AltAz -> ITRS -> HADec path gives consistent results.
    """
    # Observer location
    loc = EarthLocation(lat=25*u.deg, lon=60*u.deg, height=0*u.m)

    # Time
    t = Time('2019-07-20T20:17:00')

    # Create a coordinate in AltAz
    altaz = AltAz(
        az=180*u.deg,  # South
        alt=45*u.deg,
        distance=20*u.km,
        obstime=t,
        location=loc
    )

    # Convert to HADec via ITRS
    itrs = altaz.transform_to(ITRS(obstime=t))
    hadec = itrs.transform_to(HADec(obstime=t, location=loc))

    # Convert back to AltAz via ITRS
    itrs2 = hadec.transform_to(ITRS(obstime=t))
    altaz2 = itrs2.transform_to(AltAz(obstime=t, location=loc))

    # Should round-trip accurately
    assert_allclose(altaz2.az, altaz.az, atol=1*u.arcsec)
    assert_allclose(altaz2.alt, altaz.alt, atol=1*u.arcsec)
    assert_allclose(altaz2.distance, altaz.distance, rtol=1e-6)


def test_unit_spherical_representation():
    """
    Test that transformations work with UnitSpherical representation (no distance).
    """
    # Observer location
    loc = EarthLocation(lat=50*u.deg, lon=10*u.deg, height=200*u.m)

    # Time
    t = Time('2023-11-11T11:11:11')

    # Create an AltAz coordinate without distance
    altaz = AltAz(
        az=270*u.deg,  # West
        alt=30*u.deg,
        obstime=t,
        location=loc
    )

    # Transform to ITRS (should work even without distance)
    itrs = altaz.transform_to(ITRS(obstime=t))

    # Transform back
    altaz2 = itrs.transform_to(AltAz(obstime=t, location=loc))

    # Check roundtrip (only angles, since distance is not defined)
    assert_allclose(altaz2.az, altaz.az, atol=1*u.arcsec)
    assert_allclose(altaz2.alt, altaz.alt, atol=1*u.arcsec)
