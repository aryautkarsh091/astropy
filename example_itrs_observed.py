#!/usr/bin/env python
"""
Example demonstrating the direct ITRS to Observed transformations.

This example shows how to use the new direct transformation path
between ITRS and observed frames (AltAz, HADec) for nearby objects.
"""

from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec, CIRS
from astropy.time import Time
from astropy import units as u
import numpy as np


def example_overhead_object():
    """
    Example 1: Object directly overhead

    This demonstrates the simplification compared to the old approach.
    Previously, one would need to manually construct topocentric CIRS
    coordinates. Now it's a direct transformation.
    """
    print("=" * 70)
    print("Example 1: Object Directly Overhead")
    print("=" * 70)

    # Observer location
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
    time = Time('J2010')

    # Object 10 km directly above the observer in ITRS
    # Get observer position in ITRS
    home_itrs = home.get_itrs(time)

    # Add 10 km radially outward
    obj_height = 10 * u.km
    radial_direction = home_itrs.cartesian.xyz / np.linalg.norm(home_itrs.cartesian.xyz)
    obj_position = home_itrs.cartesian.xyz + radial_direction * obj_height.to(u.km).value

    # Create ITRS coordinate for the object
    obj_itrs = ITRS(
        x=obj_position[0] * u.km,
        y=obj_position[1] * u.km,
        z=obj_position[2] * u.km,
        obstime=time
    )

    # NEW APPROACH: Direct transformation to AltAz
    obj_altaz = obj_itrs.transform_to(AltAz(location=home, obstime=time))

    print(f"\nDirect ITRS → AltAz transformation:")
    print(f"  Altitude: {obj_altaz.alt:.6f}")
    print(f"  Azimuth: {obj_altaz.az:.6f}")
    print(f"  Distance: {obj_altaz.distance:.3f}")
    print(f"\n  Expected: Alt = 90°, Distance = 10 km")

    # Also show HADec
    obj_hadec = obj_itrs.transform_to(HADec(location=home, obstime=time))
    print(f"\nDirect ITRS → HADec transformation:")
    print(f"  Hour Angle: {obj_hadec.ha:.6f}")
    print(f"  Declination: {obj_hadec.dec:.6f}")
    print(f"  Distance: {obj_hadec.distance:.3f}")
    print(f"\n  Expected: HA = 0°, Dec = 52° (observer latitude)")


def example_satellite():
    """
    Example 2: Satellite tracking

    For a satellite with known ITRS position (e.g., from TLE propagation),
    get the observed AltAz coordinates.
    """
    print("\n" + "=" * 70)
    print("Example 2: Satellite Tracking")
    print("=" * 70)

    # Ground station
    station = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
    time = Time('2020-01-01 12:00:00')

    # Satellite position in ITRS (example values)
    # In practice, this would come from TLE propagation
    sat_itrs = ITRS(x=4000*u.km, y=3000*u.km, z=4500*u.km, obstime=time)

    # Direct transformation to AltAz
    sat_altaz = sat_itrs.transform_to(AltAz(location=station, obstime=time))

    print(f"\nSatellite position in ITRS:")
    print(f"  X: {sat_itrs.x:.1f}")
    print(f"  Y: {sat_itrs.y:.1f}")
    print(f"  Z: {sat_itrs.z:.1f}")

    print(f"\nSatellite in observer's AltAz frame:")
    print(f"  Azimuth: {sat_altaz.az:.2f}")
    print(f"  Altitude: {sat_altaz.alt:.2f}")
    print(f"  Distance: {sat_altaz.distance:.1f}")


