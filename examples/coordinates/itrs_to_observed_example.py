"""
Example: Direct ITRS to Observed Coordinate Transformations
==============================================================

This example demonstrates the direct transformation from ITRS (International
Terrestrial Reference System) coordinates to observed coordinates (AltAz and HADec)
for nearby objects like satellites, airplanes, or terrestrial features.

The key advantage of this approach is that it stays entirely within the ITRS
frame and avoids complications with geocentric vs topocentric aberration that
arise when transforming through celestial frames like ICRS or CIRS.

This is especially useful for:
- Satellite tracking
- Airplane observation
- Line-of-sight to terrestrial objects (mountains, buildings, etc.)
- Any nearby object where the ITRS position is known
"""

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec, CartesianRepresentation

# Example 1: Satellite Tracking
# ==============================
print("Example 1: Tracking a satellite")
print("-" * 50)

# Observer location (e.g., Greenwich Observatory)
observer_location = EarthLocation(lat=51.5*u.deg, lon=0*u.deg, height=0*u.m)
observation_time = Time('2024-01-01T12:00:00')

# Satellite ITRS position (e.g., from TLE propagation)
# This represents a satellite at ~400 km altitude
satellite_x = 3000 * u.km
satellite_y = 4000 * u.km
satellite_z = 4500 * u.km
satellite_itrs = ITRS(CartesianRepresentation(x=satellite_x, y=satellite_y, z=satellite_z),
                     obstime=observation_time)

print(f"Satellite ITRS position: x={satellite_x}, y={satellite_y}, z={satellite_z}")

# Transform to AltAz to determine where to point telescope
satellite_altaz = satellite_itrs.transform_to(
    AltAz(obstime=observation_time, location=observer_location)
)

print(f"Satellite AltAz: az={satellite_altaz.az:.2f}, alt={satellite_altaz.alt:.2f}")
print(f"Distance: {satellite_altaz.distance:.2f}")
print()


# Example 2: Mountain Peak Line-of-Sight
# =======================================
print("Example 2: Line-of-sight to a mountain peak")
print("-" * 50)

# Observer at base of mountain
base_location = EarthLocation(lat=45.5*u.deg, lon=-120*u.deg, height=1000*u.m)

# Mountain peak at higher altitude
peak_location = EarthLocation(lat=45.6*u.deg, lon=-120.1*u.deg, height=3000*u.m)

obs_time = Time('2024-06-15T18:00:00')

# Get ITRS position of peak
peak_itrs = peak_location.get_itrs(obs_time)

print(f"Peak location: lat={peak_location.lat:.2f}, lon={peak_location.lon:.2f}, "
      f"height={peak_location.height:.2f}")

# Transform to AltAz from base
peak_altaz = peak_itrs.transform_to(AltAz(obstime=obs_time, location=base_location))

print(f"Peak as seen from base: az={peak_altaz.az:.2f}, alt={peak_altaz.alt:.2f}")
print(f"Distance: {peak_altaz.distance:.2f}")
print()


# Example 3: ITRS Time Invariance
# ================================
print("Example 3: ITRS coordinates are time-invariant")
print("-" * 50)

# Same ITRS position at different times
location = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=0*u.m)

itrs_pos = ITRS(CartesianRepresentation(x=2000*u.km, y=3000*u.km, z=3500*u.km),
               obstime=Time('2020-01-01T00:00:00'))

# Transform to AltAz at a specific observation time
target_time = Time('2024-07-01T12:00:00')
altaz = itrs_pos.transform_to(AltAz(obstime=target_time, location=location))

print(f"ITRS position (defined at 2020-01-01)")
print(f"Observed at {target_time.iso}")
print(f"AltAz: az={altaz.az:.2f}, alt={altaz.alt:.2f}")
print()
print("Note: The ITRS coordinates are treated as tied to the Earth,")
print("not referenced to the Solar System Barycenter. This is the correct")
print("behavior for nearby, Earth-fixed objects.")
print()


# Example 4: Round-trip transformation
# ====================================
print("Example 4: Round-trip ITRS -> AltAz -> ITRS")
print("-" * 50)

location = EarthLocation(lat=35*u.deg, lon=-120*u.deg, height=0*u.m)
obs_time = Time('2023-03-15T14:30:00')

# Original ITRS position
original_itrs = ITRS(CartesianRepresentation(x=1500*u.km, y=2500*u.km, z=3200*u.km),
                    obstime=obs_time)

print(f"Original ITRS: x={original_itrs.cartesian.x:.3f}, "
      f"y={original_itrs.cartesian.y:.3f}, z={original_itrs.cartesian.z:.3f}")

# Transform to AltAz
altaz = original_itrs.transform_to(AltAz(obstime=obs_time, location=location))
print(f"AltAz: az={altaz.az:.2f}, alt={altaz.alt:.2f}, distance={altaz.distance:.3f}")

# Transform back to ITRS
roundtrip_itrs = altaz.transform_to(ITRS(obstime=obs_time))
print(f"Round-trip ITRS: x={roundtrip_itrs.cartesian.x:.3f}, "
      f"y={roundtrip_itrs.cartesian.y:.3f}, z={roundtrip_itrs.cartesian.z:.3f}")

# Verify round-trip accuracy
import numpy as np
diff = np.sqrt(np.sum((original_itrs.cartesian.xyz - roundtrip_itrs.cartesian.xyz)**2))
print(f"Round-trip error: {diff:.2e}")
print()


# Example 5: HADec coordinates
# ===========================
print("Example 5: Using HADec (Hour Angle-Declination) coordinates")
print("-" * 50)

location = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
obs_time = Time('2024-09-21T20:00:00')

# ITRS position
itrs_pos = ITRS(CartesianRepresentation(x=1800*u.km, y=2800*u.km, z=4200*u.km),
               obstime=obs_time)

# Transform to HADec
hadec = itrs_pos.transform_to(HADec(obstime=obs_time, location=location))

print(f"ITRS position in HADec coordinates:")
print(f"  Hour Angle: {hadec.ha:.2f} = {hadec.ha.to(u.hourangle):.2f}")
print(f"  Declination: {hadec.dec:.2f}")
print(f"  Distance: {hadec.distance:.2f}")
print()

print("HADec is useful for equatorially-mounted telescopes and determining")
print("when an object transits (HA = 0).")
