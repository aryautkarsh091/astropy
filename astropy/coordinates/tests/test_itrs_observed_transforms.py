# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for the direct ITRS<->observed transformations.

These tests verify the new direct transformation approach between ITRS and observed
frames (AltAz, HADec) that avoids the geocentric vs topocentric aberration issues
for nearby objects.
"""
import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, CIRS, CartesianRepresentation
)


def test_itrs_to_altaz_basic():
    """
    Test basic ITRS to AltAz transformation.

    This tests that an object directly overhead in ITRS transforms to
    an altitude of 90 degrees in AltAz.
    """
    # Location on Earth
    loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
    time = Time('J2000')

    # Object 10 km directly above the location in ITRS
    loc_itrs = loc.get_itrs(time)
    height = 10.0 * u.km

    # Get the radial unit vector at the location
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    # Create object directly overhead
    overhead_itrs = ITRS(loc_cart + radial_unit * height, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=time)
    overhead_altaz = overhead_itrs.transform_to(altaz_frame)

    # Check that altitude is 90 degrees (directly overhead)
    assert_allclose(overhead_altaz.alt, 90*u.deg, atol=1e-6*u.deg)
    assert_allclose(overhead_altaz.distance, height, atol=1*u.mm)


def test_itrs_to_hadec_basic():
    """
    Test basic ITRS to HADec transformation.

    This tests that an object directly overhead in ITRS transforms to
    HA=0 and Dec=latitude in HADec.
    """
    # Location on Earth
    lat = 52*u.deg
    lon = -1*u.deg
    loc = EarthLocation(lat=lat, lon=lon, height=0*u.m)
    time = Time('J2000')

    # Object 10 km directly above the location in ITRS
    loc_itrs = loc.get_itrs(time)
    height = 10.0 * u.km

    # Get the radial unit vector at the location
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    # Create object directly overhead
    overhead_itrs = ITRS(loc_cart + radial_unit * height, obstime=time)

    # Transform to HADec
    hadec_frame = HADec(location=loc, obstime=time)
    overhead_hadec = overhead_itrs.transform_to(hadec_frame)

    # Check that HA is 0 and Dec equals latitude (directly overhead)
    assert_allclose(overhead_hadec.ha, 0*u.hourangle, atol=1e-6*u.hourangle)
    assert_allclose(overhead_hadec.dec, lat, atol=1e-6*u.deg)
    assert_allclose(overhead_hadec.distance, height, atol=1*u.mm)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS -> AltAz -> ITRS roundtrips correctly.
    """
    # Location on Earth
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    time = Time('2020-01-01 12:00:00')

    # Create an ITRS position (e.g., a satellite at 400 km altitude)
    loc_itrs = loc.get_itrs(time)
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    # Satellite at various positions
    positions = [
        loc_cart + radial_unit * 400 * u.km,  # overhead
        loc_cart + radial_unit * 200 * u.km,  # closer
        loc_cart + radial_unit * 1000 * u.km, # farther
    ]

    for pos in positions:
        itrs_coord = ITRS(pos, obstime=time)

        # Transform to AltAz and back
        altaz_frame = AltAz(location=loc, obstime=time)
        altaz_coord = itrs_coord.transform_to(altaz_frame)
        itrs_roundtrip = altaz_coord.transform_to(ITRS(obstime=time))

        # Check roundtrip accuracy
        assert_allclose(itrs_coord.cartesian.xyz, itrs_roundtrip.cartesian.xyz,
                       atol=1*u.mm)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS -> HADec -> ITRS roundtrips correctly.
    """
    # Location on Earth
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    time = Time('2020-01-01 12:00:00')

    # Create an ITRS position
    loc_itrs = loc.get_itrs(time)
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    # Satellite at various positions
    positions = [
        loc_cart + radial_unit * 400 * u.km,  # overhead
        loc_cart + radial_unit * 200 * u.km,  # closer
        loc_cart + radial_unit * 1000 * u.km, # farther
    ]

    for pos in positions:
        itrs_coord = ITRS(pos, obstime=time)

        # Transform to HADec and back
        hadec_frame = HADec(location=loc, obstime=time)
        hadec_coord = itrs_coord.transform_to(hadec_frame)
        itrs_roundtrip = hadec_coord.transform_to(ITRS(obstime=time))

        # Check roundtrip accuracy
        assert_allclose(itrs_coord.cartesian.xyz, itrs_roundtrip.cartesian.xyz,
                       atol=1*u.mm)


def test_itrs_observed_different_locations():
    """
    Test that the same ITRS position gives different AltAz values at different locations.

    This verifies that the topocentric correction is working properly.
    """
    time = Time('2020-01-01 12:00:00')

    # Two different observing locations
    loc1 = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    loc2 = EarthLocation(lat=-30*u.deg, lon=120*u.deg, height=0*u.m)

    # Create an ITRS position at a fixed point (e.g., over Greenwich)
    greenwich = EarthLocation(lat=51.5*u.deg, lon=0*u.deg, height=0*u.m)
    greenwich_itrs = greenwich.get_itrs(time)
    satellite_height = 400 * u.km
    radial_unit = greenwich_itrs.cartesian / greenwich_itrs.cartesian.norm()
    satellite_itrs = ITRS(greenwich_itrs.cartesian + radial_unit * satellite_height,
                         obstime=time)

    # Transform to AltAz at both locations
    altaz1 = satellite_itrs.transform_to(AltAz(location=loc1, obstime=time))
    altaz2 = satellite_itrs.transform_to(AltAz(location=loc2, obstime=time))

    # The positions should be different
    assert not np.allclose(altaz1.alt.value, altaz2.alt.value, atol=1e-6)
    assert not np.allclose(altaz1.az.value, altaz2.az.value, atol=1e-6)


def test_itrs_observed_time_invariance():
    """
    Test that ITRS coordinates are treated as time-invariant.

    This is a key feature of the new transformation: the ITRS position is not
    transformed through time-dependent frames, so the same ITRS coordinates should
    give consistent observed positions regardless of the obstime attribute.
    """
    # Location on Earth
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)

    # Create an ITRS position at one time
    time1 = Time('2020-01-01 12:00:00')
    loc_itrs = loc.get_itrs(time1)
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()
    satellite_itrs = ITRS(loc_cart + radial_unit * 400 * u.km, obstime=time1)

    # Transform to AltAz at the same time
    altaz1 = satellite_itrs.transform_to(AltAz(location=loc, obstime=time1))

    # Now transform the same ITRS coordinates (but with different obstime in the frame)
    # to AltAz at a different time - the result should be the same because the
    # ITRS position is treated as time-invariant
    time2 = Time('2020-01-01 18:00:00')
    altaz2 = satellite_itrs.transform_to(AltAz(location=loc, obstime=time2))

    # The AltAz positions should be the same (within tolerance) because the
    # transformation treats ITRS positions as fixed to Earth
    assert_allclose(altaz1.alt, altaz2.alt, atol=1e-6*u.deg)
    assert_allclose(altaz1.az, altaz2.az, atol=1e-6*u.deg)
    assert_allclose(altaz1.distance, altaz2.distance, atol=1*u.mm)


def test_itrs_altaz_consistency_with_straight_overhead():
    """
    Test consistency with the test_straight_overhead test from test_intermediate_transformations.

    This ensures that the new direct ITRS<->observed transformation gives results that are
    consistent with the expected behavior for objects that appear straight overhead.

    This is one of the key advantages of the new direct ITRS<->observed transformation:
    it naturally handles nearby objects correctly without the complex workaround needed
    when going through CIRS.
    """
    t = Time('J2010')
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Object ITRS position - this is a nearby object (satellite/airplane/mountain)
    obj_itrs = obj.get_itrs(t)

    # Transform to AltAz using direct ITRS transformation
    # This should give exactly 90 degrees altitude because the object is directly overhead
    aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

    # Should be directly overhead - much more accurate than going through CIRS for nearby objects
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.uas)

    # Also test HADec
    hd = obj_itrs.transform_to(HADec(obstime=t, location=home))
    assert_allclose(hd.ha, 0*u.hourangle, atol=1*u.uas)
    assert_allclose(hd.dec, 52*u.deg, atol=1*u.uas)


def test_comparison_with_cirs_route_for_distant_objects():
    """
    Test that for distant objects, the direct ITRS route and CIRS route give similar results.

    For objects far enough away that aberration effects are similar for geocentric and
    topocentric observers, both routes should give comparable results.
    """
    time = Time('2020-01-01 12:00:00')
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)

    # Create a position for a relatively distant object (e.g., the Moon at ~384,400 km)
    # We'll use an ITRS position at a large distance
    loc_itrs = loc.get_itrs(time)
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    # Object at Moon-like distance
    distant_itrs = ITRS(loc_cart + radial_unit * 384400 * u.km, obstime=time)

    # Transform via direct ITRS route
    altaz_direct = distant_itrs.transform_to(AltAz(location=loc, obstime=time))

    # Transform via CIRS route
    cirs_coord = distant_itrs.transform_to(CIRS(obstime=time, location=loc))
    altaz_via_cirs = cirs_coord.transform_to(AltAz(location=loc, obstime=time))

    # For distant objects, the two routes should give similar (though not identical) results
    # We use a larger tolerance here because they are fundamentally different approaches
    assert_allclose(altaz_direct.alt, altaz_via_cirs.alt, atol=1*u.arcsec)
    assert_allclose(altaz_direct.az, altaz_via_cirs.az, atol=1*u.arcsec)


def test_itrs_altaz_with_cartesian_representation():
    """
    Test that ITRS to AltAz works correctly with CartesianRepresentation.
    """
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    time = Time('2020-01-01 12:00:00')

    # Create ITRS coordinate with CartesianRepresentation
    loc_itrs = loc.get_itrs(time)
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    cart_repr = loc_cart + radial_unit * 400 * u.km
    itrs_coord = ITRS(cart_repr, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=time)
    altaz_coord = itrs_coord.transform_to(altaz_frame)

    # Should have a valid altitude and azimuth
    assert altaz_coord.alt.unit == u.deg
    assert altaz_coord.az.unit == u.deg
    assert 0*u.deg <= altaz_coord.alt <= 90*u.deg
    assert 0*u.deg <= altaz_coord.az < 360*u.deg


def test_itrs_hadec_with_cartesian_representation():
    """
    Test that ITRS to HADec works correctly with CartesianRepresentation.
    """
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    time = Time('2020-01-01 12:00:00')

    # Create ITRS coordinate with CartesianRepresentation
    loc_itrs = loc.get_itrs(time)
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    cart_repr = loc_cart + radial_unit * 400 * u.km
    itrs_coord = ITRS(cart_repr, obstime=time)

    # Transform to HADec
    hadec_frame = HADec(location=loc, obstime=time)
    hadec_coord = itrs_coord.transform_to(hadec_frame)

    # Should have valid hour angle and declination
    assert hadec_coord.ha.unit == u.hourangle
    assert hadec_coord.dec.unit == u.deg
    assert -90*u.deg <= hadec_coord.dec <= 90*u.deg


def test_multiple_positions_at_once():
    """
    Test that transformations work correctly for arrays of positions.
    """
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    time = Time('2020-01-01 12:00:00')

    # Create multiple ITRS positions
    loc_itrs = loc.get_itrs(time)
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    # Array of distances
    distances = np.array([200, 400, 600, 800, 1000]) * u.km
    positions = loc_cart + radial_unit * distances[:, np.newaxis]

    itrs_coords = ITRS(positions, obstime=time)

    # Transform to AltAz
    altaz_coords = itrs_coords.transform_to(AltAz(location=loc, obstime=time))

    # All should be overhead (approximately)
    assert altaz_coords.alt.shape == (5,)
    assert np.all(altaz_coords.alt > 89*u.deg)

    # Distances should match
    assert_allclose(altaz_coords.distance, distances, rtol=1e-6)


def test_itrs_observed_preserves_distance():
    """
    Test that the transformation preserves distance correctly.
    """
    loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
    time = Time('2020-01-01 12:00:00')

    # Create ITRS position at known distance from observer
    loc_itrs = loc.get_itrs(time)
    loc_cart = loc_itrs.cartesian
    radial_unit = loc_cart / loc_cart.norm()

    expected_distance = 500 * u.km
    itrs_coord = ITRS(loc_cart + radial_unit * expected_distance, obstime=time)

    # Transform to AltAz
    altaz_coord = itrs_coord.transform_to(AltAz(location=loc, obstime=time))

    # Distance should be preserved
    assert_allclose(altaz_coord.distance, expected_distance, atol=1*u.mm)

    # Same for HADec
    hadec_coord = itrs_coord.transform_to(HADec(location=loc, obstime=time))
    assert_allclose(hadec_coord.distance, expected_distance, atol=1*u.mm)


if __name__ == '__main__':
    # Run tests
    pytest.main([__file__, '-v'])
