#!/usr/bin/env python
"""
Example: Direct ITRS to Observed Transformations for Satellite Tracking

This example demonstrates how to use the new direct ITRS to AltAz/HADec
transformations for tracking a satellite. This approach is more accurate
and intuitive for nearby objects compared to going through inertial frames.
"""

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
from astropy.coordinates.representation import CartesianRepresentation
import numpy as np


def main():
    print("=" * 70)
    print("Direct ITRS to Observed Transformations Example")
    print("=" * 70)

    # Define observer location (e.g., Mauna Kea Observatory)
    observer = EarthLocation(
        lat=19.8207*u.deg,
        lon=-155.4681*u.deg,
        height=4205*u.m
    )
    print(f"\nObserver location: {observer.geodetic}")

    # Define observation time
    time = Time('2024-06-15 03:30:00', scale='utc')
    print(f"Observation time: {time.iso}")

    # Example 1: ISS-like satellite in ITRS coordinates
    print("\n" + "-" * 70)
    print("Example 1: Tracking a satellite (ISS-like orbit)")
    print("-" * 70)

    # ISS-like orbital parameters (approximate)
    orbital_radius = 6778 * u.km  # ~400 km altitude
    # Create a position in ITRS (simplified - not actual ISS position)
    satellite_itrs = ITRS(
        CartesianRepresentation(
            x=orbital_radius * np.cos(30*u.deg).value,
            y=orbital_radius * np.sin(30*u.deg).value,
            z=orbital_radius * np.sin(20*u.deg).value
        ),
        obstime=time
    )

    print(f"\nSatellite ITRS position:")
    print(f"  X: {satellite_itrs.cartesian.x:.2f}")
    print(f"  Y: {satellite_itrs.cartesian.y:.2f}")
    print(f"  Z: {satellite_itrs.cartesian.z:.2f}")

    # Transform to AltAz for pointing telescope
    altaz = satellite_itrs.transform_to(AltAz(obstime=time, location=observer))

    print(f"\nSatellite as seen from observer:")
    print(f"  Azimuth:   {altaz.az:.2f}")
    print(f"  Altitude:  {altaz.alt:.2f}")
    print(f"  Distance:  {altaz.distance:.2f}")
    print(f"  Airmass:   {altaz.secz:.2f}")

    # Also show in HADec coordinates
    hadec = satellite_itrs.transform_to(HADec(obstime=time, location=observer))

    print(f"\nSatellite in Hour Angle / Declination:")
    print(f"  Hour Angle:  {hadec.ha:.2f}")
    print(f"  Declination: {hadec.dec:.2f}")
    print(f"  Distance:    {hadec.distance:.2f}")

    # Example 2: Aircraft tracking
    print("\n" + "-" * 70)
    print("Example 2: Tracking an aircraft")
    print("-" * 70)

    # Aircraft at cruising altitude, 100 km away horizontally
    aircraft_altitude = 11 * u.km  # ~36,000 feet
    horizontal_distance = 100 * u.km

    # Calculate ITRS position relative to observer
    obs_itrs = observer.get_itrs(time)

    # Direction: approximately 45° azimuth from observer
    # This is a simplified calculation - real aircraft tracking would be more complex
    local_north = np.array([0, 0, 1])
    local_east = np.array([1, 0, 0])

    # Rough topocentric offset
    offset = CartesianRepresentation(
        x=horizontal_distance * np.sin(45*u.deg),
        y=horizontal_distance * np.cos(45*u.deg),
        z=aircraft_altitude
    )

    # Note: This is a simplified example. Real applications would need proper
    # local tangent plane calculations.

    aircraft_itrs = ITRS(
        obs_itrs.cartesian + offset,
        obstime=time
    )

    print(f"\nAircraft ITRS position:")
    print(f"  X: {aircraft_itrs.cartesian.x:.2f}")
    print(f"  Y: {aircraft_itrs.cartesian.y:.2f}")
    print(f"  Z: {aircraft_itrs.cartesian.z:.2f}")

    aircraft_altaz = aircraft_itrs.transform_to(AltAz(obstime=time, location=observer))

    print(f"\nAircraft as seen from observer:")
    print(f"  Azimuth:  {aircraft_altaz.az:.2f}")
    print(f"  Altitude: {aircraft_altaz.alt:.2f}")
    print(f"  Distance: {aircraft_altaz.distance:.2f}")

    # Example 3: Multiple satellites (batch processing)
    print("\n" + "-" * 70)
    print("Example 3: Tracking multiple satellites at once")
    print("-" * 70)

    # Create a constellation of satellites (e.g., Starlink-like)
    n_satellites = 5
    orbital_radius = 6928 * u.km  # ~550 km altitude

    # Distribute satellites around an orbital plane
    angles = np.linspace(0, 360, n_satellites, endpoint=False) * u.deg

    satellites_x = orbital_radius * np.cos(angles)
    satellites_y = orbital_radius * np.sin(angles)
    satellites_z = orbital_radius * np.sin(53*u.deg)  # Starlink-like inclination

    satellites_itrs = ITRS(
        CartesianRepresentation(satellites_x, satellites_y, satellites_z),
        obstime=time
    )

    print(f"\nTracking {n_satellites} satellites:")

    satellites_altaz = satellites_itrs.transform_to(AltAz(obstime=time, location=observer))

    for i in range(n_satellites):
        visible = satellites_altaz.alt[i] > 0*u.deg
        status = "VISIBLE" if visible else "below horizon"
        print(f"  Satellite {i+1}: az={satellites_altaz.az[i]:6.1f}, "
              f"alt={satellites_altaz.alt[i]:+6.1f}, "
              f"dist={satellites_altaz.distance[i]:7.1f} - {status}")

    # Example 4: Round-trip verification
    print("\n" + "-" * 70)
    print("Example 4: Round-trip transformation verification")
    print("-" * 70)

    # Start with an observation in AltAz
    observation = AltAz(
        az=135*u.deg,
        alt=45*u.deg,
        distance=800*u.km,
        obstime=time,
        location=observer
    )

    print(f"\nOriginal observation:")
    print(f"  Azimuth:  {observation.az:.4f}")
    print(f"  Altitude: {observation.alt:.4f}")
    print(f"  Distance: {observation.distance:.4f}")

    # Transform to ITRS
    observation_itrs = observation.transform_to(ITRS(obstime=time))

    print(f"\nConverted to ITRS:")
    print(f"  X: {observation_itrs.cartesian.x:.4f}")
    print(f"  Y: {observation_itrs.cartesian.y:.4f}")
    print(f"  Z: {observation_itrs.cartesian.z:.4f}")

    # Transform back to AltAz
    observation_back = observation_itrs.transform_to(AltAz(obstime=time, location=observer))

    print(f"\nRound-trip back to AltAz:")
    print(f"  Azimuth:  {observation_back.az:.4f}")
    print(f"  Altitude: {observation_back.alt:.4f}")
    print(f"  Distance: {observation_back.distance:.4f}")

    # Calculate differences
    az_diff = abs(observation.az - observation_back.az).to(u.marcsec)
    alt_diff = abs(observation.alt - observation_back.alt).to(u.marcsec)
    dist_diff = abs(observation.distance - observation_back.distance).to(u.mm)

    print(f"\nRound-trip differences:")
    print(f"  Azimuth:  {az_diff:.2f} (should be ~0)")
    print(f"  Altitude: {alt_diff:.2f} (should be ~0)")
    print(f"  Distance: {dist_diff:.2f} (should be ~0)")

    if az_diff < 1*u.marcsec and alt_diff < 1*u.marcsec and dist_diff < 1*u.mm:
        print("\n✓ Round-trip verification PASSED!")
    else:
        print("\n✗ Round-trip verification FAILED!")

    print("\n" + "=" * 70)
    print("Example completed successfully!")
    print("=" * 70)


if __name__ == '__main__':
    main()
