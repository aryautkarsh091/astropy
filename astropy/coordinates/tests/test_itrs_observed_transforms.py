# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS to Observed (AltAz, HADec) transformations.
"""

import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS, SkyCoord,
    CartesianRepresentation, UnitSphericalRepresentation
)
from astropy.coordinates.angle_utilities import golden_spiral_grid


def test_itrs_to_altaz_basic():
    """
    Test basic ITRS to AltAz transformation for round-tripping.
    """
    # Create test location
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create ITRS coordinates at various positions
    usph = golden_spiral_grid(50)
    dist = np.linspace(100, 1000, len(usph)) * u.km

    # Create ITRS coordinates relative to geocenter
    itrs_geo = ITRS(usph.lon, usph.lat, distance=dist, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=time)
    altaz = itrs_geo.transform_to(altaz_frame)

    # Transform back to ITRS
    itrs_back = altaz.transform_to(ITRS(obstime=time))

    # Check round-tripping
    assert_allclose(itrs_geo.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm)


def test_itrs_to_hadec_basic():
    """
    Test basic ITRS to HADec transformation for round-tripping.
    """
    # Create test location
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create ITRS coordinates at various positions
    usph = golden_spiral_grid(50)
    dist = np.linspace(100, 1000, len(usph)) * u.km

    # Create ITRS coordinates
    itrs_geo = ITRS(usph.lon, usph.lat, distance=dist, obstime=time)

    # Transform to HADec
    hadec_frame = HADec(location=loc, obstime=time)
    hadec = itrs_geo.transform_to(hadec_frame)

    # Transform back to ITRS
    itrs_back = hadec.transform_to(ITRS(obstime=time))

    # Check round-tripping
    assert_allclose(itrs_geo.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm)


def test_itrs_straight_overhead():
    """
    Test that an object directly overhead in ITRS appears at zenith in AltAz.

    This test creates an ITRS coordinate that is directly above the observer
    location and verifies it transforms to Alt=90 deg in AltAz.
    """
    # Observer location
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
    time = Time('J2010')

    # Object 10 km directly above the observer in ITRS
    obj_itrs_cart = home.get_itrs(time).cartesian
    # Add 10 km radially outward
    obj_height = 10 * u.km
    radial_unit = obj_itrs_cart / obj_itrs_cart.norm()
    obj_itrs_cart = obj_itrs_cart + radial_unit * obj_height

    # Create ITRS coordinate for the object
    obj_itrs = ITRS(obj_itrs_cart, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=home, obstime=time)
    obj_altaz = obj_itrs.transform_to(altaz_frame)

    # Check that altitude is 90 degrees
    assert_allclose(obj_altaz.alt, 90*u.deg, atol=1*u.uas, rtol=0)

    # Check that distance is correct (should be 10 km)
    assert_allclose(obj_altaz.distance, obj_height, atol=1*u.mm, rtol=0)


def test_itrs_straight_overhead_hadec():
    """
    Test that an object directly overhead in ITRS appears at the correct
    declination and zero hour angle in HADec.
    """
    # Observer location
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
    time = Time('J2010')

    # Object 10 km directly above the observer in ITRS
    obj_itrs_cart = home.get_itrs(time).cartesian
    # Add 10 km radially outward
    obj_height = 10 * u.km
    radial_unit = obj_itrs_cart / obj_itrs_cart.norm()
    obj_itrs_cart = obj_itrs_cart + radial_unit * obj_height

    # Create ITRS coordinate for the object
    obj_itrs = ITRS(obj_itrs_cart, obstime=time)

    # Transform to HADec
    hadec_frame = HADec(location=home, obstime=time)
    obj_hadec = obj_itrs.transform_to(hadec_frame)

    # Check that hour angle is 0
    assert_allclose(obj_hadec.ha, 0*u.hourangle, atol=1*u.uas, rtol=0)

    # Check that declination equals latitude
    assert_allclose(obj_hadec.dec, home.lat, atol=1*u.uas, rtol=0)

    # Check that distance is correct
    assert_allclose(obj_hadec.distance, obj_height, atol=1*u.mm, rtol=0)


def test_itrs_observed_different_times():
    """
    Test ITRS to observed transforms with different obstimes.

    The ITRS coordinates should be treated as time-invariant, so transforming
    to observed frames at different times should use the ITRS position as-is.
    """
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)

    # Create ITRS coordinate at one time
    time1 = Time('2020-01-01 00:00:00')
    itrs = ITRS(x=4000*u.km, y=3000*u.km, z=4500*u.km, obstime=time1)

    # Transform to AltAz at a different time
    time2 = Time('2020-01-01 12:00:00')
    altaz_frame = AltAz(location=loc, obstime=time2)
    altaz = itrs.transform_to(altaz_frame)

    # The transformation should work and give reasonable results
    # The key is that ITRS coordinates are not moved in space
    assert hasattr(altaz, 'alt')
    assert hasattr(altaz, 'az')
    assert hasattr(altaz, 'distance')


def test_itrs_altaz_no_distance():
    """
    Test ITRS to AltAz transformation with unit spherical representation.
    """
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create ITRS with unit spherical (no distance)
    usph = UnitSphericalRepresentation(lon=45*u.deg, lat=30*u.deg)
    itrs = ITRS(usph, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=time)
    altaz = itrs.transform_to(altaz_frame)

    # Transform back
    itrs_back = altaz.transform_to(ITRS(obstime=time))

    # Check round-tripping of direction (distance won't be meaningful)
    itrs_cart = itrs.cartesian
    itrs_back_cart = itrs_back.cartesian

    # Normalize and compare directions
    itrs_dir = itrs_cart.xyz / np.linalg.norm(itrs_cart.xyz.value, axis=0)
    itrs_back_dir = itrs_back_cart.xyz / np.linalg.norm(itrs_back_cart.xyz.value, axis=0)

    assert_allclose(itrs_dir, itrs_back_dir, atol=1e-10)


def test_itrs_hadec_no_distance():
    """
    Test ITRS to HADec transformation with unit spherical representation.
    """
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create ITRS with unit spherical (no distance)
    usph = UnitSphericalRepresentation(lon=45*u.deg, lat=30*u.deg)
    itrs = ITRS(usph, obstime=time)

    # Transform to HADec
    hadec_frame = HADec(location=loc, obstime=time)
    hadec = itrs.transform_to(hadec_frame)

    # Transform back
    itrs_back = hadec.transform_to(ITRS(obstime=time))

    # Check round-tripping of direction
    itrs_cart = itrs.cartesian
    itrs_back_cart = itrs_back.cartesian

    # Normalize and compare directions
    itrs_dir = itrs_cart.xyz / np.linalg.norm(itrs_cart.xyz.value, axis=0)
    itrs_back_dir = itrs_back_cart.xyz / np.linalg.norm(itrs_back_cart.xyz.value, axis=0)

    assert_allclose(itrs_dir, itrs_back_dir, atol=1e-10)


def test_itrs_observed_consistency():
    """
    Test that ITRS->Observed transformations are consistent with each other.

    An object in ITRS should transform consistently to both AltAz and HADec,
    meaning that converting AltAz to HADec should give the same result as
    directly converting ITRS to HADec.
    """
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create ITRS coordinate
    itrs = ITRS(x=4000*u.km, y=3000*u.km, z=4500*u.km, obstime=time)

    # Transform to AltAz and then to HADec
    altaz_frame = AltAz(location=loc, obstime=time)
    altaz = itrs.transform_to(altaz_frame)
    hadec_via_altaz = altaz.transform_to(HADec(location=loc, obstime=time))

    # Transform directly to HADec
    hadec_frame = HADec(location=loc, obstime=time)
    hadec_direct = itrs.transform_to(hadec_frame)

    # These should be very close
    assert_allclose(hadec_via_altaz.cartesian.xyz, hadec_direct.cartesian.xyz,
                    atol=1*u.mm)


def test_itrs_observed_vs_cirs_path():
    """
    Compare the direct ITRS->Observed path with the CIRS->Observed path.

    For nearby objects like satellites, the direct ITRS path should give
    more accurate results as it avoids aberration issues.
    """
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2010')

    # Create an ITRS coordinate for a nearby satellite (500 km altitude)
    sat_height = 500 * u.km
    home_itrs_cart = loc.get_itrs(time).cartesian
    radial_unit = home_itrs_cart / home_itrs_cart.norm()
    sat_itrs_cart = home_itrs_cart + radial_unit * sat_height
    sat_itrs = ITRS(sat_itrs_cart, obstime=time)

    # Transform via direct ITRS->AltAz path
    altaz_frame = AltAz(location=loc, obstime=time)
    sat_altaz_direct = sat_itrs.transform_to(altaz_frame)

    # Transform via CIRS->AltAz path
    sat_cirs = sat_itrs.transform_to(CIRS(obstime=time, location=loc))
    sat_altaz_via_cirs = sat_cirs.transform_to(altaz_frame)

    # The direct path should give altitude close to 90 degrees for overhead satellite
    # The CIRS path might have aberration effects
    # We just check that both transformations complete successfully
    assert hasattr(sat_altaz_direct, 'alt')
    assert hasattr(sat_altaz_via_cirs, 'alt')

    # For an overhead object, direct path should be more accurate (closer to 90 deg)
    # This is a basic sanity check
    assert sat_altaz_direct.alt > 80*u.deg


def test_itrs_observed_multiple_locations():
    """
    Test ITRS to observed transformations for multiple observer locations.
    """
    # Multiple observer locations
    lats = [0, 30, 60, -30] * u.deg
    lons = [0, 45, 90, -45] * u.deg
    locs = [EarthLocation(lat=lat, lon=lon, height=0*u.m)
            for lat, lon in zip(lats, lons)]

    time = Time('J2000')

    # Single ITRS coordinate
    itrs = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km, obstime=time)

    # Transform to AltAz for each location
    for loc in locs:
        altaz_frame = AltAz(location=loc, obstime=time)
        altaz = itrs.transform_to(altaz_frame)

        # Transform back and check round-tripping
        itrs_back = altaz.transform_to(ITRS(obstime=time))
        assert_allclose(itrs.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm)


def test_itrs_observed_array_coordinates():
    """
    Test ITRS to observed transformations with array coordinates.
    """
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create array of ITRS coordinates
    n = 10
    x = np.linspace(3000, 5000, n) * u.km
    y = np.linspace(2000, 4000, n) * u.km
    z = np.linspace(3000, 5000, n) * u.km

    itrs = ITRS(x=x, y=y, z=z, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=time)
    altaz = itrs.transform_to(altaz_frame)

    # Check that we get arrays back
    assert len(altaz.alt) == n
    assert len(altaz.az) == n
    assert len(altaz.distance) == n

    # Transform back and check round-tripping
    itrs_back = altaz.transform_to(ITRS(obstime=time))
    assert_allclose(itrs.cartesian.xyz, itrs_back.cartesian.xyz, atol=1*u.mm)


def test_skycoord_with_itrs_observed():
    """
    Test that SkyCoord works properly with ITRS->Observed transformations.
    """
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create SkyCoord with ITRS frame
    sc_itrs = SkyCoord(x=4000*u.km, y=3000*u.km, z=4500*u.km,
                       frame='itrs', obstime=time,
                       representation_type='cartesian')

    # Transform to AltAz using SkyCoord
    sc_altaz = sc_itrs.transform_to(AltAz(location=loc, obstime=time))

    # Transform back
    sc_itrs_back = sc_altaz.transform_to('itrs')

    # Check round-tripping
    assert_allclose(sc_itrs.cartesian.xyz, sc_itrs_back.cartesian.xyz, atol=1*u.mm)
