# Direct ITRS to Observed Transformations

## Overview

This document describes the implementation of direct transformations between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec) that stay within the ITRS frame and treat coordinates as time-invariant.

## Motivation

Users observing nearby objects (satellites, aircraft, buildings, mountains, etc.) have experienced recurring issues with the apparent inaccuracy of transformations to AltAz/HADec coordinates when going through celestial intermediate frames (ICRS, GCRS, CIRS). The problem stems from the confusion between geocentric and topocentric aberration corrections that are appropriate for distant celestial objects but not for nearby terrestrial targets.

The traditional transformation path (ITRS → CIRS → ICRS → CIRS → AltAz) applies:
- Light-time corrections
- Aberration corrections (annual and diurnal)
- Parallax effects relative to the solar system barycenter

These corrections are essential for astronomical observations but can be confusing or inappropriate for local objects that are effectively fixed to the rotating Earth.

## Solution

The new direct ITRS↔Observed transformations provide a simpler, more intuitive path for local objects:

```
ITRS ←→ AltAz
ITRS ←→ HADec
```

Key principles:
1. **Time-invariant treatment**: ITRS coordinates are treated as fixed to the rotating Earth
2. **Pure geometry**: Transformations are purely geometric rotations based on observer location
3. **No aberration**: No stellar aberration or light-time corrections are applied
4. **Topocentric**: Automatically handles the observer's position on Earth

## Implementation

### Files Added

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Contains transformation functions and matrix computation
   - Implements ITRS→AltAz, ITRS→HADec, AltAz→ITRS, HADec→ITRS

2. **`astropy/coordinates/tests/test_itrs_observed_transformations.py`**
   - Comprehensive test suite for the new transformations
   - Tests overhead positions, round-trips, consistency, array handling, etc.

### Files Modified

1. **`astropy/coordinates/builtin_frames/__init__.py`**
   - Added import of `itrs_observed_transforms` module

## Technical Details

### Coordinate Frame Definitions

**ITRS (International Terrestrial Reference System)**
- Geocentric Cartesian system
- Rotates with the Earth
- z-axis points to the Celestial Intermediate Pole (CIP)
- x-axis points to the intersection of equator and Greenwich meridian

**AltAz (Altitude-Azimuth)**
- Local horizontal coordinates
- Altitude: angle above horizon (0° to 90°)
- Azimuth: angle measured East from North (0° to 360°)
- Left-handed coordinate system

**HADec (Hour Angle-Declination)**
- Local equatorial coordinates
- Hour Angle: angle from local meridian, negative to East
- Declination: angle above celestial equator
- Left-handed coordinate system

### Transformation Mathematics

#### ITRS to AltAz

The transformation involves:

1. Compute topocentric ITRS vector: `r_topo = r_obj - r_observer`
2. Apply rotation matrix to convert to AltAz:

```
M_AltAz = M_flip_x × R_y(π/2 - φ) × R_z(λ)
```

Where:
- λ = observer's longitude
- φ = observer's latitude
- M_flip_x = diagonal(-1, 1, 1) to account for left-handed frame
- R_y = rotation around y-axis
- R_z = rotation around z-axis

#### ITRS to HADec

The transformation is simpler for HADec:

```
M_HADec = M_flip_y × R_z(λ)
```

Where:
- λ = observer's longitude
- M_flip_y = diagonal(1, -1, 1) to account for left-handed frame

#### Inverse Transformations

The inverse transformations (AltAz/HADec → ITRS) use the transpose of the forward matrices:

1. Apply matrix transpose to convert observed coordinates to topocentric ITRS
2. Add observer's ITRS position to get geocentric ITRS coordinates

### Time Handling

A critical aspect of this implementation is the treatment of time:

- **ITRS coordinates are treated as time-invariant** (Earth-fixed)
- The output frame's `obstime` is adopted directly
- No attempt is made to transform ITRS coordinates between different times

This avoids the problematic behavior where ITRS→ITRS transforms at different times would reference coordinates to the solar system barycenter, causing positions to drift away from Earth by millions of kilometers.

