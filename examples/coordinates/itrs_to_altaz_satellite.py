"""
Example: Direct ITRS to AltAz transformation for satellite observations
========================================================================

This example demonstrates the direct ITRS<->AltAz transformation that
is useful for observing nearby objects like satellites, where the
standard ICRS-based transformations can give apparently inaccurate
results due to different treatments of aberration for geocentric vs
topocentric observers.

The key advantage of the ITRS approach is simplicity and physical
intuitiveness: an object that is physically overhead (in ITRS) will
appear at altitude 90 degrees, as expected.
"""

import numpy as np
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, ICRS

# Observer location
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
time = Time('2024-01-01 12:00:00')

# Satellite in low Earth orbit, 500 km directly overhead
# First, get the observer's ITRS position
observer_itrs = observer.get_itrs(time)

# Calculate a position 500 km directly above the observer
# The "up" direction is the radial direction from Earth center
distance_above = 500 * u.km
up_direction = observer_itrs.cartesian.xyz / np.sqrt(
    np.sum(observer_itrs.cartesian.xyz**2)
)
satellite_xyz = observer_itrs.cartesian.xyz + up_direction * distance_above

# Create the satellite ITRS coordinate
from astropy.coordinates import CartesianRepresentation
satellite_itrs = ITRS(CartesianRepresentation(satellite_xyz), obstime=time)

print("Satellite ITRS position:")
print(f"  X: {satellite_itrs.x:.1f}")
print(f"  Y: {satellite_itrs.y:.1f}")
print(f"  Z: {satellite_itrs.z:.1f}")
print()

# Method 1: Direct ITRS -> AltAz transformation (NEW)
print("Method 1: Direct ITRS -> AltAz")
aa_direct = satellite_itrs.transform_to(AltAz(obstime=time, location=observer))
print(f"  Azimuth:  {aa_direct.az:.4f}")
print(f"  Altitude: {aa_direct.alt:.4f}")
print(f"  Distance: {aa_direct.distance:.1f}")
print()

# Method 2: ITRS -> ICRS -> AltAz (OLD, shows aberration issue)
print("Method 2: ITRS -> ICRS -> AltAz")
satellite_icrs = satellite_itrs.transform_to(ICRS())
aa_via_icrs = satellite_icrs.transform_to(AltAz(obstime=time, location=observer))
print(f"  Azimuth:  {aa_via_icrs.az:.4f}")
print(f"  Altitude: {aa_via_icrs.alt:.4f}")
print(f"  Distance: {aa_via_icrs.distance:.1f}")
print()

# Show the difference
print("Difference:")
print(f"  Altitude difference: {(aa_direct.alt - aa_via_icrs.alt).to(u.arcsec):.2f}")
print()
print("For a satellite directly overhead:")
print("  - Direct method gives altitude ~90°, as physically expected")
print("  - ICRS route may give a slightly different altitude due to")
print("    the different aberration treatment for geocentric vs topocentric observers")
