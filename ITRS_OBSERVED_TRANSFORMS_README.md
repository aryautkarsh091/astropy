# Direct ITRS to Observed Transformations

## Overview

This feature adds direct transformations between ITRS (International Terrestrial Reference System) and observed coordinate frames (AltAz and HADec). These transformations are particularly useful for observing nearby objects like satellites, airplanes, mountains, or neighboring buildings.

## The Problem with Traditional Approaches

When observing nearby objects using the traditional celestial frame approach (ITRS -> ICRS -> AltAz), users encounter issues due to the different treatment of aberration:

1. **Geocentric aberration**: Applied to the ICRS position (based on Earth's motion around the Sun)
2. **Topocentric aberration**: Applied when converting to observed frames (based on observer's motion)

For distant celestial objects (stars, galaxies), both corrections are essentially the same. But for nearby objects (satellites, etc.), the geocentric correction is inappropriate and leads to apparently inaccurate results.

## The Solution

The new direct ITRS<->Observed transformations:

- Stay entirely within the ITRS frame
- Treat ITRS positions as time-invariant (fixed to the Earth)
- Perform pure geometric rotations between coordinate systems
- Give intuitive results: an object physically overhead appears at altitude 90°

## Usage

### Basic Example

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Define observer location
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
time = Time('2024-01-01 12:00:00')

# Satellite position in ITRS (e.g., from TLE propagation)
satellite = ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=time)

# Transform to AltAz
altaz = satellite.transform_to(AltAz(obstime=time, location=observer))
print(f"Azimuth: {altaz.az}")
print(f"Altitude: {altaz.alt}")
print(f"Distance: {altaz.distance}")
```

### Overhead Object Example

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
from astropy.time import Time
from astropy import units as u
import numpy as np

# Observer location
observer = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.km)
time = Time('2024-01-01 12:00:00')

# Create an object directly overhead (500 km above observer)
observer_itrs = observer.get_itrs(time)
distance_above = 500 * u.km

# Calculate position directly above observer
up_direction = observer_itrs.cartesian.xyz / np.sqrt(
    np.sum(observer_itrs.cartesian.xyz**2)
)
overhead_xyz = observer_itrs.cartesian.xyz + up_direction * distance_above

from astropy.coordinates import CartesianRepresentation
overhead = ITRS(CartesianRepresentation(overhead_xyz), obstime=time)

# Transform to AltAz - should be at altitude ~90°
altaz = overhead.transform_to(AltAz(obstime=time, location=observer))
print(f"Altitude: {altaz.alt:.4f}")  # Should be ~90°

# Transform to HADec - should be at HA=0, Dec=latitude
hadec = overhead.transform_to(HADec(obstime=time, location=observer))
print(f"Hour Angle: {hadec.ha:.4f}")  # Should be ~0
print(f"Declination: {hadec.dec:.4f}")  # Should be ~52°
```

### Comparison with Traditional Approach

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz, ICRS
from astropy.time import Time
from astropy import units as u

observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
time = Time('2024-01-01 12:00:00')
satellite = ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=time)

# Direct transformation (new)
altaz_direct = satellite.transform_to(AltAz(obstime=time, location=observer))

# Via ICRS (traditional)
satellite_icrs = satellite.transform_to(ICRS())
altaz_via_icrs = satellite_icrs.transform_to(AltAz(obstime=time, location=observer))

# Compare results
print(f"Direct:    Az={altaz_direct.az:.2f}, Alt={altaz_direct.alt:.2f}")
print(f"Via ICRS:  Az={altaz_via_icrs.az:.2f}, Alt={altaz_via_icrs.alt:.2f}")
print(f"Difference in altitude: {(altaz_direct.alt - altaz_via_icrs.alt).to(u.arcsec):.2f}")
```

## When to Use

### Use Direct ITRS Transformations For:
- Low Earth orbit satellites
- Aircraft
- Drones
- Terrestrial objects (mountains, buildings)
- Any object where you have Earth-fixed coordinates

### Use Traditional Celestial Frame Transformations For:
- Stars, galaxies, and distant celestial objects
- Solar system objects (planets, asteroids, comets)
- Any object where you have celestial coordinates (RA/Dec)

## Technical Details

### Coordinate Systems

**ITRS (International Terrestrial Reference System)**
- Earth-fixed coordinate system
- Rotates with the Earth
- X-axis points to 0° longitude, Y-axis to 90° E, Z-axis to North Pole

**AltAz (Altitude-Azimuth)**
- Local horizontal coordinates
- Azimuth: angle from North, increasing East
- Altitude: angle above horizon

**HADec (Hour Angle-Declination)**
- Local equatorial coordinates
- Hour Angle: angle from meridian, negative to East
- Declination: angle above celestial equator

### Transformation Approach

1. **ITRS → Observed**:
   - Subtract observer's geocentric ITRS position (→ topocentric ITRS)
   - Apply rotation matrix based on observer's geodetic latitude and longitude
   - Result is in local observed frame

2. **Observed → ITRS**:
   - Apply inverse rotation matrix
   - Add observer's geocentric ITRS position (→ geocentric ITRS)

### Important Notes

- **No refraction correction**: The transformation does not include atmospheric refraction. For refraction, set the `pressure` attribute on AltAz/HADec frames (though this is not recommended for nearby objects).

- **Time-invariant**: ITRS positions are treated as time-invariant. When transforming to an observed frame, the ITRS position is not adjusted for different obstimes.

- **No aberration**: Pure geometric transformation, appropriate for "topocentric" coordinates without stellar aberration corrections.

## Performance

The direct ITRS transformations are faster than going through celestial frames because they:
- Skip expensive aberration calculations
- Don't require ERFA astrometry context
- Use simple matrix multiplication

## References

- Issue #13319: https://github.com/astropy/astropy/issues/13319
- ITRS definition: https://www.iers.org/IERS/EN/Science/ITRS/ITRS.html
- Astropy coordinates documentation: https://docs.astropy.org/en/stable/coordinates/

## See Also

- `examples/coordinates/itrs_to_altaz_satellite.py` - Complete working example
- `test_itrs_observed_transformations.py` - Comprehensive test suite
- `test_intermediate_transformations.py::test_straight_overhead_itrs` - Simple demonstration test
