#!/usr/bin/env python
"""
Test script for the new ITRS to Observed transformations.

This tests the direct ITRS<->AltAz and ITRS<->HADec transformations
that stay within the ITRS frame.
"""

import numpy as np
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec, SkyCoord


def test_itrs_to_altaz_basic():
    """Test basic ITRS to AltAz transformation."""
    print("Testing basic ITRS to AltAz transformation...")

    # Create an observer location
    loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
    t = Time('J2010')

    # Create an ITRS coordinate (a point 10 km above the observer)
    itrs_above = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km).get_itrs(t)

    # Transform to AltAz
    aa = itrs_above.transform_to(AltAz(obstime=t, location=loc))

    print(f"  Altitude: {aa.alt}")
    print(f"  Azimuth: {aa.az}")
    print(f"  Distance: {aa.distance}")

    # The object should be approximately overhead (alt ~90 deg)
    assert np.abs(aa.alt.deg - 90) < 1, f"Expected altitude near 90°, got {aa.alt.deg}°"
    print("  ✓ Object is approximately overhead as expected")


def test_itrs_to_hadec_basic():
    """Test basic ITRS to HADec transformation."""
    print("\nTesting basic ITRS to HADec transformation...")

    # Create an observer location
    loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
    t = Time('J2010')

    # Create an ITRS coordinate (a point 10 km above the observer)
    itrs_above = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km).get_itrs(t)

    # Transform to HADec
    hd = itrs_above.transform_to(HADec(obstime=t, location=loc))

    print(f"  Hour Angle: {hd.ha}")
    print(f"  Declination: {hd.dec}")
    print(f"  Distance: {hd.distance}")

    # The object should be at HA=0 (on meridian) and Dec=52° (observer's latitude)
    assert np.abs(hd.ha.hourangle) < 0.01, f"Expected HA near 0, got {hd.ha.hourangle}"
    assert np.abs(hd.dec.deg - 52) < 1, f"Expected dec near 52°, got {hd.dec.deg}°"
    print("  ✓ Object is on meridian at observer's latitude as expected")


def test_roundtrip_itrs_altaz():
    """Test round-trip ITRS->AltAz->ITRS transformation."""
    print("\nTesting ITRS->AltAz->ITRS round-trip...")

    loc = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=100*u.m)
    t = Time('2020-01-01T12:00:00')

    # Create various ITRS coordinates
    itrs_coords = [
        ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=t),
        ITRS(x=6371*u.km, y=0*u.km, z=0*u.km, obstime=t),
        ITRS(x=0*u.km, y=6371*u.km, z=0*u.km, obstime=t),
    ]

    for i, itrs_coo in enumerate(itrs_coords):
        # Transform to AltAz and back
        aa = itrs_coo.transform_to(AltAz(obstime=t, location=loc))
        itrs_back = aa.transform_to(ITRS(obstime=t))

        # Check that we get back to the original position
        sep = np.sqrt(
            (itrs_coo.x - itrs_back.x)**2 +
            (itrs_coo.y - itrs_back.y)**2 +
            (itrs_coo.z - itrs_back.z)**2
        )

        print(f"  Coordinate {i+1}: separation = {sep.to(u.mm)}")
        assert sep < 1*u.mm, f"Round-trip error too large: {sep}"

    print("  ✓ All round-trips accurate to < 1 mm")


def test_roundtrip_itrs_hadec():
    """Test round-trip ITRS->HADec->ITRS transformation."""
    print("\nTesting ITRS->HADec->ITRS round-trip...")

    loc = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=100*u.m)
    t = Time('2020-01-01T12:00:00')

    # Create various ITRS coordinates
    itrs_coords = [
        ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=t),
        ITRS(x=6371*u.km, y=0*u.km, z=0*u.km, obstime=t),
        ITRS(x=0*u.km, y=6371*u.km, z=0*u.km, obstime=t),
    ]

    for i, itrs_coo in enumerate(itrs_coords):
        # Transform to HADec and back
        hd = itrs_coo.transform_to(HADec(obstime=t, location=loc))
        itrs_back = hd.transform_to(ITRS(obstime=t))

        # Check that we get back to the original position
        sep = np.sqrt(
            (itrs_coo.x - itrs_back.x)**2 +
            (itrs_coo.y - itrs_back.y)**2 +
            (itrs_coo.z - itrs_back.z)**2
        )

        print(f"  Coordinate {i+1}: separation = {sep.to(u.mm)}")
        assert sep < 1*u.mm, f"Round-trip error too large: {sep}"

    print("  ✓ All round-trips accurate to < 1 mm")


