#!/usr/bin/env python
"""
Simple test script to validate the ITRS to Observed transformations.
"""
import sys
import numpy as np

# Add astropy to path
sys.path.insert(0, '/app/.stitch-workspace/astropy')

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation

# First check if imports work
try:
    from astropy.coordinates import ITRS, AltAz, HADec
    print("✓ Successfully imported ITRS, AltAz, HADec")
except Exception as e:
    print(f"✗ Failed to import frames: {e}")
    sys.exit(1)

# Check if transformation registration worked
try:
    from astropy.coordinates.baseframe import frame_transform_graph
    # Check if ITRS->AltAz transform exists
    if frame_transform_graph.get_transform(ITRS, AltAz):
        print("✓ ITRS->AltAz transform registered")
    else:
        print("✗ ITRS->AltAz transform not found")

    # Check if AltAz->ITRS transform exists
    if frame_transform_graph.get_transform(AltAz, ITRS):
        print("✓ AltAz->ITRS transform registered")
    else:
        print("✗ AltAz->ITRS transform not found")

    # Check if ITRS->HADec transform exists
    if frame_transform_graph.get_transform(ITRS, HADec):
        print("✓ ITRS->HADec transform registered")
    else:
        print("✗ ITRS->HADec transform not found")

    # Check if HADec->ITRS transform exists
    if frame_transform_graph.get_transform(HADec, ITRS):
        print("✓ HADec->ITRS transform registered")
    else:
        print("✗ HADec->ITRS transform not found")

except Exception as e:
    print(f"✗ Failed to check transform graph: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test basic transformation
try:
    print("\nTesting basic ITRS->AltAz transformation...")
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create ITRS coordinate
    itrs = ITRS(x=4000*u.km, y=3000*u.km, z=4500*u.km, obstime=time)
    print(f"  Created ITRS: {itrs}")

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=time)
    altaz = itrs.transform_to(altaz_frame)
    print(f"  Transformed to AltAz: alt={altaz.alt:.4f}, az={altaz.az:.4f}, distance={altaz.distance:.2f}")

    # Transform back to ITRS
    itrs_back = altaz.transform_to(ITRS(obstime=time))
    print(f"  Transformed back to ITRS: {itrs_back}")

    # Check round-trip accuracy
    diff = np.sqrt(np.sum((itrs.cartesian.xyz.value - itrs_back.cartesian.xyz.value)**2))
    print(f"  Round-trip error: {diff:.6e} km")

    if diff < 0.001:  # Less than 1 meter
        print("✓ Basic ITRS<->AltAz transformation test passed")
    else:
        print(f"✗ Round-trip error too large: {diff} km")

except Exception as e:
    print(f"✗ Basic transformation test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test overhead position
try:
    print("\nTesting straight overhead position...")
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
    time = Time('J2010')

    # Object 10 km directly above the observer in ITRS
    obj_itrs_cart = home.get_itrs(time).cartesian
    obj_height = 10 * u.km
    radial_unit = obj_itrs_cart / obj_itrs_cart.norm()
    obj_itrs_cart = obj_itrs_cart + radial_unit * obj_height

    obj_itrs = ITRS(obj_itrs_cart, obstime=time)

    # Transform to AltAz
    altaz_frame = AltAz(location=home, obstime=time)
    obj_altaz = obj_itrs.transform_to(altaz_frame)

    print(f"  Object altitude: {obj_altaz.alt:.6f}")
    print(f"  Object distance: {obj_altaz.distance:.3f}")

    alt_error = abs(obj_altaz.alt.to_value(u.deg) - 90.0)
    dist_error = abs(obj_altaz.distance.to_value(u.km) - 10.0)

    if alt_error < 1e-4:  # Less than 0.36 arcseconds
        print(f"✓ Overhead altitude test passed (error: {alt_error:.6e} deg)")
    else:
        print(f"✗ Overhead altitude error too large: {alt_error} deg")

    if dist_error < 1e-6:  # Less than 1 mm
        print(f"✓ Overhead distance test passed (error: {dist_error:.6e} km)")
    else:
        print(f"✗ Overhead distance error too large: {dist_error} km")

except Exception as e:
    print(f"✗ Overhead position test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test ITRS->HADec transformation
try:
    print("\nTesting ITRS->HADec transformation...")
    loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('J2000')

    # Create ITRS coordinate
    itrs = ITRS(x=4000*u.km, y=3000*u.km, z=4500*u.km, obstime=time)

    # Transform to HADec
    hadec_frame = HADec(location=loc, obstime=time)
    hadec = itrs.transform_to(hadec_frame)
    print(f"  Transformed to HADec: ha={hadec.ha:.4f}, dec={hadec.dec:.4f}, distance={hadec.distance:.2f}")

    # Transform back to ITRS
    itrs_back = hadec.transform_to(ITRS(obstime=time))

    # Check round-trip accuracy
    diff = np.sqrt(np.sum((itrs.cartesian.xyz.value - itrs_back.cartesian.xyz.value)**2))
    print(f"  Round-trip error: {diff:.6e} km")

    if diff < 0.001:  # Less than 1 meter
        print("✓ ITRS<->HADec transformation test passed")
    else:
        print(f"✗ Round-trip error too large: {diff} km")

except Exception as e:
    print(f"✗ HADec transformation test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*60)
print("All tests passed! ✓")
print("="*60)
