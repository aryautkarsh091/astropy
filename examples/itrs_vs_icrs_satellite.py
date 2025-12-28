#!/usr/bin/env python
"""
Example demonstrating the difference between ICRS and ITRS paths for satellite tracking.

This script shows why the direct ITRS->AltAz transformation is more appropriate
for satellites and other nearby objects than going through ICRS.
"""
from astropy.coordinates import ITRS, ICRS, AltAz, EarthLocation, CartesianRepresentation
from astropy.time import Time
from astropy import units as u
import numpy as np


def satellite_tracking_example():
    """
    Compare ITRS->AltAz vs ICRS->AltAz for a satellite.

    For a satellite, we know its position in Earth-fixed coordinates (ITRS).
    We want to know where to point our antenna (AltAz).
    """
    print("=" * 80)
    print("Satellite Tracking Example")
    print("=" * 80)

    # Observer location (e.g., ground station)
    observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=100*u.m)
    t = Time('2020-01-01T12:00:00')

    # Satellite in a Low Earth Orbit (~500 km altitude)
    # Position from TLE propagation, given in ITRS
    satellite_itrs = ITRS(
        x=5000*u.km,
        y=3000*u.km,
        z=4000*u.km,
        obstime=t
    )

    print(f"\nSatellite position (ITRS, geocentric):")
    print(f"  X: {satellite_itrs.cartesian.x}")
    print(f"  Y: {satellite_itrs.cartesian.y}")
    print(f"  Z: {satellite_itrs.cartesian.z}")

    # Method 1: Direct ITRS -> AltAz (NEW)
    print("\n" + "-" * 80)
    print("Method 1: Direct ITRS -> AltAz transformation")
    print("-" * 80)
    altaz_from_itrs = satellite_itrs.transform_to(AltAz(location=observer, obstime=t))
    print(f"Azimuth:  {altaz_from_itrs.az:.6f}")
    print(f"Altitude: {altaz_from_itrs.alt:.6f}")
    print(f"Distance: {altaz_from_itrs.distance:.3f}")

    # Method 2: Through ICRS (OLD way, includes aberration)
    print("\n" + "-" * 80)
    print("Method 2: ITRS -> ICRS -> AltAz transformation")
    print("-" * 80)
    satellite_icrs = satellite_itrs.transform_to(ICRS())
    altaz_from_icrs = satellite_icrs.transform_to(AltAz(location=observer, obstime=t))
    print(f"Azimuth:  {altaz_from_icrs.az:.6f}")
    print(f"Altitude: {altaz_from_icrs.alt:.6f}")
    print(f"Distance: {altaz_from_icrs.distance:.3f}")

    # Show the difference
    print("\n" + "-" * 80)
    print("Difference (Method 2 - Method 1):")
    print("-" * 80)
    daz = (altaz_from_icrs.az - altaz_from_itrs.az).to(u.arcsec)
    dalt = (altaz_from_icrs.alt - altaz_from_itrs.alt).to(u.arcsec)
    ddist = (altaz_from_icrs.distance - altaz_from_itrs.distance).to(u.km)

    print(f"Azimuth:  {daz:+.3f}")
    print(f"Altitude: {dalt:+.3f}")
    print(f"Distance: {ddist:+.3f}")

    print("\nNote: The difference is due to stellar aberration being included in the")
    print("ICRS path but not in the direct ITRS path. For satellites, the ITRS path")
    print("is more appropriate since they're not distant astronomical objects.")