### Consistency with CIRS Path

For objects at intermediate distances, there will be small differences between:
- ITRS → AltAz (direct path, this implementation)
- ITRS → CIRS → AltAz (traditional path)

These differences are due to:
- Different aberration treatment
- Different refraction handling
- Position/velocity effects for moving objects

For nearby objects (< 1000 km), the direct ITRS path is more appropriate and intuitive.

## Usage Examples

### Basic Usage: Satellite Overhead

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u
import numpy as np

# Observer location
observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
t = Time('2020-01-01T12:00:00')

# Satellite position in ITRS (10 km directly overhead)
observer_itrs = observer.get_itrs(t)
up = observer_itrs.cartesian.xyz / np.sqrt(np.sum(observer_itrs.cartesian.xyz**2))
satellite_itrs = ITRS(observer_itrs.cartesian + 10*u.km * up, obstime=t)

# Transform to AltAz
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=t, location=observer))

print(f"Altitude: {satellite_altaz.alt}")  # Should be ~90 degrees
print(f"Azimuth: {satellite_altaz.az}")    # Undefined at zenith
```

### Round-trip Transformation

```python
# Transform ITRS → AltAz → ITRS
altaz = itrs_coord.transform_to(AltAz(obstime=t, location=observer))
itrs_back = altaz.transform_to(ITRS(obstime=t))

# Positions should match within numerical precision
assert np.allclose(itrs_coord.cartesian.xyz, itrs_back.cartesian.xyz)
```

### Array Operations

```python
# Multiple satellites at different altitudes
heights = [100, 200, 300, 400] * u.km
satellites_itrs = ITRS(
    observer_itrs.cartesian + heights[:, np.newaxis] * up,
    obstime=t
)

# Transform all at once
satellites_altaz = satellites_itrs.transform_to(AltAz(obstime=t, location=observer))
```

## Testing

The implementation includes comprehensive tests:

1. **Overhead Test**: Verifies object directly overhead appears at altitude 90°
2. **HADec Consistency**: Checks hour angle = 0 and dec = latitude for overhead objects
3. **Round-trip Tests**: ITRS → AltAz → ITRS recovers original coordinates
4. **AltAz/HADec Consistency**: Verifies conversions match ERFA formulas
5. **Time Invariance**: Confirms ITRS coordinates remain Earth-fixed
6. **Array Handling**: Tests transformations with array inputs
7. **Different Locations**: Tests various observer positions (equator, poles, etc.)
8. **Distance Preservation**: Verifies distances are correctly maintained

## Relationship to Existing Transformations

The new ITRS↔Observed transforms coexist with existing paths:

**Existing paths (still available):**
- ICRS ↔ AltAz (via CIRS)
- ICRS ↔ HADec (via CIRS)
- CIRS ↔ AltAz
- CIRS ↔ HADec

**New paths:**
- ITRS ↔ AltAz (direct)
- ITRS ↔ HADec (direct)

The transformation graph will automatically select the shortest path. For ITRS inputs, it will now use the direct path instead of going through CIRS/ICRS.

## When to Use Which Path

**Use ITRS → AltAz/HADec (new direct path) for:**
- Satellites in LEO/MEO/GEO orbits
- Aircraft and balloons
- Ground-based targets (buildings, mountains)
- Any Earth-fixed or near-Earth object
- When you want simple geometric transforms

**Use ICRS/CIRS → AltAz/HADec (traditional path) for:**
- Stars and distant celestial objects
- Planets and solar system bodies
- When you need full aberration corrections
- When matching observatory pointing models
- When refraction corrections are needed

## References

1. IERS Conventions (2010)
2. Astropy Coordinates Documentation
3. Issue #13319: "ITRS to AltAz transformation accuracy"
4. `test_straight_overhead()` in test_intermediate_transformations.py

## Future Work

Potential enhancements:
1. Add optional refraction corrections for ITRS path
2. Optimize for very high-precision applications
3. Add proper motion support for ITRS coordinates
4. Documentation examples in narrative docs
