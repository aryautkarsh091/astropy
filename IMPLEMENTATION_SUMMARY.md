# Direct ITRS to Observed Transformations - Implementation Summary

## Overview

This implementation adds direct transformation paths between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec). This approach stays entirely within the ITRS frame and provides an intuitive solution for observing nearby objects such as satellites, airplanes, and terrestrial structures.

## Problem Statement

Previous approaches that transformed ITRS coordinates through GCRS/ICRS to reach AltAz/HADec frames suffered from two main issues:

1. **Geocentric vs. Topocentric Aberration**: The standard transformation path applies aberration corrections appropriate for distant celestial objects, not nearby Earth-fixed objects.

2. **ITRS Time-Dependence Issue**: When transforming ITRS→ITRS with different obstimes, the standard path references positions to the Solar System Barycenter (SSB), causing Earth-fixed objects to be displaced by millions of kilometers as the Earth orbits the Sun.

## Solution

The new direct ITRS↔Observed transformations treat ITRS coordinates as time-invariant (Earth-fixed) and perform purely geometric rotations to convert between coordinate systems.

## Files Modified/Created

### New Files

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Contains the transformation functions `itrs_to_observed()` and `observed_to_itrs()`
   - Contains the helper function `itrs_to_observed_mat()` that constructs rotation matrices
   - Registers transformations for ITRS↔AltAz and ITRS↔HADec

2. **`astropy/coordinates/tests/test_itrs_observed_transforms.py`**
   - Comprehensive test suite with 11 test cases covering:
     - Objects directly overhead (the key motivating case)
     - Round-trip transformations
     - Multiple observer locations
     - Multiple objects simultaneously
     - Time-invariance behavior
     - Consistency with ERFA functions

### Modified Files

1. **`astropy/coordinates/builtin_frames/__init__.py`**
   - Added import for `itrs_observed_transforms` module to register transformations

## Key Features

### 1. Direct Geometric Transformation

The transformation uses simple rotation matrices to convert between ITRS Cartesian coordinates and observed frame coordinates:

- **For AltAz**: Applies rotations for observer longitude and latitude, with a sign flip to account for the left-handed AltAz frame
- **For HADec**: Applies rotation for observer longitude with a sign flip for the left-handed HADec frame

### 2. Time-Invariant Treatment

ITRS coordinates are treated as Earth-fixed and time-invariant. The transformation:
- Adopts the `obstime` from the target observed frame
- Does not attempt to propagate ITRS positions through time
- Maintains the geometric relationship between Earth-fixed objects

### 3. Topocentric Correction

The transformation properly handles the topocentric correction by:
1. Subtracting the observer's ITRS position from the object's ITRS position
2. Applying the rotation matrix to the topocentric vector
3. For reverse transformation, adding the observer position back

## Mathematical Approach

### ITRS to AltAz

```
1. topocentric_vec = object_ITRS - observer_ITRS
2. Rotation matrix:
   - Rotate by observer longitude around Z-axis
   - Rotate by (90° - observer latitude) around Y-axis
   - Flip X-axis (left-handed frame)
3. altaz_vec = rotation_matrix @ topocentric_vec
```

### ITRS to HADec

```
1. topocentric_vec = object_ITRS - observer_ITRS
2. Rotation matrix:
   - Rotate by observer longitude around Z-axis
   - Flip Y-axis (left-handed frame)
3. hadec_vec = rotation_matrix @ topocentric_vec
```

### Reverse Transformations

Use the transpose of the rotation matrix (since rotation matrices are orthogonal) and add back the observer position.

## Test Results

All 11 new tests pass successfully:

1. ✓ Object directly overhead gives Alt=90° exactly
2. ✓ Object overhead gives HA=0, Dec=latitude
3. ✓ ITRS→AltAz→ITRS round-trip (< 1mm error)
4. ✓ ITRS→HADec→ITRS round-trip (< 1mm error)
5. ✓ Different observers see different coordinates
6. ✓ AltAz↔HADec via ITRS matches ERFA conversion
7. ✓ Time-invariance properly handled
8. ✓ Cardinal direction checks
9. ✓ Multiple objects transformed simultaneously
10. ✓ Consistency with EarthLocation
11. ✓ All pass

The transformation graph now shows direct 1-hop paths:
- ITRS → AltAz (direct)
- AltAz → ITRS (direct)
- ITRS → HADec (direct)
- HADec → ITRS (direct)

## Usage Example

```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Define observer and object (both Earth-fixed)
t = Time('J2010')
home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

# Get ITRS position
obj_itrs = obj.get_itrs(t)

# Transform to AltAz - object is directly overhead
aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

print(f"Altitude: {aa.alt}")  # Output: 90.0 deg
print(f"Distance: {aa.distance}")  # Output: 10.0 km
```

## Benefits

1. **Intuitive Results**: Objects directly overhead appear at Alt=90° as expected
2. **Accurate for Nearby Objects**: No inappropriate aberration corrections
3. **Time-Stable**: Earth-fixed objects maintain their geometric relationships
4. **Efficient**: Direct transformation without intermediate frames
5. **Complete**: Works for both AltAz and HADec frames

## Limitations and Notes

1. **No Refraction**: This transformation does NOT include atmospheric refraction corrections. Refraction should be handled separately if needed.

2. **Not for Distant Objects**: This transformation is specifically designed for nearby Earth-fixed objects. For distant celestial objects, use the standard ICRS→CIRS→Observed path.

3. **Time-Invariance Philosophy**: The transformation treats ITRS as truly Earth-fixed and doesn't attempt to propagate positions through time. This is appropriate for terrestrial objects but different from the astronomical convention.

## Future Enhancements

Potential future work could include:
1. Optional refraction corrections
2. Documentation updates with examples
3. Performance benchmarking vs. the ICRS path
4. Integration with satellite tracking packages

## References

- Issue discussing the problem: #13319
- Test case `test_straight_overhead` demonstrating the issue
- ERFA library functions: `erfa.ae2hd`, `erfa.hd2ae`
