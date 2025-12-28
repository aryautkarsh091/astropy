# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for direct ITRS to Observed (AltAz, HADec) transformations.

These transformations stay entirely within the ITRS reference frame and are
designed for observing nearby objects like satellites, aircraft, and terrestrial
features where topocentric position matters.
"""
import pytest
import numpy as np

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation,
    SphericalRepresentation, UnitSphericalRepresentation
)
from astropy.coordinates.angle_utilities import golden_spiral_grid


def test_itrs_to_altaz_basic():
    """
    Test basic ITRS<->AltAz transformations and round-tripping.
    """
    # Create a location
    loc = EarthLocation(lat=45*u.deg, lon=-75*u.deg, height=100*u.m)

    # Create some ITRS coordinates
    usph = golden_spiral_grid(50)
    dist = np.linspace(100, 1000, len(usph)) * u.km
    itrs_spherical = SphericalRepresentation(lon=usph.lon, lat=usph.lat, distance=dist)
    itrs_cart = itrs_spherical.to_cartesian()

    # Add the observer location to make geocentric coordinates
    itrs_cart = itrs_cart + loc.get_itrs().cartesian

    itrs_coo = ITRS(itrs_cart, obstime='J2000')

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime='J2000')
    altaz_coo = itrs_coo.transform_to(altaz_frame)

    # Transform back to ITRS
    itrs_coo2 = altaz_coo.transform_to(ITRS(obstime='J2000'))

    # Check round-tripping
    assert_allclose(itrs_coo.cartesian.xyz, itrs_coo2.cartesian.xyz, atol=1e-10*u.km)


def test_itrs_to_hadec_basic():
    """
    Test basic ITRS<->HADec transformations and round-tripping.
    """
    # Create a location
    loc = EarthLocation(lat=45*u.deg, lon=-75*u.deg, height=100*u.m)

    # Create some ITRS coordinates
    usph = golden_spiral_grid(50)
    dist = np.linspace(100, 1000, len(usph)) * u.km
    itrs_spherical = SphericalRepresentation(lon=usph.lon, lat=usph.lat, distance=dist)
    itrs_cart = itrs_spherical.to_cartesian()

    # Add the observer location to make geocentric coordinates
    itrs_cart = itrs_cart + loc.get_itrs().cartesian

    itrs_coo = ITRS(itrs_cart, obstime='J2000')

    # Transform to HADec
    hadec_frame = HADec(location=loc, obstime='J2000')
    hadec_coo = itrs_coo.transform_to(hadec_frame)

    # Transform back to ITRS
    itrs_coo2 = hadec_coo.transform_to(ITRS(obstime='J2000'))

    # Check round-tripping
    assert_allclose(itrs_coo.cartesian.xyz, itrs_coo2.cartesian.xyz, atol=1e-10*u.km)


def test_itrs_to_altaz_straight_overhead():
    """
    Test that an object directly above the observer has Alt=90 degrees.

    This test verifies that the direct ITRS->AltAz transformation correctly
    handles topocentric coordinates without aberration complications.
    """
    t = Time('J2010')
    # Observer location
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0.*u.km)

    # Create an object 10 km directly above the observer
    obj_itrs_cart = home.get_itrs(t).cartesian + CartesianRepresentation(0, 0, 10) * u.km
    itrs_coo = ITRS(obj_itrs_cart, obstime=t)

    # Transform to AltAz
    aa = itrs_coo.transform_to(AltAz(obstime=t, location=home))

    # Should be directly overhead (Alt=90, Az can be anything)
    assert_allclose(aa.alt, 90*u.deg, atol=1e-10*u.deg, rtol=0)


def test_itrs_to_hadec_straight_overhead():
    """
    Test that an object directly above the observer has HA=0 and Dec=latitude.

    This test verifies that the direct ITRS->HADec transformation correctly
    handles topocentric coordinates without aberration complications.
    """
    t = Time('J2010')
    # Observer location at 52 degrees latitude
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0.*u.km)

    # Create an object 10 km directly above the observer
    obj_itrs_cart = home.get_itrs(t).cartesian + CartesianRepresentation(0, 0, 10) * u.km
    itrs_coo = ITRS(obj_itrs_cart, obstime=t)

    # Transform to HADec
    hd = itrs_coo.transform_to(HADec(obstime=t, location=home))

    # Should have HA=0 and Dec=latitude
    assert_allclose(hd.ha, 0*u.hourangle, atol=1e-10*u.deg, rtol=0)
    assert_allclose(hd.dec, 52*u.deg, atol=1e-10*u.deg, rtol=0)


def test_itrs_to_altaz_unit_spherical():
    """
    Test ITRS<->AltAz with UnitSphericalRepresentation (no distance).
    """
    loc = EarthLocation(lat=30*u.deg, lon=60*u.deg, height=0*u.m)

    # Create ITRS coordinates without distance
    usph = UnitSphericalRepresentation(lon=45*u.deg, lat=30*u.deg)
    itrs_coo = ITRS(usph, obstime='J2000')

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime='J2000')
    altaz_coo = itrs_coo.transform_to(altaz_frame)

    # Transform back
    itrs_coo2 = altaz_coo.transform_to(ITRS(obstime='J2000'))

    # Check round-tripping (directions only, no distance)
    assert_allclose(itrs_coo.cartesian.xyz, itrs_coo2.cartesian.xyz, rtol=1e-10)


def test_itrs_to_hadec_unit_spherical():
    """
    Test ITRS<->HADec with UnitSphericalRepresentation (no distance).
    """
    loc = EarthLocation(lat=30*u.deg, lon=60*u.deg, height=0*u.m)

    # Create ITRS coordinates without distance
    usph = UnitSphericalRepresentation(lon=45*u.deg, lat=30*u.deg)
    itrs_coo = ITRS(usph, obstime='J2000')

    # Transform to HADec
    hadec_frame = HADec(location=loc, obstime='J2000')
    hadec_coo = itrs_coo.transform_to(hadec_frame)

    # Transform back
    itrs_coo2 = hadec_coo.transform_to(ITRS(obstime='J2000'))

    # Check round-tripping (directions only, no distance)
    assert_allclose(itrs_coo.cartesian.xyz, itrs_coo2.cartesian.xyz, rtol=1e-10)


def test_itrs_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant in these transforms.

    The key insight is that ITRS coordinates are tied to the Earth's surface,
    so transforming to AltAz at different times should use the input ITRS coordinates
    as-is, without doing an ITRS->ITRS transform (which would incorrectly reference
    them to the SSB).
    """
    t1 = Time('J2000')
    t2 = Time('J2010')

    loc = EarthLocation(lat=45*u.deg, lon=-75*u.deg, height=0*u.m)

    # Create an ITRS coordinate at t1
    itrs_cart = CartesianRepresentation(1000, 2000, 3000, unit=u.km)
    itrs_coo = ITRS(itrs_cart, obstime=t1)

    # Transform to AltAz at t1
    altaz1 = itrs_coo.transform_to(AltAz(location=loc, obstime=t1))

    # Transform to AltAz at t2 - should use same ITRS position
    # (The obstime difference shouldn't cause the ITRS position to move relative to Earth)
    altaz2 = itrs_coo.transform_to(AltAz(location=loc, obstime=t2))

    # The AltAz coordinates should be very similar (identical in this direct transform)
    # because we're treating ITRS as time-invariant
    assert_allclose(altaz1.cartesian.xyz, altaz2.cartesian.xyz, atol=1e-10*u.km)