def straight_overhead_example():
    """
    The classic "straight overhead" problem.

    An object directly overhead should have Alt=90°, but the ICRS path
    can give slightly different results due to aberration.
    """
    print("\n\n" + "=" * 80)
    print("Straight Overhead Example")
    print("=" * 80)

    t = Time('J2010')
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.km)

    # Object 10 km directly above the observer (e.g., a balloon, drone, or aircraft)
    obj_itrs_cart = home.get_itrs(t).cartesian + CartesianRepresentation(0, 0, 10) * u.km
    obj_itrs = ITRS(obj_itrs_cart, obstime=t)

    print(f"\nObject: 10 km directly above observer")
    print(f"Observer: lat={home.lat}, lon={home.lon}")

    # Method 1: Direct ITRS -> AltAz
    print("\n" + "-" * 80)
    print("Method 1: Direct ITRS -> AltAz")
    print("-" * 80)
    aa_from_itrs = obj_itrs.transform_to(AltAz(location=home, obstime=t))
    print(f"Altitude: {aa_from_itrs.alt:.10f}")
    print(f"Azimuth:  {aa_from_itrs.az:.2f} (can be any value when at zenith)")

    # Method 2: Through ICRS
    print("\n" + "-" * 80)
    print("Method 2: ITRS -> ICRS -> AltAz")
    print("-" * 80)
    obj_icrs = obj_itrs.transform_to(ICRS())
    aa_from_icrs = obj_icrs.transform_to(AltAz(location=home, obstime=t))
    print(f"Altitude: {aa_from_icrs.alt:.10f}")
    print(f"Azimuth:  {aa_from_icrs.az:.2f}")

    # Show the difference
    print("\n" + "-" * 80)
    print("Result:")
    print("-" * 80)
    dalt = (aa_from_icrs.alt - aa_from_itrs.alt).to(u.arcsec)
    print(f"Altitude difference: {dalt:.3f}")

    if np.abs(aa_from_itrs.alt.deg - 90.0) < 1e-8:
        print("✓ Direct ITRS path: Altitude is EXACTLY 90° (as expected)")
    else:
        print(f"✗ Direct ITRS path: Altitude is {aa_from_itrs.alt.deg:.10f}° (not quite 90°)")

    if np.abs(aa_from_icrs.alt.deg - 90.0) < 1e-8:
        print("✓ ICRS path: Altitude is EXACTLY 90°")
    else:
        print(f"✗ ICRS path: Altitude is {aa_from_icrs.alt.deg:.10f}° (offset due to aberration)")


def distance_effect_example():
    """
    Show how the difference between paths changes with distance.

    For very distant objects, both paths should give similar results.
    For nearby objects, they diverge.
    """
    print("\n\n" + "=" * 80)
    print("Distance Effect Example")
    print("=" * 80)

    observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=100*u.m)
    t = Time('2020-01-01T12:00:00')

    # Direction: 45° azimuth, 30° altitude
    az = 45 * u.deg
    alt = 30 * u.deg

    print(f"\nObserver: lat={observer.lat}, lon={observer.lon}")
    print(f"Direction: Az={az}, Alt={alt}")
    print("\nTesting at different distances:\n")

    distances = [
        (10*u.km, "Balloon/Drone"),
        (500*u.km, "LEO Satellite"),
        (36000*u.km, "GEO Satellite"),
        (380000*u.km, "Moon"),
        (1*u.au, "Sun/Planet"),
        (1*u.pc, "Nearby Star"),
    ]

    for dist, description in distances:
        # Create observed position
        aa_ref = AltAz(az=az, alt=alt, distance=dist, location=observer, obstime=t)

        # Convert to ITRS
        itrs = aa_ref.transform_to(ITRS(obstime=t))

        # Convert back via ITRS path
        aa_itrs = itrs.transform_to(AltAz(location=observer, obstime=t))

        # Convert via ICRS path
        icrs = itrs.transform_to(ICRS())
        aa_icrs = icrs.transform_to(AltAz(location=observer, obstime=t))

        # Calculate difference
        daz = (aa_icrs.az - aa_itrs.az).to(u.arcsec)
        dalt = (aa_icrs.alt - aa_itrs.alt).to(u.arcsec)

        print(f"{description:20s} ({dist:>12s}): "
              f"ΔAz={daz:+8.3f}, ΔAlt={dalt:+8.3f}")

    print("\nNote: The difference decreases with distance. For satellites and nearby")
    print("objects, the ITRS path is more appropriate. For astronomical objects,")
    print("either path works, but the ICRS path includes proper aberration.")


if __name__ == '__main__':
    # Run all examples
    satellite_tracking_example()
    straight_overhead_example()
    distance_effect_example()

    print("\n" + "=" * 80)
    print("Summary")
    print("=" * 80)
    print("\nFor satellite tracking and nearby object observation:")
    print("✓ Use: ITRS -> AltAz (direct transformation)")
    print("  - Simple and intuitive")
    print("  - Geometrically correct for Earth-fixed objects")
    print("  - No inappropriate aberration corrections")
    print("\nFor astronomical observations:")
    print("✓ Use: ICRS -> AltAz (through ICRS)")
    print("  - Includes stellar aberration")
    print("  - Includes light-time effects")
    print("  - Standard for astronomy")
    print("=" * 80)
