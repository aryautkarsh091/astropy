# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS<->Observed (AltAz, HADec) transformations.
"""

import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation
)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS coordinates transforms
    correctly to AltAz coordinates with Alt=90 degrees.

    This is a key test case that validates the direct ITRS->AltAz approach
    for nearby objects like satellites.
    """
    # Define observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.km)
    t = Time('J2010')

    # Create a point 10 km directly above the observer in ITRS
    # This should appear at Alt=90 deg (straight overhead)
    observer_itrs = home.get_itrs(t)

    # Get the unit vector pointing up (in ITRS, this is radial from Earth center)
    up_direction = observer_itrs.cartesian.xyz / np.linalg.norm(observer_itrs.cartesian.xyz)

    # Create a point 10 km above observer
    overhead_point = observer_itrs.cartesian + up_direction * 10 * u.km
    overhead_itrs = ITRS(overhead_point, obstime=t)

    # Transform to AltAz
    overhead_altaz = overhead_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be straight overhead (Alt=90 deg)
    # Azimuth is undefined at the zenith, so we don't test it
    assert_allclose(overhead_altaz.alt, 90*u.deg, atol=1*u.arcsec)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS coordinates transforms
    correctly to HADec coordinates with HA=0 and Dec=latitude.
    """
    # Define observer location
    home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0.*u.km)
    t = Time('J2010')

    # Create a point 10 km directly above the observer in ITRS
    observer_itrs = home.get_itrs(t)
    up_direction = observer_itrs.cartesian.xyz / np.linalg.norm(observer_itrs.cartesian.xyz)
    overhead_point = observer_itrs.cartesian + up_direction * 10 * u.km
    overhead_itrs = ITRS(overhead_point, obstime=t)

    # Transform to HADec
    overhead_hadec = overhead_itrs.transform_to(HADec(obstime=t, location=home))

    # Should be at HA=0 (on meridian) and Dec=latitude
    assert_allclose(overhead_hadec.ha, 0*u.hourangle, atol=1*u.arcsec)
    assert_allclose(overhead_hadec.dec, 52*u.deg, atol=1*u.arcsec)


def test_itrs_altaz_roundtrip():
    """
    Test round-tripping ITRS->AltAz->ITRS for various positions.
    """
    # Define observer location and time
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=200.*u.m)
    t = Time('J2015')

    # Create several ITRS test positions at different altitudes and distances
    observer_itrs = home.get_itrs(t)

    # Test points at various distances from observer
    distances = [1, 10, 100, 1000] * u.km
    azimuths = [0, 45, 90, 180, 270] * u.deg
    altitudes = [0, 30, 60, 89] * u.deg

    for dist in distances:
        for az in azimuths:
            for alt in altitudes:
                # Create AltAz coordinate
                altaz = AltAz(az=az, alt=alt, distance=dist,
                             obstime=t, location=home)

                # Transform to ITRS and back
                itrs = altaz.transform_to(ITRS(obstime=t))
                altaz_back = itrs.transform_to(AltAz(obstime=t, location=home))

                # Check round-trip accuracy
                assert_allclose(altaz.az, altaz_back.az, atol=1*u.arcsec)
                assert_allclose(altaz.alt, altaz_back.alt, atol=1*u.arcsec)
                assert_allclose(altaz.distance, altaz_back.distance, rtol=1e-6)


def test_itrs_hadec_roundtrip():
    """
    Test round-tripping ITRS->HADec->ITRS for various positions.
    """
    # Define observer location and time
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=200.*u.m)
    t = Time('J2015')

    # Test points at various hour angles and declinations
    hour_angles = [-6, -3, 0, 3, 6] * u.hourangle
    declinations = [-30, 0, 30, 60] * u.deg
    distances = [1, 100, 1000] * u.km

    for ha in hour_angles:
        for dec in declinations:
            for dist in distances:
                # Create HADec coordinate
                hadec = HADec(ha=ha, dec=dec, distance=dist,
                             obstime=t, location=home)

                # Transform to ITRS and back
                itrs = hadec.transform_to(ITRS(obstime=t))
                hadec_back = itrs.transform_to(HADec(obstime=t, location=home))

                # Check round-trip accuracy
                assert_allclose(hadec.ha, hadec_back.ha, atol=1*u.arcsec)
                assert_allclose(hadec.dec, hadec_back.dec, atol=1*u.arcsec)
                assert_allclose(hadec.distance, hadec_back.distance, rtol=1e-6)


def test_altaz_altaz_different_locations():
    """
    Test AltAz->AltAz transformation with different observer locations.
    This goes through ITRS as an intermediate frame.
    """
    t = Time('J2020')
    loc1 = EarthLocation(lon=0*u.deg, lat=50*u.deg, height=0*u.m)
    loc2 = EarthLocation(lon=5*u.deg, lat=55*u.deg, height=100*u.m)

    # Create a satellite position in AltAz from location 1
    altaz1 = AltAz(az=180*u.deg, alt=45*u.deg, distance=500*u.km,
                   obstime=t, location=loc1)

    # Transform to AltAz at location 2
    altaz2 = altaz1.transform_to(AltAz(obstime=t, location=loc2))

    # The coordinates should be different (different observer)
    # Just check that the transformation doesn't error and produces sensible values
    assert 0*u.deg <= altaz2.az < 360*u.deg
    assert -90*u.deg <= altaz2.alt <= 90*u.deg
    assert altaz2.distance > 0*u.km

    # Should be able to round-trip back
    altaz1_back = altaz2.transform_to(AltAz(obstime=t, location=loc1))
    assert_allclose(altaz1.az, altaz1_back.az, atol=1*u.arcsec)
    assert_allclose(altaz1.alt, altaz1_back.alt, atol=1*u.arcsec)
    assert_allclose(altaz1.distance, altaz1_back.distance, rtol=1e-6)


def test_hadec_hadec_different_locations():
    """
    Test HADec->HADec transformation with different observer locations.
    This goes through ITRS as an intermediate frame.
    """
    t = Time('J2020')
    loc1 = EarthLocation(lon=0*u.deg, lat=50*u.deg, height=0*u.m)
    loc2 = EarthLocation(lon=5*u.deg, lat=55*u.deg, height=100*u.m)

    # Create a position in HADec from location 1
    hadec1 = HADec(ha=2*u.hourangle, dec=45*u.deg, distance=500*u.km,
                   obstime=t, location=loc1)

    # Transform to HADec at location 2
    hadec2 = hadec1.transform_to(HADec(obstime=t, location=loc2))

    # The coordinates should be different (different observer)
    assert -180*u.deg <= hadec2.ha < 180*u.deg
    assert -90*u.deg <= hadec2.dec <= 90*u.deg
    assert hadec2.distance > 0*u.km

    # Should be able to round-trip back
    hadec1_back = hadec2.transform_to(HADec(obstime=t, location=loc1))
    assert_allclose(hadec1.ha, hadec1_back.ha, atol=1*u.arcsec)
    assert_allclose(hadec1.dec, hadec1_back.dec, atol=1*u.arcsec)
    assert_allclose(hadec1.distance, hadec1_back.distance, rtol=1e-6)


def test_itrs_time_invariance():
    """
    Test that ITRS positions are treated as time-invariant in the transformation.

    When transforming ITRS->AltAz, the ITRS position should be treated as fixed
    on the Earth's surface, not moving relative to the SSB.
    """
    # Define a location
    home = EarthLocation(lon=0*u.deg, lat=51.5*u.deg, height=0*u.m)

    # Create an ITRS position (e.g., a building) at time t1
    t1 = Time('2020-01-01T00:00:00')
    building_location = EarthLocation(lon=0.1*u.deg, lat=51.6*u.deg, height=0*u.m)
    building_itrs = building_location.get_itrs(t1)

    # Transform to AltAz at time t1
    building_altaz_t1 = building_itrs.transform_to(AltAz(obstime=t1, location=home))

    # Transform to AltAz at a much later time t2
    # The ITRS position should be treated as time-invariant
    t2 = Time('2020-01-01T12:00:00')  # 12 hours later
    building_altaz_t2 = building_itrs.transform_to(AltAz(obstime=t2, location=home))

    # Due to Earth's rotation, the azimuth/altitude should change significantly
    # over 12 hours, but the distance should remain essentially the same
    # (within mm due to numerical precision)
    assert_allclose(building_altaz_t1.distance, building_altaz_t2.distance,
                   rtol=1e-9, atol=1*u.mm)

    # The alt/az should be different due to Earth rotation
    # Over 12 hours, expect significant change
    assert not np.allclose(building_altaz_t1.az.deg, building_altaz_t2.az.deg,
                          rtol=0, atol=1*u.deg)


def test_itrs_observed_with_cartesian():
    """
    Test ITRS<->Observed transformations with Cartesian representations.
    """
    home = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=200.*u.m)
    t = Time('J2015')

    # Create an ITRS coordinate with Cartesian representation
    x, y, z = 4000*u.km, 3000*u.km, 4500*u.km
    itrs_cart = ITRS(CartesianRepresentation(x, y, z), obstime=t)

    # Transform to AltAz
    altaz = itrs_cart.transform_to(AltAz(obstime=t, location=home))

    # Transform back to ITRS
    itrs_back = altaz.transform_to(ITRS(obstime=t))

    # Check round-trip accuracy
    assert_allclose(itrs_cart.cartesian.x, itrs_back.cartesian.x, rtol=1e-6)
    assert_allclose(itrs_cart.cartesian.y, itrs_back.cartesian.y, rtol=1e-6)
    assert_allclose(itrs_cart.cartesian.z, itrs_back.cartesian.z, rtol=1e-6)


def test_nearby_satellite():
    """
    Test transformation of a nearby satellite position, which is a key use case
    for this direct ITRS<->Observed transformation approach.
    """
    # Observer location (e.g., ground station)
    ground_station = EarthLocation(lon=-104*u.deg, lat=40*u.deg, height=1650*u.m)
    t = Time('2020-01-01T12:00:00')

    # Satellite in low Earth orbit (LEO) - approximately 400 km altitude
    # Place it roughly overhead for this test
    station_itrs = ground_station.get_itrs(t)
    up_direction = station_itrs.cartesian.xyz / np.linalg.norm(station_itrs.cartesian.xyz)

    # Satellite at 400 km altitude, slightly off vertical (30 deg from zenith)
    satellite_distance = 400 * u.km
    # Use spherical coordinates to offset from zenith
    zenith_angle = 30 * u.deg
    azimuth = 45 * u.deg

    # Convert to AltAz first, then to ITRS
    satellite_altaz = AltAz(az=azimuth, alt=90*u.deg - zenith_angle,
                           distance=satellite_distance,
                           obstime=t, location=ground_station)
    satellite_itrs = satellite_altaz.transform_to(ITRS(obstime=t))

    # Transform back to AltAz
    satellite_altaz_back = satellite_itrs.transform_to(
        AltAz(obstime=t, location=ground_station))

    # Check round-trip accuracy
    assert_allclose(satellite_altaz.az, satellite_altaz_back.az, atol=1*u.arcsec)
    assert_allclose(satellite_altaz.alt, satellite_altaz_back.alt, atol=1*u.arcsec)
    assert_allclose(satellite_altaz.distance, satellite_altaz_back.distance,
                   rtol=1e-6, atol=1*u.m)
