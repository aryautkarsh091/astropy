#!/usr/bin/env python
"""
Simple standalone test script to verify the ITRS<->AltAz/HADec transformations work.
This script can be run even without a full astropy installation.
"""

import sys
import os

# Add the current directory to the path so we can import astropy
sys.path.insert(0, os.path.dirname(__file__))

try:
    import numpy as np
    print("✓ NumPy imported")

    # Try to import the basic structures we need
    from astropy import units as u
    print("✓ astropy.units imported")

    from astropy.time import Time
    print("✓ astropy.time imported")

    from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
    print("✓ Coordinate frames imported")

    # Test basic transformation
    print("\n=== Testing ITRS to AltAz transformation ===")

    # Define observer location
    loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    t = Time('2020-01-01T00:00:00')
    print(f"Observer location: lon={loc.lon}, lat={loc.lat}")
    print(f"Time: {t}")

    # Create an ITRS position
    obs_itrs = loc.get_itrs(t)
    print(f"Observer ITRS: x={obs_itrs.x:.0f}, y={obs_itrs.y:.0f}, z={obs_itrs.z:.0f}")

    # Create a position 10 km above observer
    obs_cart = obs_itrs.cartesian
    radial_unit = obs_cart / obs_cart.norm()
    overhead_cart = obs_cart + 10*u.km * radial_unit
    overhead_itrs = ITRS(overhead_cart, obstime=t)
    print(f"Target ITRS: x={overhead_itrs.x:.0f}, y={overhead_itrs.y:.0f}, z={overhead_itrs.z:.0f}")

    # Transform to AltAz
    altaz_frame = AltAz(location=loc, obstime=t)
    overhead_altaz = overhead_itrs.transform_to(altaz_frame)
    print(f"Target AltAz: az={overhead_altaz.az:.2f}, alt={overhead_altaz.alt:.2f}, distance={overhead_altaz.distance:.0f}")

    # Check if altitude is close to 90 degrees
    if abs(overhead_altaz.alt.deg - 90) < 0.5:
        print("✓ Altitude is close to 90 degrees (overhead) as expected")
    else:
        print(f"✗ WARNING: Altitude {overhead_altaz.alt.deg:.2f} is not close to 90 degrees")

    # Test round-tripping
    overhead_itrs_back = overhead_altaz.transform_to(ITRS(obstime=t))
    diff = np.linalg.norm((overhead_itrs.cartesian.xyz - overhead_itrs_back.cartesian.xyz).to(u.m).value)
    print(f"Round-trip difference: {diff:.3f} m")

    if diff < 0.01:  # Less than 1 cm
        print("✓ Round-trip transformation successful")
    else:
        print(f"✗ WARNING: Round-trip difference {diff:.3f} m is larger than expected")

    # Test ITRS to HADec
    print("\n=== Testing ITRS to HADec transformation ===")
    hadec_frame = HADec(location=loc, obstime=t)
    overhead_hadec = overhead_itrs.transform_to(hadec_frame)
    print(f"Target HADec: ha={overhead_hadec.ha:.2f}, dec={overhead_hadec.dec:.2f}, distance={overhead_hadec.distance:.0f}")

    # For overhead position, HA should be ~0 and dec should equal latitude
    if abs(overhead_hadec.ha.deg) < 0.5 and abs(overhead_hadec.dec.deg - 45) < 0.5:
        print("✓ HADec values are correct for overhead position")
    else:
        print(f"✗ WARNING: HADec values unexpected (ha={overhead_hadec.ha.deg:.2f}, dec={overhead_hadec.dec.deg:.2f})")

    # Test round-tripping
    overhead_itrs_back2 = overhead_hadec.transform_to(ITRS(obstime=t))
    diff2 = np.linalg.norm((overhead_itrs.cartesian.xyz - overhead_itrs_back2.cartesian.xyz).to(u.m).value)
    print(f"Round-trip difference: {diff2:.3f} m")

    if diff2 < 0.01:
        print("✓ Round-trip transformation successful")
    else:
        print(f"✗ WARNING: Round-trip difference {diff2:.3f} m is larger than expected")

    print("\n=== All tests completed ===")

except ImportError as e:
    print(f"✗ Import error: {e}")
    print("This is expected in a minimal environment without full dependencies.")
    sys.exit(1)
except Exception as e:
    print(f"✗ Error during testing: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
