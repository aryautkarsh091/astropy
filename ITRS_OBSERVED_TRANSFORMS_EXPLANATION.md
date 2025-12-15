# Direct ITRS to Observed Frame Transformations

## Overview

This implementation adds direct transformation functions between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec). These transformations are specifically designed for nearby terrestrial objects such as:

- Satellites and spacecraft in low Earth orbit
- Aircraft and drones
- Terrestrial features (mountains, buildings, etc.)
- Any other objects near Earth's surface

## Problem Statement

The traditional transformation path for converting between Earth-fixed coordinates (ITRS) and observer-centric coordinates (AltAz/HADec) goes through celestial reference frames (ICRS/CIRS). This approach works well for distant astronomical objects but creates problems for nearby terrestrial objects due to:

1. **Geocentric vs Topocentric Aberration**: The traditional path applies aberration corrections appropriate for distant celestial objects, not nearby terrestrial objects
2. **ITRS Time Reference Issues**: When transforming ITRS->ITRS for different obstimes, the traditional approach references ITRS coordinates to the Solar System Barycenter (SSB), which can displace nearby objects by millions of kilometers
3. **Confusion for Users**: Users tracking satellites and similar objects encounter counterintuitive results that require complex workarounds

## Solution Approach

The new direct transformations:

1. **Stay Within ITRS**: Avoid transformation to celestial frames entirely
2. **Treat ITRS as Time-Invariant**: ITRS positions are fixed to Earth's surface and don't change with obstime
3. **Use Simple Rotations**: Apply only geometric rotations based on observer location, without aberration or other astronomical corrections

## Mathematical Implementation

### ITRS to AltAz Transformation

The transformation from ITRS to AltAz involves:

1. **Compute topocentric ITRS position**: Subtract observer's ITRS position from target's ITRS position
2. **Apply rotation matrix**: Transform from ITRS to local horizontal coordinates

The rotation matrix is composed of:
```
M_AltAz = M_flip_x @ R_y(π/2 - φ) @ R_z(λ)
```

Where:
- λ = observer longitude
- φ = observer latitude
- M_flip_x = diag(-1, 1, 1) to account for left-handed AltAz frame
- R_z(λ) rotates from Earth-fixed to local meridian
- R_y(π/2 - φ) rotates from equatorial plane to local horizon

### ITRS to HADec Transformation

The transformation from ITRS to HADec is simpler:

```
M_HADec = M_flip_y @ R_z(λ)
```

Where:
- M_flip_y = diag(1, -1, 1) to account for left-handed HADec frame
- R_z(λ) rotates from Earth-fixed to local meridian

### Inverse Transformations

The inverse transformations (AltAz/HADec to ITRS) use the transpose of the rotation matrices:

1. **Apply inverse rotation**: Transform from local coordinates to ITRS using M^T
2. **Add observer position**: Add observer's ITRS position to get geocentric ITRS position

## Key Features

### Time Invariance

Unlike the traditional path, these transformations treat ITRS positions as fixed to Earth:

```python
# Traditional approach (problematic for nearby objects)
itrs_t1 = ITRS(position, obstime=t1)
itrs_t2 = itrs_t1.transform_to(ITRS(obstime=t2))  # Position moves in space!

# New direct approach
itrs_coo = ITRS(position, obstime=t1)
altaz = itrs_coo.transform_to(AltAz(obstime=t2, location=loc))  # Position stays fixed to Earth
```

### Coordinate Frame Handedness

Both AltAz and HADec are **left-handed** coordinate systems:
- **AltAz**: Azimuth increases from North through East
- **HADec**: Hour angle increases westward

The implementation accounts for this by including reflection matrices in the transformations.

## Usage Examples

### Basic Satellite Tracking

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer location
observer = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=100*u.m)
obstime = Time('2020-01-01T00:00:00')

# Satellite position in ITRS (e.g., from TLE propagation)
satellite_itrs = ITRS(x=..., y=..., z=..., obstime=obstime)

# Convert to observer's AltAz frame
altaz = satellite_itrs.transform_to(AltAz(obstime=obstime, location=observer))

print(f"Azimuth: {altaz.az}")
print(f"Altitude: {altaz.alt}")
print(f"Distance: {altaz.distance}")
```

### Overhead Object

```python
# Object directly overhead
observer_itrs = observer.get_itrs(obstime)

# Calculate zenith direction
lat_rad = observer.lat.to_value(u.radian)
height = 1000 * u.m  # 1 km above observer
zenith_offset = height * np.array([0, np.cos(lat_rad), np.sin(lat_rad)])

overhead_itrs = ITRS(observer_itrs.cartesian + zenith_offset, obstime=obstime)

# Transform to AltAz
overhead_altaz = overhead_itrs.transform_to(AltAz(obstime=obstime, location=observer))

# Should give alt ≈ 90°, distance ≈ 1 km
```

### Building or Mountain

```python
# Known ITRS coordinates of a building or mountain
landmark_itrs = ITRS(x=..., y=..., z=..., obstime=obstime)

# View from observer location
hadec = landmark_itrs.transform_to(HADec(obstime=obstime, location=observer))

print(f"Hour Angle: {hadec.ha}")
print(f"Declination: {hadec.dec}")
```

## Implementation Details

### File Structure

- **`itrs_observed_transforms.py`**: Contains the transformation functions
  - `itrs_to_observed_mat()`: Generates rotation matrices
  - `itrs_to_observed()`: ITRS → AltAz/HADec transform
  - `observed_to_itrs()`: AltAz/HADec → ITRS transform

### Registration

The transforms are automatically registered with the frame transformation graph when the `astropy.coordinates.builtin_frames` module is imported.

### Priority

These direct transforms take priority over the indirect path through ICRS/CIRS, providing more appropriate results for nearby objects while maintaining backward compatibility for distant objects.

## Testing

The implementation includes comprehensive tests in `test_itrs_observed_transformations.py`:

1. **Basic transformations**: Verify zenith and overhead points
2. **Roundtrip consistency**: ITRS → AltAz → ITRS returns original coordinates
3. **Time invariance**: ITRS positions stay fixed to Earth
4. **Satellite tracking**: Realistic satellite scenarios
5. **Array handling**: Multiple targets transformed simultaneously

## Backward Compatibility

The direct transforms do not affect existing functionality:

- Distant astronomical objects can still be transformed via ICRS/CIRS
- Existing code continues to work without modification
- Users can choose which path to use based on their use case

## References

- Issue #13319: Original issue describing the problem
- `test_straight_overhead()`: Test demonstrating the traditional workaround
- ITRS specification: International Earth Rotation and Reference Systems Service (IERS)

## Notes for Developers

### When to Use Direct ITRS Transforms

Use direct ITRS transforms when:
- Object is within a few Earth radii
- Object is fixed to Earth's surface
- Object is in low Earth orbit
- Precision requirements are modest (arcminutes to arcseconds)

Use traditional ICRS/CIRS path when:
- Object is at astronomical distances
- Aberration corrections are needed
- Highest precision is required (microarcseconds)

### Refraction

The current implementation does **not** include atmospheric refraction. Refraction can be added to AltAz/HADec frames using their `pressure` attribute, which is handled by other parts of the astropy.coordinates system.

### Differential Coordinates

The transformations support differential coordinates (proper motion, velocity) through the `FunctionTransformWithFiniteDifference` decorator.

## Future Enhancements

Potential improvements:
1. Add refraction calculations in the direct path
2. Support for other observed frames
3. Performance optimizations for large arrays
4. Additional validation against external tools
