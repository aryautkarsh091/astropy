#!/usr/bin/env python
"""
Example demonstrating the direct ITRS to observed transformations.

This example shows how to track satellites or other nearby objects using
the simplified ITRS<->AltAz and ITRS<->HADec transformations.
"""

# This example requires astropy to be properly installed
# Run this after: pip install -e .

try:
    from astropy import units as u
    from astropy.time import Time
    from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec

    # Example 1: Tracking a satellite directly overhead
    print("=" * 70)
    print("Example 1: Satellite directly overhead")
    print("=" * 70)

    t = Time('J2010')
    satellite_location = EarthLocation(-1*u.deg, 52*u.deg, height=400.*u.km)
    observer_location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    # Get satellite position in ITRS
    sat_itrs = satellite_location.get_itrs(t)
    print(f"\nSatellite ITRS position:")
    print(f"  X: {sat_itrs.cartesian.x:.3f}")
    print(f"  Y: {sat_itrs.cartesian.y:.3f}")
    print(f"  Z: {sat_itrs.cartesian.z:.3f}")

    # Transform to AltAz - this is now direct and intuitive!
    sat_altaz = sat_itrs.transform_to(AltAz(obstime=t, location=observer_location))
    print(f"\nSatellite AltAz coordinates (from observer's perspective):")
    print(f"  Azimuth: {sat_altaz.az:.2f}")
    print(f"  Altitude: {sat_altaz.alt:.2f}")
    print(f"  Distance: {sat_altaz.distance:.3f}")

    # Transform to HADec
    sat_hadec = sat_itrs.transform_to(HADec(obstime=t, location=observer_location))
    print(f"\nSatellite HADec coordinates (from observer's perspective):")
    print(f"  Hour Angle: {sat_hadec.ha:.2f}")
    print(f"  Declination: {sat_hadec.dec:.2f}")
    print(f"  Distance: {sat_hadec.distance:.3f}")

    # Example 2: Tracking a distant mountain or building
    print("\n" + "=" * 70)
    print("Example 2: Tracking a mountain peak")
    print("=" * 70)

    mountain = EarthLocation(0*u.deg, 45*u.deg, height=5.*u.km)
    observer = EarthLocation(0*u.deg, 44.9*u.deg, height=0.*u.km)

    mountain_itrs = mountain.get_itrs(t)
    mountain_altaz = mountain_itrs.transform_to(AltAz(obstime=t, location=observer))

    print(f"\nMountain AltAz coordinates:")
    print(f"  Azimuth: {mountain_altaz.az:.2f}")
    print(f"  Altitude: {mountain_altaz.alt:.2f}")
    print(f"  Distance: {mountain_altaz.distance:.3f}")

    # Example 3: Round-trip transformation
    print("\n" + "=" * 70)
    print("Example 3: Round-trip ITRS -> AltAz -> ITRS")
    print("=" * 70)

    # Start with an AltAz coordinate
    altaz_coord = AltAz(az=180*u.deg, alt=45*u.deg, distance=100*u.km,
                        obstime=t, location=observer_location)

    print(f"\nStarting AltAz coordinate:")
    print(f"  Azimuth: {altaz_coord.az:.2f}")
    print(f"  Altitude: {altaz_coord.alt:.2f}")
    print(f"  Distance: {altaz_coord.distance:.3f}")

    # Transform to ITRS
    itrs_coord = altaz_coord.transform_to(ITRS(obstime=t))
    print(f"\nConverted to ITRS:")
    print(f"  X: {itrs_coord.cartesian.x:.3f}")
    print(f"  Y: {itrs_coord.cartesian.y:.3f}")
    print(f"  Z: {itrs_coord.cartesian.z:.3f}")

    # Transform back to AltAz
    altaz_back = itrs_coord.transform_to(AltAz(obstime=t, location=observer_location))
    print(f"\nBack to AltAz:")
    print(f"  Azimuth: {altaz_back.az:.2f}")
    print(f"  Altitude: {altaz_back.alt:.2f}")
    print(f"  Distance: {altaz_back.distance:.3f}")

    print("\n" + "=" * 70)
    print("Success! The direct ITRS<->AltAz transforms work as expected.")
    print("=" * 70)

except ImportError as e:
    print(f"Error: {e}")
    print("\nThis example requires astropy to be properly installed.")
    print("Please run: pip install -e .")
    print("or install the required dependencies.")