def example_round_trip():
    """
    Example 3: Round-trip transformation

    Verify that transformations are reversible with high precision.
    """
    print("\n" + "=" * 70)
    print("Example 3: Round-Trip Verification")
    print("=" * 70)

    loc = EarthLocation(lat=30*u.deg, lon=-90*u.deg, height=50*u.m)
    time = Time('J2000')

    # Original ITRS coordinate
    itrs_original = ITRS(x=5000*u.km, y=2000*u.km, z=3000*u.km, obstime=time)

    print(f"\nOriginal ITRS position:")
    print(f"  X: {itrs_original.x:.3f}")
    print(f"  Y: {itrs_original.y:.3f}")
    print(f"  Z: {itrs_original.z:.3f}")

    # Transform to AltAz
    altaz = itrs_original.transform_to(AltAz(location=loc, obstime=time))
    print(f"\nTransformed to AltAz:")
    print(f"  Azimuth: {altaz.az:.6f}")
    print(f"  Altitude: {altaz.alt:.6f}")
    print(f"  Distance: {altaz.distance:.3f}")

    # Transform back to ITRS
    itrs_roundtrip = altaz.transform_to(ITRS(obstime=time))
    print(f"\nRound-trip back to ITRS:")
    print(f"  X: {itrs_roundtrip.x:.3f}")
    print(f"  Y: {itrs_roundtrip.y:.3f}")
    print(f"  Z: {itrs_roundtrip.z:.3f}")

    # Calculate error
    dx = (itrs_original.x - itrs_roundtrip.x).to(u.mm)
    dy = (itrs_original.y - itrs_roundtrip.y).to(u.mm)
    dz = (itrs_original.z - itrs_roundtrip.z).to(u.mm)
    total_error = np.sqrt(dx**2 + dy**2 + dz**2)

    print(f"\nRound-trip error:")
    print(f"  ΔX: {dx:.6f}")
    print(f"  ΔY: {dy:.6f}")
    print(f"  ΔZ: {dz:.6f}")
    print(f"  Total: {total_error:.6f}")


def example_comparison_with_cirs():
    """
    Example 4: Comparison with CIRS-based transformation

    Show the difference between the direct ITRS path and going through CIRS.
    For nearby objects, the direct path is more appropriate.
    """
    print("\n" + "=" * 70)
    print("Example 4: Comparison with CIRS Path")
    print("=" * 70)

    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
    time = Time('J2010')

    # Object 500 km above observer (like a satellite)
    home_itrs = home.get_itrs(time)
    sat_height = 500 * u.km
    radial_direction = home_itrs.cartesian.xyz / np.linalg.norm(home_itrs.cartesian.xyz)
    sat_position = home_itrs.cartesian.xyz + radial_direction * sat_height.to(u.km).value

    sat_itrs = ITRS(
        x=sat_position[0] * u.km,
        y=sat_position[1] * u.km,
        z=sat_position[2] * u.km,
        obstime=time
    )

    # Direct ITRS → AltAz path
    sat_altaz_direct = sat_itrs.transform_to(AltAz(location=home, obstime=time))

    # Via CIRS path: ITRS → CIRS → AltAz
    sat_cirs = sat_itrs.transform_to(CIRS(obstime=time, location=home))
    sat_altaz_via_cirs = sat_cirs.transform_to(AltAz(location=home, obstime=time))

    print(f"\nSatellite 500 km overhead:")
    print(f"\nDirect ITRS → AltAz:")
    print(f"  Altitude: {sat_altaz_direct.alt:.6f}")
    print(f"  Distance: {sat_altaz_direct.distance:.3f}")

    print(f"\nVia CIRS (ITRS → CIRS → AltAz):")
    print(f"  Altitude: {sat_altaz_via_cirs.alt:.6f}")
    print(f"  Distance: {sat_altaz_via_cirs.distance:.3f}")

    print(f"\nDifference:")
    alt_diff = (sat_altaz_direct.alt - sat_altaz_via_cirs.alt).to(u.arcsec)
    dist_diff = (sat_altaz_direct.distance - sat_altaz_via_cirs.distance).to(u.m)
    print(f"  Altitude difference: {alt_diff:.3f}")
    print(f"  Distance difference: {dist_diff:.3f}")
    print(f"\nNote: For overhead nearby objects, direct path gives altitude closer to 90°")


if __name__ == '__main__':
    example_overhead_object()
    example_satellite()
    example_round_trip()
    example_comparison_with_cirs()

    print("\n" + "=" * 70)
    print("All examples completed successfully!")
    print("=" * 70)
