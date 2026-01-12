#!/usr/bin/env python
"""
Example demonstrating the direct ITRS<->AltAz/HADec transformations.

This example shows how to use the new direct transformations between ITRS
and observed frames (AltAz, HADec) that stay within the ITRS, avoiding
geocentric vs topocentric aberration issues for nearby objects.
"""

from astropy.coordinates import ITRS, AltAz, HADec, EarthLocation
from astropy.time import Time
from astropy import units as u

# Define observer location and time
observer = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
obstime = Time('2010-01-01T00:00:00')

# Example 1: Observing a satellite directly overhead
print("=" * 70)
print("Example 1: Satellite directly overhead")
print("=" * 70)

# Satellite at 10 km altitude, directly above the observer
satellite_loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)
satellite_itrs = satellite_loc.get_itrs(obstime)

# Transform to AltAz
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=obstime, location=observer))
print(f"\nSatellite position in AltAz:")
print(f"  Altitude:  {satellite_altaz.alt:.6f}")
print(f"  Azimuth:   {satellite_altaz.az:.6f}")
print(f"  Distance:  {satellite_altaz.distance.to(u.km):.3f}")

# Transform to HADec
satellite_hadec = satellite_itrs.transform_to(HADec(obstime=obstime, location=observer))
print(f"\nSatellite position in HADec:")
print(f"  Hour Angle: {satellite_hadec.ha:.6f}")
print(f"  Declination: {satellite_hadec.dec:.6f}")
print(f"  Distance:   {satellite_hadec.distance.to(u.km):.3f}")

# Example 2: Round-trip transformation
print("\n" + "=" * 70)
print("Example 2: Round-trip transformation (AltAz->ITRS->AltAz)")
print("=" * 70)

# Create an AltAz coordinate
altaz_coord = AltAz(az=45*u.deg, alt=30*u.deg, distance=100*u.km,
                    obstime=obstime, location=observer)

print(f"\nOriginal AltAz coordinate:")
print(f"  Altitude:  {altaz_coord.alt:.6f}")
print(f"  Azimuth:   {altaz_coord.az:.6f}")
print(f"  Distance:  {altaz_coord.distance.to(u.km):.3f}")

# Convert to ITRS
itrs_coord = altaz_coord.transform_to(ITRS(obstime=obstime))
print(f"\nITRS coordinate:")
print(f"  X: {itrs_coord.cartesian.x.to(u.km):.3f}")
print(f"  Y: {itrs_coord.cartesian.y.to(u.km):.3f}")
print(f"  Z: {itrs_coord.cartesian.z.to(u.km):.3f}")

# Convert back to AltAz
altaz_back = itrs_coord.transform_to(AltAz(obstime=obstime, location=observer))
print(f"\nRound-trip AltAz coordinate:")
print(f"  Altitude:  {altaz_back.alt:.6f}")
print(f"  Azimuth:   {altaz_back.az:.6f}")
print(f"  Distance:  {altaz_back.distance.to(u.km):.3f}")

# Check accuracy
alt_diff = abs(altaz_coord.alt - altaz_back.alt)
az_diff = abs(altaz_coord.az - altaz_back.az)
dist_diff = abs(altaz_coord.distance - altaz_back.distance)

print(f"\nRound-trip errors:")
print(f"  Altitude error:  {alt_diff.to(u.arcsec):.6f}")
print(f"  Azimuth error:   {az_diff.to(u.arcsec):.6f}")
print(f"  Distance error:  {dist_diff.to(u.mm):.6f}")

# Example 3: Demonstrating time-invariance
print("\n" + "=" * 70)
print("Example 3: Time-invariance of ITRS positions")
print("=" * 70)

# ITRS positions are treated as time-invariant (tied to the Earth)
# So transforming the same ITRS coordinate at different times should
# give the same local coordinates

t1 = Time('2010-01-01T00:00:00')
t2 = Time('2015-01-01T00:00:00')  # 5 years later

# Fixed location on Earth
fixed_loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)
fixed_itrs = fixed_loc.get_itrs(t1)

# Transform to AltAz at two different times
altaz_t1 = fixed_itrs.transform_to(AltAz(obstime=t1, location=observer))
altaz_t2 = fixed_itrs.transform_to(AltAz(obstime=t2, location=observer))

print(f"\nFixed ITRS position transformed to AltAz at t1 (2010):")
print(f"  Altitude:  {altaz_t1.alt:.6f}")
print(f"  Distance:  {altaz_t1.distance.to(u.km):.3f}")

print(f"\nSame ITRS position transformed to AltAz at t2 (2015):")
print(f"  Altitude:  {altaz_t2.alt:.6f}")
print(f"  Distance:  {altaz_t2.distance.to(u.km):.3f}")

print(f"\nDifference:")
print(f"  Altitude difference: {abs(altaz_t1.alt - altaz_t2.alt).to(u.arcsec):.6f}")
print(f"  Distance difference: {abs(altaz_t1.distance - altaz_t2.distance).to(u.m):.6f}")
print("\nNote: ITRS positions are treated as time-invariant, so the position")
print("remains fixed relative to the Earth's surface.")
