# Direct ITRS to Observed Transformations

## Overview

This implementation adds direct transformation functions between ITRS and observed coordinate frames (AltAz and HADec). These transformations are specifically designed for nearby objects (satellites, airplanes, mountains, buildings) where the geocentric vs topocentric aberration distinction is important.

## Motivation

Previously, transforming from ITRS to AltAz/HADec would go through intermediate frames like CIRS or ICRS, which apply aberration corrections appropriate for distant celestial objects. However, for nearby objects fixed to or near the Earth, these corrections are inappropriate and lead to counterintuitive results.

The workaround required users to manually construct topocentric CIRS frames as shown in `test_straight_overhead()`, which is entirely non-intuitive for most users.

## Implementation

The new direct transformations:

1. **Stay within ITRS**: Convert between ITRS Cartesian and AltAz/HADec coordinates using simple geometric rotations
2. **Treat ITRS as time-invariant**: The obstime of the output frame is adopted without applying time-dependent corrections
3. **Use topocentric coordinates**: Subtract the observer's ITRS position before applying rotations

### Files Added

- `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`: Main implementation
- `astropy/coordinates/tests/test_itrs_observed_transformations.py`: Test suite

### Files Modified

- `astropy/coordinates/builtin_frames/__init__.py`: Import the new transformation module

## Key Features

### Direct Path
The transformations provide a direct path in the frame transform graph:
- ITRS → AltAz (single step)
- ITRS → HADec (single step)

### Time Invariance
ITRS coordinates are treated as time-invariant. This makes sense because:
- ITRS positions are tied to the Earth's surface
- The existing ITRS→ITRS transform for different obstimes references coordinates to the SSB, which would place nearby objects millions of kilometers away

### Topocentric Correction
The transformation correctly handles the difference between geocentric and topocentric coordinates:
1. Subtract observer location (in ITRS) from object position
2. Apply rotation to align with local horizontal/equatorial frame

## Usage Example

```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Define time and observer location
t = Time('2020-01-01T00:00:00')
home = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=0*u.m)

# Define a satellite position in ITRS (e.g., 400 km overhead)
satellite_location = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=400*u.km)
satellite_itrs = satellite_location.get_itrs(t)

# Transform directly to AltAz - satellite will appear overhead
aa = satellite_itrs.transform_to(AltAz(obstime=t, location=home))
print(f"Altitude: {aa.alt.deg:.2f}°")  # Should be close to 90°
```

## Technical Details

### Coordinate System Conventions

**ITRS (International Terrestrial Reference System)**:
- Cartesian system centered at Earth's center
- X-axis through equator at 0° longitude
- Z-axis through North Pole
- Rotates with Earth

**AltAz (Altitude-Azimuth)**:
- Spherical system centered at observer
- Azimuth: angle from North (0°) toward East (90°)
- Altitude: angle above horizon (0°) to zenith (90°)
- Left-handed coordinate system

**HADec (Hour Angle-Declination)**:
- Spherical system centered at observer
- Hour Angle: angle from local meridian (positive westward)
- Declination: angle above celestial equator
- Left-handed coordinate system

### Transformation Matrix Construction

**ITRS → AltAz**:
```python
mat = (minus_x
       @ rotation_matrix(π/2 - lat, 'y', unit=radian)
       @ rotation_matrix(lon, 'z', unit=radian))
```
where `minus_x` is a diagonal matrix with `minus_x[0][0] = -1` to account for the left-handed nature of AltAz.

**ITRS → HADec**:
```python
mat = (minus_y
       @ rotation_matrix(lon, 'z', unit=radian))
```
where `minus_y` is a diagonal matrix with `minus_y[1][1] = -1` to account for the left-handed nature of HADec.

## Testing

The test suite (`test_itrs_observed_transformations.py`) includes:

1. **Overhead tests**: Verify that objects directly overhead transform correctly
2. **Roundtrip tests**: Ensure transformations are reversible
3. **Loopback tests**: Verify the merged transforms work correctly
4. **Direct path tests**: Confirm no intermediate frames are used
5. **Time invariance tests**: Verify ITRS coordinates remain fixed despite obstime changes

## Related Issues

- Issue #13319: Original motivation for this implementation
- `test_straight_overhead()`: Demonstrates the previous workaround

## Notes

- Refraction corrections are not included in this implementation (same as default for AltAz/HADec with pressure=0)
- This transformation is registered in the frame transform graph and will be automatically selected when appropriate
- The loopback transformations (AltAz→ITRS→AltAz and HADec→ITRS→HADec) are also registered
