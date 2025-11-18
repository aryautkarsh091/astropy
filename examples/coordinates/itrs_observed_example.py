#!/usr/bin/env python
"""
Example demonstrating the direct ITRS to Observed transformations.

This example shows how to use the new direct ITRS<->AltAz and ITRS<->HADec
transformations for tracking nearby objects like satellites, airplanes, or
mountains.

The key advantage of this approach is that it treats ITRS coordinates as
time-invariant and tied to the rotating Earth, avoiding complications with
geocentric vs topocentric aberration that arise when using the traditional
transformation path through CIRS/GCRS.
"""

from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec

# Define observer location (e.g., a ground station)
ground_station = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100*u.m)

# Define observation time
t = Time('2010-01-01T12:00:00')

# Example 1: Tracking a satellite in Low Earth Orbit (LEO)
# ---------------------------------------------------------
print("Example 1: Satellite Tracking")
print("-" * 60)

# Satellite position (400 km altitude, directly over the ground station)
satellite_location = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=400*u.km)

# Get ITRS coordinates for the satellite
satellite_itrs = satellite_location.get_itrs(t)

# Transform to AltAz (horizontal coordinates)
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=t, location=ground_station))

print(f"Satellite altitude: {satellite_altaz.alt.deg:.2f} degrees")
print(f"Satellite azimuth: {satellite_altaz.az.deg:.2f} degrees")
print(f"Distance: {satellite_altaz.distance.to(u.km):.2f}")
print()

# Example 2: Tracking a mountain peak
# ------------------------------------
print("Example 2: Mountain Peak")
print("-" * 60)

# Mountain peak location (e.g., 50 km away, 3 km altitude)
mountain = EarthLocation(lon=10.5*u.deg, lat=45.3*u.deg, height=3*u.km)

# Get ITRS coordinates
mountain_itrs = mountain.get_itrs(t)

# Transform to AltAz
mountain_altaz = mountain_itrs.transform_to(AltAz(obstime=t, location=ground_station))

print(f"Mountain altitude: {mountain_altaz.alt.deg:.2f} degrees")
print(f"Mountain azimuth: {mountain_altaz.az.deg:.2f} degrees")
print(f"Distance: {mountain_altaz.distance.to(u.km):.2f}")
print()

# Example 3: Using HADec coordinates
# -----------------------------------
print("Example 3: HADec Coordinates")
print("-" * 60)

# Same satellite, but now in HADec (Hour Angle - Declination) coordinates
satellite_hadec = satellite_itrs.transform_to(HADec(obstime=t, location=ground_station))

print(f"Hour Angle: {satellite_hadec.ha.to(u.hourangle):.4f}")
print(f"Declination: {satellite_hadec.dec.deg:.2f} degrees")
print(f"Distance: {satellite_hadec.distance.to(u.km):.2f}")
print()

# Example 4: Roundtrip transformation
# ------------------------------------
print("Example 4: Roundtrip Accuracy")
print("-" * 60)

# Transform AltAz back to ITRS
satellite_itrs_back = satellite_altaz.transform_to(ITRS(obstime=t))

# Calculate the difference
diff = (satellite_itrs.cartesian - satellite_itrs_back.cartesian).norm()
print(f"Roundtrip error: {diff.to(u.mm):.6f}")
print("(This should be very small, demonstrating the accuracy of the transformation)")
print()

# Example 5: Time invariance of ITRS
# -----------------------------------
print("Example 5: Time Invariance")
print("-" * 60)

# The same ITRS position at different times
t1 = Time('2010-01-01T12:00:00')
t2 = Time('2015-01-01T12:00:00')

# Transform the same ITRS coordinate to AltAz at different times
# The results should be very similar because ITRS coordinates are
# treated as time-invariant (tied to the Earth)
altaz_t1 = satellite_itrs.transform_to(AltAz(obstime=t1, location=ground_station))
altaz_t2 = satellite_itrs.transform_to(AltAz(obstime=t2, location=ground_station))

print(f"Altitude at {t1.iso}: {altaz_t1.alt.deg:.6f} degrees")
print(f"Altitude at {t2.iso}: {altaz_t2.alt.deg:.6f} degrees")
print(f"Difference: {abs(altaz_t1.alt.deg - altaz_t2.alt.deg):.6f} degrees")
print("(Small differences are expected due to Earth orientation changes)")
