# Direct ITRS to Observed Transformations

## Overview

This implementation adds direct transformation paths between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec) that stay entirely within the ITRS frame. This approach is more intuitive and appropriate for nearby objects like satellites, aircraft, or terrestrial features.

## Motivation

Previously, transforming from ITRS to AltAz/HADec would go through intermediate inertial frames (like GCRS or CIRS), which include aberration corrections appropriate for distant celestial objects. However, for nearby Earth-orbiting objects, this creates problems:

1. **Geocentric vs. Topocentric Aberration**: The standard path includes aberration corrections that are inappropriate for nearby objects.
2. **ITRS Time-Invariance**: ITRS coordinates should be tied to the rotating Earth, but going through SSB-referenced frames causes positions to drift with Earth's orbit.
3. **Non-intuitive Workarounds**: Users had to employ complex workarounds (like `test_straight_overhead()`) to get correct results.

## Implementation

### Files Created

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Contains the direct transformation functions
   - Implements `itrs_to_observed()` and `observed_to_itrs()`
   - Includes helper function `itrs_to_observed_mat()` for rotation matrices

2. **`astropy/coordinates/tests/test_itrs_observed.py`**
   - Comprehensive test suite for the new transformations
   - Tests include: round-tripping, overhead positions, multiple positions, time-invariance, etc.

3. **Modified `astropy/coordinates/builtin_frames/__init__.py`**
   - Added import for `itrs_observed_transforms` module

## Key Features

### 1. Time-Invariant ITRS Coordinates

ITRS coordinates are treated as time-invariant. When transforming from ITRS to an observed frame, the obstime of the output frame is simply adopted. This prevents the nonsensical behavior where ITRS positions would drift away from Earth in its orbit.

```python
# Example: A satellite position in ITRS
satellite_itrs = ITRS(x=7000*u.km, y=0*u.km, z=0*u.km, obstime=time1)

# Transform to AltAz at different times - the ITRS position stays fixed to Earth
altaz_now = satellite_itrs.transform_to(AltAz(obstime=time1, location=observer))
altaz_later = satellite_itrs.transform_to(AltAz(obstime=time2, location=observer))
# The satellite's distance from observer is preserved, not affected by Earth's orbit
```

### 2. Direct Rotation Matrices

The transformations use simple rotation matrices that account for:
- Observer's geodetic longitude and latitude
- The left-handed nature of AltAz and HADec coordinate systems
- Topocentric offset from observer location

### 3. Accurate for Nearby Objects

This approach is ideal for:
- Satellites (LEO, MEO, GEO)
- Aircraft
- Balloons
- Terrestrial features (mountains, buildings)
- Any object where distance from Earth is small compared to AU

## Usage Examples

### Example 1: Satellite Overhead

```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Observer location
observer = EarthLocation(lat=40*u.deg, lon=-105*u.deg, height=1500*u.m)
time = Time('2024-01-15 12:00:00')

# Satellite position in ITRS (geocentric)
satellite = ITRS(x=6500*u.km, y=1000*u.km, z=2000*u.km, obstime=time)

# Transform to AltAz for the observer
altaz = satellite.transform_to(AltAz(obstime=time, location=observer))

print(f"Satellite azimuth: {altaz.az:.2f}")
print(f"Satellite altitude: {altaz.alt:.2f}")
print(f"Satellite distance: {altaz.distance:.2f}")
```

### Example 2: Round-Trip Transformation

```python
# Start with an AltAz observation
observation = AltAz(az=45*u.deg, alt=30*u.deg, distance=500*u.km,
                    obstime=time, location=observer)

# Convert to ITRS (Earth-fixed coordinates)
itrs = observation.transform_to(ITRS(obstime=time))

# Convert back to AltAz
observation_back = itrs.transform_to(AltAz(obstime=time, location=observer))

# Should match original observation
assert observation.az == observation_back.az
assert observation.alt == observation_back.alt
assert observation.distance == observation_back.distance
```

### Example 3: HADec Transformation

```python
from astropy.coordinates import HADec

# Transform to Hour Angle / Declination
hadec = satellite.transform_to(HADec(obstime=time, location=observer))

print(f"Hour Angle: {hadec.ha:.2f}")
print(f"Declination: {hadec.dec:.2f}")
print(f"Distance: {hadec.distance:.2f}")
```

