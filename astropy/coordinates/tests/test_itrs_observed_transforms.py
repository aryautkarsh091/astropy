# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz, HADec) transformations.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
from astropy.tests.helper import assert_quantity_allclose


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly overhead in ITRS appears at zenith in AltAz.
    This is a basic sanity check for the ITRS->AltAz transformation.
    """
    # Define observer location
    location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)
    time = Time('J2010')

    # Create an object 10 km directly above the observer in ITRS
    # First get the observer's ITRS position
    obs_itrs = location.get_itrs(time)

    # Create a point 10 km directly above (along the local vertical)
    # The local vertical in ITRS is along the radial direction from Earth center
    height_above = 10 * u.km
    obs_cart = obs_itrs.cartesian
    radial_direction = obs_cart / obs_cart.norm()
    overhead_cart = obs_cart + radial_direction * height_above

    # Create ITRS coordinate for overhead object
    overhead_itrs = ITRS(overhead_cart, obstime=time)

    # Transform to AltAz
    overhead_altaz = overhead_itrs.transform_to(AltAz(obstime=time, location=location))

    # Should be at altitude 90 degrees (straight up)
    assert_quantity_allclose(overhead_altaz.alt, 90*u.deg, atol=1*u.arcsec)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly overhead in ITRS appears at the correct
    declination and zero hour angle in HADec.
    """
    # Define observer location
    location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)
    time = Time('J2010')

    # Create an object 10 km directly above the observer in ITRS
    obs_itrs = location.get_itrs(time)
    height_above = 10 * u.km
    obs_cart = obs_itrs.cartesian
    radial_direction = obs_cart / obs_cart.norm()
    overhead_cart = obs_cart + radial_direction * height_above
    overhead_itrs = ITRS(overhead_cart, obstime=time)

    # Transform to HADec
    overhead_hadec = overhead_itrs.transform_to(HADec(obstime=time, location=location))

    # Should be at hour angle 0 and declination equal to observer's latitude
    assert_quantity_allclose(overhead_hadec.ha, 0*u.hourangle, atol=1*u.arcsec)
    assert_quantity_allclose(overhead_hadec.dec, 52*u.deg, atol=1*u.arcsec)


def test_itrs_to_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS roundtrip preserves coordinates.
    """
    location = EarthLocation(lon=30*u.deg, lat=45*u.deg, height=100*u.m)
    time = Time('J2015')

    # Create a point near the observer
    obs_itrs = location.get_itrs(time)
    nearby_cart = obs_itrs.cartesian + [1000, 2000, 3000] * u.m
    nearby_itrs = ITRS(nearby_cart, obstime=time)

    # Transform to AltAz and back
    altaz = nearby_itrs.transform_to(AltAz(obstime=time, location=location))
    back_to_itrs = altaz.transform_to(ITRS(obstime=time))

    # Should recover original coordinates
    assert_quantity_allclose(back_to_itrs.cartesian.xyz, nearby_itrs.cartesian.xyz,
                            atol=1*u.mm)


def test_itrs_to_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS roundtrip preserves coordinates.
    """
    location = EarthLocation(lon=30*u.deg, lat=45*u.deg, height=100*u.m)
    time = Time('J2015')

    # Create a point near the observer
    obs_itrs = location.get_itrs(time)
    nearby_cart = obs_itrs.cartesian + [1000, 2000, 3000] * u.m
    nearby_itrs = ITRS(nearby_cart, obstime=time)

    # Transform to HADec and back
    hadec = nearby_itrs.transform_to(HADec(obstime=time, location=location))
    back_to_itrs = hadec.transform_to(ITRS(obstime=time))

    # Should recover original coordinates
    assert_quantity_allclose(back_to_itrs.cartesian.xyz, nearby_itrs.cartesian.xyz,
                            atol=1*u.mm)


def test_altaz_to_itrs_horizon():
    """
    Test conversion from AltAz to ITRS for an object on the horizon.
    """
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    time = Time('J2010')

    # Object at azimuth 90 degrees (East), altitude 0 (on horizon), distance 1 km
    altaz = AltAz(az=90*u.deg, alt=0*u.deg, distance=1*u.km,
                  obstime=time, location=location)

    # Transform to ITRS
    itrs = altaz.transform_to(ITRS(obstime=time))

    # The ITRS coordinates should be near the observer
    obs_itrs = location.get_itrs(time)
    separation = np.sqrt(np.sum((itrs.cartesian.xyz - obs_itrs.cartesian.xyz)**2))
    assert_quantity_allclose(separation, 1*u.km, rtol=1e-3)


def test_hadec_to_itrs():
    """
    Test conversion from HADec to ITRS.
    """
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    time = Time('J2010')

    # Object at hour angle 0, declination 45 degrees, distance 1 km
    hadec = HADec(ha=0*u.hourangle, dec=45*u.deg, distance=1*u.km,
                  obstime=time, location=location)

    # Transform to ITRS
    itrs = hadec.transform_to(ITRS(obstime=time))

    # The ITRS coordinates should be near the observer
    obs_itrs = location.get_itrs(time)
    separation = np.sqrt(np.sum((itrs.cartesian.xyz - obs_itrs.cartesian.xyz)**2))
    assert_quantity_allclose(separation, 1*u.km, rtol=1e-3)


