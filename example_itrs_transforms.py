#!/usr/bin/env python
"""
Example script demonstrating the direct ITRS to Observed coordinate transformations.

This shows how to use the new direct transformations for nearby objects like
satellites, aircraft, and terrestrial features.
"""

import numpy as np
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import ITRS, AltAz, HADec, EarthLocation

# Example 1: Object directly overhead
print("=" * 60)
print("Example 1: Object Directly Overhead")
print("=" * 60)

# Define observer location
observer = EarthLocation(lon=-120*u.deg, lat=40*u.deg, height=0*u.m)
obs_time = Time('2020-01-01T12:00:00')

print(f"Observer: lon={observer.lon:.2f}, lat={observer.lat:.2f}")
print(f"Time: {obs_time.iso}")

# Get observer's ITRS position
obs_itrs = observer.get_itrs(obs_time)

# Create a position 10 km directly above observer
obs_cart = obs_itrs.cartesian
radial_unit = obs_cart / obs_cart.norm()
overhead_cart = obs_cart + 10*u.km * radial_unit
overhead_itrs = ITRS(overhead_cart, obstime=obs_time)

# Transform to AltAz
altaz_frame = AltAz(location=observer, obstime=obs_time)
overhead_altaz = overhead_itrs.transform_to(altaz_frame)

print(f"\nTarget position: 10 km directly overhead")
print(f"AltAz coordinates:")
print(f"  Azimuth:  {overhead_altaz.az:.2f}")
print(f"  Altitude: {overhead_altaz.alt:.2f}")
print(f"  Distance: {overhead_altaz.distance:.2f}")

# Transform to HADec
hadec_frame = HADec(location=observer, obstime=obs_time)
overhead_hadec = overhead_itrs.transform_to(hadec_frame)

print(f"\nHADec coordinates:")
print(f"  Hour Angle:  {overhead_hadec.ha:.2f}")
print(f"  Declination: {overhead_hadec.dec:.2f}")
print(f"  Distance:    {overhead_hadec.distance:.2f}")

# Example 2: Satellite in orbit
print("\n" + "=" * 60)
print("Example 2: Satellite-like Object")
print("=" * 60)

# Earth radius
R_earth = 6378137.0 * u.m

# Create a satellite at 400 km altitude, somewhere over the equator
sat_distance = R_earth + 400*u.km
sat_lon = 30*u.deg  # 30 degrees east
sat_lat = 0*u.deg   # Equator

# Convert to ITRS Cartesian coordinates
sat_x = sat_distance * np.cos(sat_lat) * np.cos(sat_lon)
sat_y = sat_distance * np.cos(sat_lat) * np.sin(sat_lon)
sat_z = sat_distance * np.sin(sat_lat)

satellite_itrs = ITRS(x=sat_x, y=sat_y, z=sat_z, obstime=obs_time)

print(f"Satellite position: lon=30°, lat=0°, altitude=400 km")

# Observer at equator, looking east
observer2 = EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.m)
altaz_frame2 = AltAz(location=observer2, obstime=obs_time)

satellite_altaz = satellite_itrs.transform_to(altaz_frame2)

print(f"\nFrom observer at lon=0°, lat=0°:")
print(f"  Azimuth:  {satellite_altaz.az:.2f}")
print(f"  Altitude: {satellite_altaz.alt:.2f}")
print(f"  Distance: {satellite_altaz.distance.to(u.km):.0f}")

# Example 3: Round-trip transformation
print("\n" + "=" * 60)
print("Example 3: Round-trip Transformation")
print("=" * 60)

# Start with AltAz coordinates
original_altaz = AltAz(az=180*u.deg, alt=45*u.deg, distance=10*u.km,
                       location=observer, obstime=obs_time)

print(f"Original AltAz: az={original_altaz.az:.2f}, alt={original_altaz.alt:.2f}")

# Transform to ITRS
itrs_intermediate = original_altaz.transform_to(ITRS(obstime=obs_time))

print(f"ITRS (intermediate): x={itrs_intermediate.x:.0f}, y={itrs_intermediate.y:.0f}, z={itrs_intermediate.z:.0f}")

# Transform back to AltAz
final_altaz = itrs_intermediate.transform_to(altaz_frame)

print(f"Final AltAz: az={final_altaz.az:.2f}, alt={final_altaz.alt:.2f}")

# Calculate differences
az_diff = (final_altaz.az - original_altaz.az).to(u.arcsec)
alt_diff = (final_altaz.alt - original_altaz.alt).to(u.arcsec)
dist_diff = (final_altaz.distance - original_altaz.distance).to(u.mm)

print(f"\nRound-trip differences:")
print(f"  Azimuth:  {az_diff:.6f}")
print(f"  Altitude: {alt_diff:.6f}")
print(f"  Distance: {dist_diff:.6f}")

# Example 4: Multiple objects at once
print("\n" + "=" * 60)
print("Example 4: Multiple Objects (Array Operations)")
print("=" * 60)

# Create multiple objects at different altitudes
n_objects = 5
altitudes = np.linspace(10, 100, n_objects) * u.km

# All objects directly overhead
multiple_carts = obs_cart + (altitudes[:, np.newaxis] * radial_unit)
multiple_itrs = ITRS(multiple_carts, obstime=obs_time)

# Transform all at once
multiple_altaz = multiple_itrs.transform_to(altaz_frame)

print(f"Transforming {n_objects} objects simultaneously:")
print("\nAltitude (km)  |  Azimuth  |  Elevation  |  Distance (km)")
print("-" * 60)
for i in range(n_objects):
    print(f"{altitudes[i].value:8.1f}      |  {multiple_altaz.az[i]:6.2f}  |  {multiple_altaz.alt[i]:6.2f}     |  {multiple_altaz.distance[i].to(u.km).value:8.2f}")

print("\n" + "=" * 60)
print("All examples completed successfully!")
print("=" * 60)