### Example 4: Multiple Observer Locations

```python
# Same satellite observed from different locations
observer1 = EarthLocation(lat=0*u.deg, lon=0*u.deg)
observer2 = EarthLocation(lat=45*u.deg, lon=90*u.deg)

altaz1 = satellite.transform_to(AltAz(obstime=time, location=observer1))
altaz2 = satellite.transform_to(AltAz(obstime=time, location=observer2))

# Different Az/Alt from different locations
print(f"Observer 1 sees: az={altaz1.az:.1f}, alt={altaz1.alt:.1f}")
print(f"Observer 2 sees: az={altaz2.az:.1f}, alt={altaz2.alt:.1f}")
```

## Technical Details

### Transformation Matrices

#### ITRS to AltAz

The transformation involves:
1. Topocentric offset: subtract observer's ITRS position
2. Rotation by longitude around Z-axis
3. Rotation by (90° - latitude) around Y-axis
4. Left-hand conversion (negate X-axis)

#### ITRS to HADec

The transformation involves:
1. Topocentric offset: subtract observer's ITRS position
2. Rotation by longitude around Z-axis
3. Left-hand conversion (negate Y-axis)

### Coordinate Systems

- **ITRS**: Right-handed, Earth-fixed, origin at geocenter
- **AltAz**: Left-handed, horizon-based, origin at observer
  - Azimuth: 0° = North, 90° = East, measured clockwise
  - Altitude: 0° = horizon, 90° = zenith
- **HADec**: Left-handed, equatorial-based, origin at observer
  - Hour Angle: 0° = meridian, increases westward
  - Declination: 0° = celestial equator, positive northward

## Differences from CIRS Path

The traditional path ITRS → CIRS → AltAz includes:
- Aberration corrections (inappropriate for nearby objects)
- Precession and nutation (unnecessary for short timescales)
- Earth orientation parameters (already in ITRS)

The direct path ITRS → AltAz:
- Stays in Earth-fixed frame
- Simple geometric transformations only
- Appropriate for nearby objects
- Faster computation

## Testing

The test suite (`test_itrs_observed.py`) includes:

1. **Basic transformations**: ITRS to AltAz and HADec
2. **Round-trip tests**: Verify transformations are reversible
3. **Overhead positions**: Points directly above observer should give Alt=90° or HA=0°
4. **Multiple positions**: Array handling
5. **Time invariance**: ITRS positions don't drift with Earth's orbit
6. **Different locations**: Same ITRS position gives different observed coordinates
7. **Representation types**: UnitSpherical, Spherical, Cartesian

## Notes and Caveats

1. **No Refraction**: The current implementation does not include atmospheric refraction. This is consistent with the default behavior of AltAz and HADec frames (pressure=0).

2. **Time-Invariance**: By design, ITRS coordinates are treated as time-invariant. This is correct for Earth-fixed objects but means you cannot use ITRS->ITRS transforms to track moving objects over time (use GCRS or TEME for that).

3. **Compatibility**: These new transforms are additional paths in the frame graph. Existing code that uses other paths (e.g., ICRS→AltAz) continues to work as before.

4. **When to Use**: Use these direct transforms for:
   - Near-Earth satellites
   - Aircraft tracking
   - Terrestrial surveying
   - Any object where topocentric corrections are needed but aberration is negligible

5. **When NOT to Use**: For distant astronomical objects (stars, planets, etc.), continue using the standard ICRS→AltAz path which properly handles aberration.

## References

- Issue #13319: Original issue about ITRS to AltAz accuracy concerns
- `test_straight_overhead()`: Previous workaround for geocentric vs topocentric aberration
- IERS Conventions: For ITRS definition and Earth orientation parameters
- WGS84: Geodetic system used for location conversions

## Future Enhancements

Potential future improvements:
1. **Atmospheric refraction**: Could be added if deemed important
2. **Velocity transformations**: Support for differentials/velocities
3. **Batch optimization**: Further optimize for large arrays of positions
4. **Documentation**: Add to main Astropy documentation with examples
