"""
Example: Observing a satellite using ITRS to AltAz/HADec transformations
========================================================================

This example demonstrates the new direct ITRS<->Observed transformations
for observing satellites and other nearby objects.

Traditional ICRS<->Observed transformations include stellar aberration and
other effects appropriate for distant celestial objects, but these are
inappropriate for nearby objects like satellites, aircraft, or terrestrial
features.

The new ITRS<->Observed transformations treat ITRS coordinates as
time-invariant (fixed to the rotating Earth), making them suitable for
observing nearby objects.
"""

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec

# Define observer location (e.g., a ground station)
observer = EarthLocation(lon=-122.4*u.deg, lat=37.8*u.deg, height=100*u.m)
print(f"Observer location: {observer}")

# Observation time
obstime = Time('2024-01-15T12:00:00')
print(f"Observation time: {obstime}")

# Example 1: Satellite in known ITRS position
# ============================================
# Satellites are typically tracked in Earth-fixed (ITRS) coordinates

# Simulate a satellite position in ITRS (e.g., low Earth orbit)
satellite_itrs = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km, obstime=obstime)
print(f"\nSatellite ITRS position:")
print(f"  x={satellite_itrs.x:.1f}, y={satellite_itrs.y:.1f}, z={satellite_itrs.z:.1f}")

# Transform to AltAz to point your telescope
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=obstime, location=observer))
print(f"\nSatellite in AltAz coordinates:")
print(f"  Azimuth: {satellite_altaz.az:.2f}")
print(f"  Altitude: {satellite_altaz.alt:.2f}")
print(f"  Distance: {satellite_altaz.distance:.1f}")

# You can also transform to HADec if preferred
satellite_hadec = satellite_itrs.transform_to(HADec(obstime=obstime, location=observer))
print(f"\nSatellite in HADec coordinates:")
print(f"  Hour Angle: {satellite_hadec.ha:.2f}")
print(f"  Declination: {satellite_hadec.dec:.2f}")
print(f"  Distance: {satellite_hadec.distance:.1f}")

# Example 2: Object directly overhead
# ====================================
# Observing an object at a specific altitude above your location

# Get the ITRS position of the observer
obs_itrs = observer.get_itrs(obstime)

# Calculate the radial direction (straight up from observer)
import numpy as np
radial_direction = obs_itrs.cartesian.xyz / np.linalg.norm(obs_itrs.cartesian.xyz.value)

# Create a point 500 km directly overhead
from astropy.coordinates import CartesianRepresentation
overhead_position = CartesianRepresentation(
    obs_itrs.cartesian.xyz + radial_direction * 500 * u.km
)
overhead_itrs = ITRS(overhead_position, obstime=obstime)

# Transform to AltAz - should be at zenith (Alt ~ 90 degrees)
overhead_altaz = overhead_itrs.transform_to(AltAz(obstime=obstime, location=observer))
print(f"\n\nObject directly overhead:")
print(f"  Altitude: {overhead_altaz.alt:.4f} (should be ~90°)")
print(f"  Distance: {overhead_altaz.distance:.1f}")

# Example 3: Roundtrip verification
# ==================================
# Verify that transformations are reversible

# Start with an AltAz pointing (e.g., telescope position)
telescope_pointing = AltAz(az=180*u.deg, alt=45*u.deg, distance=1000*u.km,
                          obstime=obstime, location=observer)
print(f"\n\nTelescope pointing:")
print(f"  Az={telescope_pointing.az:.1f}, Alt={telescope_pointing.alt:.1f}")
print(f"  Distance={telescope_pointing.distance:.1f}")

# Transform to ITRS (where is this pointing in Earth-fixed coordinates?)
pointing_itrs = telescope_pointing.transform_to(ITRS(obstime=obstime))
print(f"\nPointing in ITRS:")
print(f"  x={pointing_itrs.x:.1f}, y={pointing_itrs.y:.1f}, z={pointing_itrs.z:.1f}")

# Transform back to AltAz (should match original)
pointing_altaz_roundtrip = pointing_itrs.transform_to(
    AltAz(obstime=obstime, location=observer)
)
print(f"\nRoundtrip back to AltAz:")
print(f"  Az={pointing_altaz_roundtrip.az:.1f}, Alt={pointing_altaz_roundtrip.alt:.1f}")
print(f"  Distance={pointing_altaz_roundtrip.distance:.1f}")

# Verify they match
az_diff = abs(telescope_pointing.az - pointing_altaz_roundtrip.az)
alt_diff = abs(telescope_pointing.alt - pointing_altaz_roundtrip.alt)
dist_diff = abs(telescope_pointing.distance - pointing_altaz_roundtrip.distance)

print(f"\nRoundtrip errors:")
print(f"  Azimuth: {az_diff.to(u.arcsec):.6f}")
print(f"  Altitude: {alt_diff.to(u.arcsec):.6f}")
print(f"  Distance: {dist_diff.to(u.mm):.6f}")

print("\n✅ All transformations completed successfully!")
print("\nNOTE: These ITRS<->Observed transformations are appropriate for nearby")
print("objects (satellites, aircraft, etc.) where ITRS coordinates are known.")
print("For distant celestial objects, use ICRS<->Observed transformations instead.")
