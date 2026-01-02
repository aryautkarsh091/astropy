#!/usr/bin/env python
"""
Demonstration script for the new ITRS<->AltAz/HADec transformations.

This script demonstrates how the new direct ITRS transformations solve
the satellite/near-Earth object observation problem described in issue #13319.

The key feature is that ITRS coordinates are treated as time-invariant,
staying tied to the rotating Earth rather than being referenced to the SSB.
"""

# This is a demonstration of what the new transforms would look like in use.
# It cannot run without the full astropy installation, but shows the API.

print("""
==========================================================================
Direct ITRS to Observed Transformations - Demonstration
==========================================================================

This new feature provides direct transformations between ITRS and observed
frames (AltAz, HADec) that stay entirely within the ITRS reference frame.

Key benefits:
1. Treats ITRS positions as time-invariant (Earth-fixed)
2. Avoids the SSB reference problem with ITRS->ITRS transforms
3. Perfect for satellites, airplanes, buildings, and other near-Earth objects
4. More intuitive and accurate for topocentric observations

Example usage:
--------------

from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
from astropy.time import Time
from astropy import units as u

# Observer location
location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)

# Time of observation
obstime = Time('J2010')

# Create a satellite position in ITRS (e.g., ISS)
# ITRS coordinates are Earth-fixed, so they represent a position
# relative to the rotating Earth
satellite_itrs = ITRS(
    x=6500*u.km,   # Near Earth orbit
    y=1000*u.km,
    z=2000*u.km,
    obstime=obstime
)

# Transform directly to AltAz
# This transformation:
# 1. Computes topocentric ITRS position (satellite - observer)
# 2. Applies rotation to convert to local horizontal coordinates
# 3. Treats ITRS position as Earth-fixed (time-invariant)
satellite_altaz = satellite_itrs.transform_to(
    AltAz(obstime=obstime, location=location)
)

# Transform directly to HADec
satellite_hadec = satellite_itrs.transform_to(
    HADec(obstime=obstime, location=location)
)

# The transformations round-trip correctly
satellite_back = satellite_altaz.transform_to(ITRS(obstime=obstime))
# satellite_back will match satellite_itrs

print(f"Satellite AltAz: Az={satellite_altaz.az}, Alt={satellite_altaz.alt}")
print(f"Satellite HADec: HA={satellite_hadec.ha}, Dec={satellite_hadec.dec}")

# Key feature: ITRS coordinates are treated as time-invariant
# If we transform the same ITRS position to AltAz at different times,
# we get the same result (because the position is Earth-fixed)
satellite_altaz_later = satellite_itrs.transform_to(
    AltAz(obstime=Time('J2015'), location=location)
)
# satellite_altaz_later will equal satellite_altaz
# (same Az, Alt, distance)


Comparison with previous approach:
----------------------------------

Previously, to observe a satellite accurately, users had to:
1. Go through GCRS or CIRS as intermediates
2. Carefully handle topocentric vs geocentric aberration
3. Use the non-intuitive approach from test_straight_overhead()

Now, the direct ITRS->AltAz/HADec transforms:
1. Work directly without intermediate frames
2. Handle topocentric positions correctly
3. Are much more intuitive for near-Earth objects


Test case: Object straight overhead
-----------------------------------

# An object directly above the observer in ITRS
# should appear at Alt=90° in AltAz

location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
obstime = Time('J2010')

# Get observer's ITRS position
observer_itrs = location.get_itrs(obstime)

# Create object 10 km straight up
radial_vector = observer_itrs.cartesian / observer_itrs.cartesian.norm()
object_itrs = ITRS(
    observer_itrs.cartesian + radial_vector * 10*u.km,
    obstime=obstime
)

# Transform to AltAz
object_altaz = object_itrs.transform_to(AltAz(obstime=obstime, location=location))

# Result: object_altaz.alt ≈ 90°  (exactly, to numerical precision)


Implementation details:
----------------------

The transformation uses simple rotation matrices:

For ITRS -> AltAz:
  mat = minus_x @ Ry(90° - lat) @ Rz(lon)
  where minus_x flips x-axis (AltAz is left-handed)

For ITRS -> HADec:
  mat = minus_y @ Rz(lon)
  where minus_y flips y-axis (HADec is left-handed)

The inverse transforms use the matrix transpose (rotation matrices
are orthogonal).

No time-dependent corrections are applied - ITRS positions are
treated as Earth-fixed, which is appropriate for terrestrial and
near-Earth objects.

==========================================================================
""")