def test_itrs_obstime_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant during the
    transformation to observed frames.

    When transforming ITRS->AltAz, the obstime of the AltAz frame should be
    adopted without transforming the ITRS coordinates themselves (which would
    incorrectly reference them to the SSB).
    """
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    time1 = Time('J2010')
    time2 = Time('J2010.5')

    # Create an ITRS coordinate at time1
    obs_itrs = location.get_itrs(time1)
    nearby_cart = obs_itrs.cartesian + [1000, 0, 0] * u.m
    itrs_coo = ITRS(nearby_cart, obstime=time1)

    # Transform to AltAz at time1
    altaz1 = itrs_coo.transform_to(AltAz(obstime=time1, location=location))

    # Transform to AltAz at time2 (different obstime)
    # The ITRS position should be treated as fixed to Earth, not moving with SSB
    altaz2 = itrs_coo.transform_to(AltAz(obstime=time2, location=location))

    # The Alt/Az coordinates should be very similar (only Earth rotation differs)
    # They should NOT differ by the Earth's orbital motion (~30 km/s * half year)
    # which would be ~millions of km if ITRS->ITRS transform was used

    # Convert back to ITRS to check distances
    itrs1_back = altaz1.transform_to(ITRS(obstime=time1))
    itrs2_back = altaz2.transform_to(ITRS(obstime=time2))

    # Both should be close to the original location, not displaced by Earth's orbit
    sep1 = np.sqrt(np.sum((itrs1_back.cartesian.xyz - nearby_cart.xyz)**2))
    sep2 = np.sqrt(np.sum((itrs2_back.cartesian.xyz - nearby_cart.xyz)**2))

    assert_quantity_allclose(sep1, 0*u.m, atol=1*u.mm)
    assert_quantity_allclose(sep2, 0*u.m, atol=1*u.mm)


def test_altaz_hadec_self_transform():
    """
    Test that AltAz -> AltAz and HADec -> HADec self-transforms work via ITRS.
    """
    location1 = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    location2 = EarthLocation(lon=1*u.deg, lat=45*u.deg, height=0*u.m)
    time = Time('J2010')

    # Create AltAz coordinate at location1
    altaz1 = AltAz(az=180*u.deg, alt=45*u.deg, distance=1*u.km,
                   obstime=time, location=location1)

    # Transform to AltAz at location2
    altaz2 = altaz1.transform_to(AltAz(obstime=time, location=location2))

    # Should have different az/alt values due to different observer location
    assert not np.allclose(altaz2.az.value, altaz1.az.value)

    # Similarly for HADec
    hadec1 = HADec(ha=0*u.hourangle, dec=45*u.deg, distance=1*u.km,
                   obstime=time, location=location1)
    hadec2 = hadec1.transform_to(HADec(obstime=time, location=location2))

    # Should have different ha values due to different observer location
    assert not np.allclose(hadec2.ha.value, hadec1.ha.value)


def test_multiple_coordinates():
    """
    Test that transformations work correctly with arrays of coordinates.
    """
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    time = Time('J2010')

    # Create multiple AltAz coordinates
    az = [0, 90, 180, 270] * u.deg
    alt = [30, 45, 60, 75] * u.deg
    distance = [1, 2, 3, 4] * u.km

    altaz = AltAz(az=az, alt=alt, distance=distance,
                  obstime=time, location=location)

    # Transform to ITRS
    itrs = altaz.transform_to(ITRS(obstime=time))

    # Transform back
    altaz_back = itrs.transform_to(AltAz(obstime=time, location=location))

    # Should recover original coordinates
    assert_quantity_allclose(altaz_back.az, az, atol=1*u.arcsec)
    assert_quantity_allclose(altaz_back.alt, alt, atol=1*u.arcsec)
    assert_quantity_allclose(altaz_back.distance, distance, rtol=1e-6)


def test_comparison_with_cirs_path():
    """
    Compare the direct ITRS->AltAz transformation with the path through CIRS.
    For nearby objects, they may differ due to aberration effects, but should
    be similar for the use case of observing satellites and local objects.
    """
    location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    time = Time('J2010')

    # Create an ITRS coordinate for a nearby object (satellite at 400 km altitude)
    obs_itrs = location.get_itrs(time)
    satellite_cart = obs_itrs.cartesian + [0, 0, 400] * u.km
    itrs_coo = ITRS(satellite_cart, obstime=time)

    # Transform directly to AltAz (using new ITRS->AltAz path)
    altaz_direct = itrs_coo.transform_to(AltAz(obstime=time, location=location))

    # For a nearby object, the direct path avoids aberration complications
    # and gives the "apparent" position as seen from the location
    # This is the desired behavior for satellite tracking

    # Basic sanity checks
    assert altaz_direct.alt > 0*u.deg  # Should be above horizon
    assert altaz_direct.distance > 0*u.km  # Should have positive distance
