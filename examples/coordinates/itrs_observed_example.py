#!/usr/bin/env python
"""
Example demonstrating direct ITRS to Observed (AltAz/HADec) transformations.

This example shows how to use the direct ITRS <-> AltAz and ITRS <-> HADec
transformations for tracking satellites and other nearby objects.
"""

import warnings
warnings.filterwarnings('ignore')

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec


def main():
    print("=" * 70)
    print("Direct ITRS to Observed Transformations Example")
    print("=" * 70)
    print()

    # Define observer location (e.g., a tracking station)
    observer = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=100*u.m)
    print(f"Observer location: lat={observer.lat}, lon={observer.lon}, height={observer.height}")
    print()

    # Example 1: Satellite position in ITRS
    print("Example 1: Satellite Tracking")
    print("-" * 70)

    # Define a satellite position in ITRS (example coordinates)
    # This could be from TLE propagation or other sources
    satellite_itrs = ITRS(
        x=5000*u.km,
        y=3000*u.km,
        z=4000*u.km,
        obstime=Time('2020-01-01 12:00:00')
    )
    print(f"Satellite ITRS position: x={satellite_itrs.x}, y={satellite_itrs.y}, z={satellite_itrs.z}")

    # Transform to AltAz to get viewing angles
    satellite_altaz = satellite_itrs.transform_to(
        AltAz(obstime=satellite_itrs.obstime, location=observer)
    )
    print(f"Viewing angles from observer:")
    print(f"  Altitude: {satellite_altaz.alt:.4f}")
    print(f"  Azimuth: {satellite_altaz.az:.4f}")
    print(f"  Distance: {satellite_altaz.distance:.2f}")
    print()

    # Example 2: Object directly overhead
    print("Example 2: Object Directly Overhead")
    print("-" * 70)

    # Define a location directly above the observer
    overhead = EarthLocation(
        lat=observer.lat,
        lon=observer.lon,
        height=observer.height + 10*u.km
    )
    overhead_itrs = overhead.get_itrs(Time('2020-01-01 12:00:00'))

    # Transform to AltAz - should give alt=90°
    overhead_altaz = overhead_itrs.transform_to(
        AltAz(obstime=overhead_itrs.obstime, location=observer)
    )
    print(f"Overhead object:")
    print(f"  Altitude: {overhead_altaz.alt:.6f} (should be ~90°)")
    print(f"  Distance: {overhead_altaz.distance:.2f}")
    print()

    # Example 3: Transform to HADec
    print("Example 3: Hour Angle and Declination")
    print("-" * 70)

    # Transform the overhead object to HADec
    overhead_hadec = overhead_itrs.transform_to(
        HADec(obstime=overhead_itrs.obstime, location=observer)
    )
    print(f"Overhead object in HADec:")
    print(f"  Hour Angle: {overhead_hadec.ha:.6f} (should be ~0h)")
    print(f"  Declination: {overhead_hadec.dec:.6f} (should be ~{observer.lat})")
    print()

    # Example 4: Roundtrip transformation
    print("Example 4: Roundtrip Transformation")
    print("-" * 70)

    # Start with AltAz coordinates
    target_altaz = AltAz(
        az=45*u.deg,
        alt=30*u.deg,
        distance=1000*u.km,
        obstime=Time('2020-01-01 12:00:00'),
        location=observer
    )
    print(f"Starting AltAz: az={target_altaz.az}, alt={target_altaz.alt}")

    # Convert to ITRS
    target_itrs = target_altaz.transform_to(ITRS(obstime=target_altaz.obstime))
    print(f"ITRS position: x={target_itrs.x:.2f}, y={target_itrs.y:.2f}, z={target_itrs.z:.2f}")

    # Convert back to AltAz
    target_altaz_back = target_itrs.transform_to(
        AltAz(obstime=target_itrs.obstime, location=observer)
    )
    print(f"Back to AltAz: az={target_altaz_back.az}, alt={target_altaz_back.alt}")
    print(f"Roundtrip error: {target_altaz.separation(target_altaz_back).to(u.arcsec):.6f}")
    print()

    # Example 5: Time invariance
    print("Example 5: Time Invariance of ITRS Positions")
    print("-" * 70)
    print("ITRS positions are Earth-fixed and don't move through space.")
    print("The same ITRS position at different times gives the same result:")
    print()

    fixed_itrs = overhead_itrs  # Reuse the overhead position

    # Transform at two different times
    t1 = Time('2020-01-01 00:00:00')
    t2 = Time('2020-07-01 00:00:00')  # 6 months later

    altaz_t1 = fixed_itrs.transform_to(AltAz(obstime=t1, location=observer))
    altaz_t2 = fixed_itrs.transform_to(AltAz(obstime=t2, location=observer))

    print(f"At {t1.iso}: alt={altaz_t1.alt:.6f}, az={altaz_t1.az:.6f}")
    print(f"At {t2.iso}: alt={altaz_t2.alt:.6f}, az={altaz_t2.az:.6f}")
    print(f"Difference: {altaz_t1.separation(altaz_t2).to(u.arcsec):.6f}")
    print()
    print("The positions are identical because ITRS is Earth-fixed!")
    print()

    print("=" * 70)
    print("Examples completed successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
