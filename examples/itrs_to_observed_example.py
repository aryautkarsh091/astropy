"""
Example: Direct ITRS to Observed Frame Transformations
========================================================

This example demonstrates the new direct ITRS<->AltAz and ITRS<->HADec
transformations that avoid geocentric vs topocentric aberration issues.

These transformations are particularly useful for observing nearby objects
like satellites, aircraft, or terrestrial targets where the ITRS position
should be treated as time-invariant and tied to the rotating Earth.
"""

from astropy import units as u
from astropy.coordinates import ITRS, AltAz, HADec, EarthLocation
from astropy.time import Time

# Define observer location and time
observer_location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)
observation_time = Time('2020-01-01 12:00:00')

# Example 1: Satellite at a specific ITRS position
# (In practice, you'd get this from satellite tracking data)
satellite_itrs = ITRS(
    x=4000*u.km,
    y=3000*u.km,
    z=5000*u.km,
    obstime=observation_time
)

# Transform to AltAz to find where to point the telescope
satellite_altaz = satellite_itrs.transform_to(
    AltAz(obstime=observation_time, location=observer_location)
)

print("Satellite position in AltAz:")
print(f"  Azimuth: {satellite_altaz.az:.2f}")
print(f"  Altitude: {satellite_altaz.alt:.2f}")
print(f"  Distance: {satellite_altaz.distance:.2f}")

# Transform to HADec
satellite_hadec = satellite_itrs.transform_to(
    HADec(obstime=observation_time, location=observer_location)
)

print("\nSatellite position in HADec:")
print(f"  Hour Angle: {satellite_hadec.ha:.4f}")
print(f"  Declination: {satellite_hadec.dec:.2f}")
print(f"  Distance: {satellite_hadec.distance:.2f}")

# Example 2: Object directly overhead
# Create an ITRS coordinate for a point 10km above the observer
overhead_location = EarthLocation(
    lon=-1*u.deg,
    lat=52*u.deg,
    height=10*u.km
)
overhead_itrs = overhead_location.get_itrs(observation_time)

# Transform to AltAz - should give alt=90 degrees (straight up)
overhead_altaz = overhead_itrs.transform_to(
    AltAz(obstime=observation_time, location=observer_location)
)

print("\nObject directly overhead:")
print(f"  Altitude: {overhead_altaz.alt:.6f}")
print(f"  (Should be 90 degrees)")

# Example 3: Round-trip transformation
# AltAz -> ITRS -> AltAz should give back the original coordinates
original_altaz = AltAz(
    az=180*u.deg,
    alt=45*u.deg,
    distance=1000*u.km,
    obstime=observation_time,
    location=observer_location
)

itrs_intermediate = original_altaz.transform_to(ITRS(obstime=observation_time))
roundtrip_altaz = itrs_intermediate.transform_to(
    AltAz(obstime=observation_time, location=observer_location)
)

print("\nRound-trip transformation test:")
print(f"  Original Az: {original_altaz.az:.6f}")
print(f"  Round-trip Az: {roundtrip_altaz.az:.6f}")
print(f"  Original Alt: {original_altaz.alt:.6f}")
print(f"  Round-trip Alt: {roundtrip_altaz.alt:.6f}")
print(f"  Difference: {(original_altaz.az - roundtrip_altaz.az).to(u.mas):.3f} (Az)")
print(f"              {(original_altaz.alt - roundtrip_altaz.alt).to(u.mas):.3f} (Alt)")
