#!/usr/bin/env python
"""
Manual test to verify the ITRS to observed transformations work correctly.
This is a standalone test that doesn't require pytest.
"""
import sys
import os

# Ensure we're testing the local astropy
sys.path.insert(0, os.path.dirname(__file__))

try:
    # Test basic imports
    print("Testing imports...")
    from astropy import units as u
    from astropy.time import Time
    from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
    from astropy.coordinates.representation import CartesianRepresentation
    print("✓ Imports successful")

    # Test 1: Basic ITRS to AltAz transformation
    print("\nTest 1: ITRS to AltAz transformation")
    location = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)
    time = Time('J2000')

    # Create a point in ITRS
    itrs_pos = ITRS(CartesianRepresentation(1000*u.km, 2000*u.km, 3000*u.km), obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(obstime=time, location=location)
    altaz_pos = itrs_pos.transform_to(altaz_frame)

    print(f"  ITRS position: x={itrs_pos.cartesian.x}, y={itrs_pos.cartesian.y}, z={itrs_pos.cartesian.z}")
    print(f"  AltAz: az={altaz_pos.az:.2f}, alt={altaz_pos.alt:.2f}, distance={altaz_pos.distance:.2f}")
    print("✓ ITRS to AltAz transform successful")

    # Test 2: Basic ITRS to HADec transformation
    print("\nTest 2: ITRS to HADec transformation")
    hadec_frame = HADec(obstime=time, location=location)
    hadec_pos = itrs_pos.transform_to(hadec_frame)

    print(f"  HADec: ha={hadec_pos.ha:.2f}, dec={hadec_pos.dec:.2f}, distance={hadec_pos.distance:.2f}")
    print("✓ ITRS to HADec transform successful")

    # Test 3: Round-trip ITRS->AltAz->ITRS
    print("\nTest 3: Round-trip ITRS->AltAz->ITRS")
    itrs_back = altaz_pos.transform_to(ITRS(obstime=time))

    diff_x = abs(itrs_pos.cartesian.x - itrs_back.cartesian.x)
    diff_y = abs(itrs_pos.cartesian.y - itrs_back.cartesian.y)
    diff_z = abs(itrs_pos.cartesian.z - itrs_back.cartesian.z)

    print(f"  Position differences: dx={diff_x:.6f}, dy={diff_y:.6f}, dz={diff_z:.6f}")

    # Check if differences are small (should be < 1 mm)
    if diff_x < 1*u.mm and diff_y < 1*u.mm and diff_z < 1*u.mm:
        print("✓ Round-trip successful (differences < 1 mm)")
    else:
        print("✗ Round-trip failed (differences too large)")
        sys.exit(1)

    # Test 4: Overhead position should give Alt=90°
    print("\nTest 4: Overhead position")
    obs_itrs = location.get_itrs(time)

    # Calculate direction vector (normalized)
    import numpy as np
    obs_xyz = obs_itrs.cartesian.xyz.value
    norm = np.sqrt(np.sum(obs_xyz**2))
    direction = obs_xyz / norm

    # Add 10 km in radial direction
    distance = 10  # km
    overhead_xyz = obs_xyz + distance * direction
    overhead_itrs = ITRS(CartesianRepresentation(
        overhead_xyz[0]*u.km,
        overhead_xyz[1]*u.km,
        overhead_xyz[2]*u.km
    ), obstime=time)

    overhead_altaz = overhead_itrs.transform_to(altaz_frame)

    print(f"  Overhead position altitude: {overhead_altaz.alt:.4f}")

    # Should be very close to 90 degrees
    if abs(overhead_altaz.alt - 90*u.deg) < 0.01*u.deg:
        print("✓ Overhead position at zenith (Alt ≈ 90°)")
    else:
        print(f"✗ Overhead position not at zenith (Alt = {overhead_altaz.alt:.2f})")
        sys.exit(1)

    print("\n" + "="*60)
    print("ALL TESTS PASSED!")
    print("="*60)

except Exception as e:
    print(f"\n✗ Test failed with error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
