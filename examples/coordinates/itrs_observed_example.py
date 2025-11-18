#!/usr/bin/env python
"""
Example demonstrating the direct ITRS to Observed transformations.

This example shows how to use the new direct ITRS<->AltAz and ITRS<->HADec
transformations for observing nearby objects like satellites, which stay
entirely within the ITRS frame and avoid confusing aberration corrections.
"""

from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
from astropy.time import Time
from astropy import units as u


def main():
    print("=" * 70)
    print("Direct ITRS to Observed Transformations Example")
    print("=" * 70)
    print()

    # Define observation time and location
    obstime = Time('2010-01-01T00:00:00')
    observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

    print(f"Observer location: lon={observer.lon}, lat={observer.lat}, height={observer.height}")
    print(f"Observation time: {obstime.iso}")
    print()

    # Example 1: Satellite directly overhead
    print("-" * 70)
    print("Example 1: Satellite directly overhead at 400 km altitude")
    print("-" * 70)

    satellite_location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=400*u.km)
    itrs_satellite = satellite_location.get_itrs(obstime)

    print(f"Satellite ITRS position: {itrs_satellite.cartesian}")
    print()

    # Transform to AltAz
    altaz = itrs_satellite.transform_to(AltAz(obstime=obstime, location=observer))
    print(f"AltAz coordinates:")
    print(f"  Altitude: {altaz.alt:.6f}")
    print(f"  Azimuth: {altaz.az:.6f}")
    print(f"  Distance: {altaz.distance:.3f}")
    print()

    # Transform to HADec
    hadec = itrs_satellite.transform_to(HADec(obstime=obstime, location=observer))
    print(f"HADec coordinates:")
    print(f"  Hour Angle: {hadec.ha:.6f}")
    print(f"  Declination: {hadec.dec:.6f}")
    print(f"  Distance: {hadec.distance:.3f}")
    print()

    # Example 2: Aircraft at lower altitude
    print("-" * 70)
    print("Example 2: Aircraft at 10 km altitude, slightly to the East")
    print("-" * 70)

    aircraft_location = EarthLocation(lon=0*u.deg, lat=52*u.deg, height=10*u.km)
    itrs_aircraft = aircraft_location.get_itrs(obstime)

    print(f"Aircraft ITRS position: {itrs_aircraft.cartesian}")
    print()

    # Transform to AltAz
    altaz = itrs_aircraft.transform_to(AltAz(obstime=obstime, location=observer))
    print(f"AltAz coordinates:")
    print(f"  Altitude: {altaz.alt:.6f}")
    print(f"  Azimuth: {altaz.az:.6f}")
    print(f"  Distance: {altaz.distance:.3f}")
    print()

    # Example 3: Round-trip transformation
    print("-" * 70)
    print("Example 3: Round-trip transformation verification")
    print("-" * 70)

    # Start with an arbitrary ITRS position
    from astropy.coordinates import CartesianRepresentation
    itrs_original = ITRS(
        CartesianRepresentation(x=3980*u.km, y=100*u.km, z=5000*u.km),
        obstime=obstime
    )

    print(f"Original ITRS: {itrs_original.cartesian}")

    # Transform to AltAz and back
    altaz = itrs_original.transform_to(AltAz(obstime=obstime, location=observer))
    itrs_back = altaz.transform_to(ITRS(obstime=obstime))

    print(f"After ITRS -> AltAz -> ITRS: {itrs_back.cartesian}")

    # Check difference
    diff = (itrs_back.cartesian.xyz - itrs_original.cartesian.xyz).to(u.mm)
    print(f"Difference: {diff}")
    print(f"Max difference: {abs(diff).max():.6f}")
    print()

    print("=" * 70)
    print("All examples completed successfully!")
    print("=" * 70)


if __name__ == '__main__':
    main()