def test_straight_overhead_itrs():
    """
    Test the straight overhead case using ITRS transformations.

    This is similar to test_straight_overhead() in test_intermediate_transformations.py
    but uses the direct ITRS path instead of the CIRS path.
    """
    print("\nTesting straight overhead with ITRS path...")

    t = Time('J2010')
    home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

    # Get ITRS coordinates
    home_itrs = home.get_itrs(t)
    obj_itrs = obj.get_itrs(t)

    # Create topocentric ITRS representation
    topo_itrs_repr = obj_itrs.cartesian - home_itrs.cartesian
    topo_itrs = ITRS(topo_itrs_repr, obstime=t)

    # Transform to AltAz
    aa = topo_itrs.transform_to(AltAz(obstime=t, location=home))

    print(f"  Altitude: {aa.alt}")
    print(f"  Azimuth: {aa.az}")

    # Should be straight overhead
    assert np.abs(aa.alt.deg - 90) < 0.001, f"Expected alt=90°, got {aa.alt.deg}°"
    print("  ✓ Object is straight overhead (alt = 90°)")

    # Transform to HADec
    hd = topo_itrs.transform_to(HADec(obstime=t, location=home))

    print(f"  Hour Angle: {hd.ha}")
    print(f"  Declination: {hd.dec}")

    # Should be at HA=0, Dec=52°
    assert np.abs(hd.ha.hourangle) < 0.001, f"Expected ha=0, got {hd.ha.hourangle}"
    assert np.abs(hd.dec.deg - 52) < 0.001, f"Expected dec=52°, got {hd.dec.deg}°"
    print("  ✓ Object is on meridian at observer's latitude")


def test_time_invariance():
    """
    Test that ITRS coordinates are treated as time invariant.

    The ITRS->Observed transform should adopt the obstime of the observed frame,
    not try to do an ITRS->ITRS transform.
    """
    print("\nTesting time invariance of ITRS coordinates...")

    loc = EarthLocation(lat=30*u.deg, lon=45*u.deg, height=0*u.m)
    t1 = Time('2020-01-01T00:00:00')
    t2 = Time('2020-01-01T12:00:00')

    # Create an ITRS coordinate at time t1
    itrs_coo = ITRS(x=5000*u.km, y=4000*u.km, z=3000*u.km, obstime=t1)

    # Transform to AltAz at two different times
    aa1 = itrs_coo.transform_to(AltAz(obstime=t1, location=loc))
    aa2 = itrs_coo.transform_to(AltAz(obstime=t2, location=loc))

    print(f"  t1: alt={aa1.alt}, az={aa1.az}")
    print(f"  t2: alt={aa2.alt}, az={aa2.az}")

    # The positions should be different because Earth has rotated
    sep = aa1.separation(aa2)
    print(f"  Separation between two times: {sep}")

    # Should be significantly different due to Earth's rotation (12 hours = 180°)
    assert sep > 10*u.deg, f"Expected large separation, got {sep}"
    print("  ✓ Positions differ correctly due to Earth's rotation")


if __name__ == '__main__':
    print("=" * 60)
    print("Testing ITRS to Observed Transformations")
    print("=" * 60)

    test_itrs_to_altaz_basic()
    test_itrs_to_hadec_basic()
    test_roundtrip_itrs_altaz()
    test_roundtrip_itrs_hadec()
    test_straight_overhead_itrs()
    test_time_invariance()

    print("\n" + "=" * 60)
    print("All tests passed! ✓")
    print("=" * 60)
