"""
Example: Observing a satellite using ITRS to AltAz transformations

This example demonstrates the direct ITRS<->AltAz transformation that stays
within the ITRS frame. This is particularly useful for observing nearby objects
like satellites, aircraft, or mountains where the traditional ICRS-based
transformations can be confusing due to aberration effects.
"""

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, CartesianRepresentation

# Define observer location
observer_loc = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)

# Define observation time
obs_time = Time('2020-01-01T00:00:00')

# Example 1: Satellite in low Earth orbit (approximately 400 km altitude)
# Let's position it roughly over the observer
observer_xyz = observer_loc.get_itrs(obs_time).cartesian.xyz
satellite_xyz = observer_xyz * 1.06  # Scale up to ~400km above surface

# Create ITRS coordinate for the satellite
satellite_itrs = ITRS(CartesianRepresentation(satellite_xyz), obstime=obs_time)

# Transform to AltAz to see where to point the telescope
satellite_altaz = satellite_itrs.transform_to(AltAz(location=observer_loc, obstime=obs_time))

print("Example 1: Satellite observation")
print(f"Satellite Altitude: {satellite_altaz.alt:.2f}")
print(f"Satellite Azimuth: {satellite_altaz.az:.2f}")
print(f"Satellite Distance: {satellite_altaz.distance:.0f}")
print()

# Example 2: Mountain peak observation
# Let's say we have a mountain at a specific location
mountain_loc = EarthLocation(lat=40.1*u.deg, lon=-74.1*u.deg, height=2*u.km)

# Get its ITRS coordinates
mountain_itrs = mountain_loc.get_itrs(obs_time)

# Transform to AltAz from observer's perspective
mountain_altaz = mountain_itrs.transform_to(AltAz(location=observer_loc, obstime=obs_time))

print("Example 2: Mountain peak observation")
print(f"Mountain Altitude: {mountain_altaz.alt:.2f}")
print(f"Mountain Azimuth: {mountain_altaz.az:.2f}")
print(f"Mountain Distance: {mountain_altaz.distance:.0f}")
print()

# Example 3: Round-trip transformation
# Demonstrate that the transformation is reversible
print("Example 3: Round-trip transformation")
print(f"Original satellite ITRS: {satellite_itrs.cartesian.xyz}")

# Transform to AltAz and back
satellite_roundtrip = satellite_altaz.transform_to(ITRS(obstime=obs_time))
print(f"After round-trip ITRS: {satellite_roundtrip.cartesian.xyz}")
print(f"Difference: {(satellite_itrs.cartesian - satellite_roundtrip.cartesian).norm():.3e}")
