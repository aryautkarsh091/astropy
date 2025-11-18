# Direct ITRS to Observed Transformations

## Overview

This implementation adds direct transformation paths between ITRS and observed coordinate frames (AltAz and HADec) that stay entirely within the ITRS frame. This approach resolves long-standing issues with geocentric versus topocentric aberration when observing nearby objects.

## Problem Statement

Previously, transforming ITRS coordinates to AltAz or HADec would go through intermediate frames (CIRS or ICRS), which apply aberration corrections appropriate for distant celestial objects. For nearby objects like satellites, airplanes, or mountains, this leads to confusing and incorrect results because:

1. The intermediate transformations apply geocentric aberration corrections
2. ITRS->ITRS transforms at different obstimes reference coordinates to the SSB rather than Earth's surface
3. Users need non-intuitive workarounds involving topocentric CIRS frames

## Solution

The new `itrs_observed_transforms.py` module provides direct ITRS<->AltAz and ITRS<->HADec transformations that:

1. Stay entirely within the ITRS frame
2. Treat ITRS positions as time-invariant (tied to Earth's surface)
3. Apply only geometric transformations (rotations) based on observer location
4. Provide intuitive results for nearby objects

## Implementation Details

### Transformation Matrices

#### ITRS to AltAz
```python
# AltAz frame is left-handed
mat = (-X) @ R_y(π/2 - lat) @ R_z(lon)
```
where:
- `lon`, `lat` are the observer's geodetic longitude and latitude
- `R_z(lon)` rotates around the z-axis by longitude
- `R_y(π/2 - lat)` rotates to align with local horizon
- `(-X)` flips the x-axis for left-handed AltAz frame

#### ITRS to HADec
```python
# HADec frame is left-handed
mat = (-Y) @ R_z(lon)
```
where:
- `lon` is the observer's geodetic longitude
- `R_z(lon)` rotates around the z-axis by longitude
- `(-Y)` flips the y-axis for left-handed HADec frame

### Key Features

1. **Topocentric by Design**: Transformations automatically subtract the observer's ITRS position to create topocentric coordinates

2. **Time Invariance**: ITRS coordinates are treated as time-invariant. The transformation does not attempt to propagate ITRS positions through time, avoiding the SSB reference frame issue

3. **Shortest Path**: The transformation graph will automatically prefer these direct paths over longer indirect paths through CIRS or ICRS

4. **Round-trip Accuracy**: Transformations maintain millimeter-level accuracy for round-trip conversions (ITRS -> AltAz -> ITRS)

## Usage Example

```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Observer location
home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

# Object location (e.g., a satellite at 10 km altitude)
obj = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10*u.km)

# Get ITRS coordinates
t = Time('J2010')
itrs_obj = obj.get_itrs(t)

# Transform to AltAz - object appears straight overhead
aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))
print(f"Altitude: {aa.alt}")  # Should be ~90 degrees

# Transform back to ITRS
itrs_back = aa.transform_to(ITRS(obstime=t))
# Coordinates match within millimeters
```

## Testing

Three test functions have been added to `test_intermediate_transformations.py`:

1. `test_itrs_to_observed_straight_overhead`: Tests an object directly overhead
2. `test_itrs_to_observed_distant_object`: Tests objects at various distances
3. `test_itrs_to_observed_time_invariance`: Verifies time-invariant behavior

## Related Issues

This resolves issue #13319 and addresses recurring confusion documented in the `test_straight_overhead()` test function.

## Files Modified

- `astropy/coordinates/builtin_frames/itrs_observed_transforms.py` (new)
- `astropy/coordinates/builtin_frames/__init__.py` (import added)
- `astropy/coordinates/tests/test_intermediate_transformations.py` (tests added)
- `docs/changes/coordinates/13319.feature.rst` (changelog entry)

## Future Enhancements

Potential future improvements:
1. Add optional refraction corrections (currently not implemented)
2. Optimize matrix calculations for array inputs
3. Add velocity transformations for proper motion tracking