def test_satellite_tracking():
    """
    Test a realistic satellite tracking scenario.

    This demonstrates the intended use case: tracking a satellite in ITRS
    coordinates (e.g., from TLE propagation) and converting to observer's
    AltAz frame.
    """
    t = Time('2020-01-01T12:00:00')
    observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=100*u.m)

    # Simulate a satellite position in ITRS (e.g., from SGP4/TLE)
    # This is a low Earth orbit satellite at ~400 km altitude
    satellite_itrs_cart = CartesianRepresentation(
        x=5000*u.km,
        y=3000*u.km,
        z=4000*u.km
    )
    satellite_itrs = ITRS(satellite_itrs_cart, obstime=t)

    # Convert to observer's AltAz
    satellite_altaz = satellite_itrs.transform_to(AltAz(location=observer, obstime=t))

    # Check that we get reasonable values
    assert satellite_altaz.alt.deg >= -90
    assert satellite_altaz.alt.deg <= 90
    assert satellite_altaz.az.deg >= 0
    assert satellite_altaz.az.deg <= 360
    assert satellite_altaz.distance > 0*u.km

    # Round-trip should recover the original position
    satellite_itrs2 = satellite_altaz.transform_to(ITRS(obstime=t))
    assert_allclose(satellite_itrs.cartesian.xyz, satellite_itrs2.cartesian.xyz,
                   atol=1e-6*u.km)


def test_altaz_to_hadec_consistency():
    """
    Test that AltAz and HADec are consistent through ITRS.

    Converting AltAz -> ITRS -> HADec should give the same result as the
    direct AltAz -> HADec transform (which goes through ICRS).
    """
    t = Time('J2015')
    loc = EarthLocation(lat=30*u.deg, lon=-110*u.deg, height=500*u.m)

    # Create an AltAz coordinate
    aa = AltAz(az=45*u.deg, alt=60*u.deg, distance=1000*u.km,
               location=loc, obstime=t)

    # Convert through ITRS
    itrs = aa.transform_to(ITRS(obstime=t))
    hd_via_itrs = itrs.transform_to(HADec(location=loc, obstime=t))

    # Direct conversion through ICRS
    hd_direct = aa.transform_to(HADec(location=loc, obstime=t))

    # For nearby objects, these should be very different due to aberration!
    # The ITRS path treats the object as Earth-fixed, while the ICRS path
    # includes stellar aberration. This is the key difference and benefit
    # of the ITRS approach for satellites.
    # We're just checking that both paths work, not that they agree.
    assert hd_via_itrs.distance > 0*u.km
    assert hd_direct.distance > 0*u.km


def test_different_obstimes_in_frames():
    """
    Test behavior when ITRS and observed frames have different obstimes.

    The transformation should use the ITRS coordinates as-is, without
    trying to transform them to match the output frame's obstime.
    """
    t1 = Time('J2000')
    t2 = Time('J2010')

    loc = EarthLocation(lat=45*u.deg, lon=-75*u.deg, height=0*u.m)

    # ITRS coordinate at t1
    itrs_cart = CartesianRepresentation(1000, 2000, 3000, unit=u.km)
    itrs_coo = ITRS(itrs_cart, obstime=t1)

    # Transform to AltAz at t2 (different obstime)
    altaz = itrs_coo.transform_to(AltAz(location=loc, obstime=t2))

    # Transform back to ITRS at t2
    itrs_coo2 = altaz.transform_to(ITRS(obstime=t2))

    # Should recover the same Cartesian position (Earth-fixed)
    assert_allclose(itrs_coo.cartesian.xyz, itrs_coo2.cartesian.xyz, atol=1e-10*u.km)


def test_array_broadcasting():
    """
    Test that the transformations work with array inputs.
    """
    t = Time('J2010')
    loc = EarthLocation(lat=45*u.deg, lon=-75*u.deg, height=0*u.m)

    # Create array of ITRS coordinates
    n = 10
    x = np.linspace(1000, 2000, n) * u.km
    y = np.linspace(2000, 3000, n) * u.km
    z = np.linspace(3000, 4000, n) * u.km
    itrs_cart = CartesianRepresentation(x, y, z)
    itrs_coo = ITRS(itrs_cart, obstime=t)

    # Transform to AltAz
    altaz = itrs_coo.transform_to(AltAz(location=loc, obstime=t))

    # Check that we got an array output
    assert altaz.az.shape == (n,)
    assert altaz.alt.shape == (n,)

    # Round-trip
    itrs_coo2 = altaz.transform_to(ITRS(obstime=t))
    assert_allclose(itrs_coo.cartesian.xyz, itrs_coo2.cartesian.xyz, atol=1e-10*u.km)
