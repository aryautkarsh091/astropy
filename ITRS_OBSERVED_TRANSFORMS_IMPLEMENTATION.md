# Direct ITRS to Observed Transformations Implementation

## Summary

This implementation adds direct transformation paths between ITRS and observed frames (AltAz and HADec) that correctly handle nearby Earth-based objects without the geocentric/topocentric aberration issues that plagued the previous approach.

## Problem Statement

Previously, transforming ITRS coordinates to AltAz or HADec frames required going through intermediate frames like CIRS or ICRS. This caused significant issues for nearby objects (satellites, aircraft, mountains, buildings) because:

1. **Geocentric vs Topocentric Aberration**: The transformation through CIRS applied aberration corrections appropriate for distant celestial objects, not nearby Earth-fixed objects.

2. **ITRS Time Dependence**: Attempting to transform ITRS coordinates between different obstimes would reference the coordinates to the Solar System Barycenter (SSB), potentially displacing nearby objects by millions of kilometers.

3. **Non-intuitive Workarounds**: Users had to manually construct topocentric CIRS coordinates with complex workarounds (as documented in `test_straight_overhead()` and the common errors documentation).

## Solution

The new implementation provides direct transformation paths:
- `ITRS <-> AltAz`
- `ITRS <-> HADec`

These transformations:
1. **Treat ITRS positions as time-invariant** and Earth-fixed
2. **Use simple geometric rotations** based on observer location
3. **Avoid aberration corrections** that are inappropriate for nearby objects
4. **Preserve distances** accurately through the transformation

## Implementation Details

### New Files

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Contains the transformation functions and matrix generators
   - Implements `itrs_to_observed()` and `observed_to_itrs()`
   - Implements `itrs_to_observed_mat()` for generating rotation matrices

2. **`astropy/coordinates/tests/test_itrs_observed_transforms.py`**
   - Comprehensive test suite for new transformations
   - Tests include:
     - Basic transformation tests (overhead objects)
     - Round-trip tests
     - Multiple location tests
     - Time-invariance tests
     - Distance preservation tests
     - Comparison with CIRS route for distant objects
     - Array handling tests

### Modified Files

1. **`astropy/coordinates/builtin_frames/__init__.py`**
   - Added import for `itrs_observed_transforms` module

2. **`docs/coordinates/common_errors.rst`**
   - Updated documentation to explain the new direct approach
   - Added note about the new transformations
   - Preserved legacy workaround information for older versions
   - Clarified when to use direct ITRS transformations vs traditional paths

## Key Features

### Time-Invariant Treatment

The transformations intentionally do NOT synchronize obstimes between input and output frames. This is because:
- ITRS coordinates for nearby objects should be treated as fixed to Earth
- Transforming ITRS->ITRS for different times incorrectly references to SSB
- The geometric relationship between ITRS and observed frames depends only on observer location, not time

### Correct Handedness

Both AltAz and HADec use left-handed coordinate systems:
- **AltAz**: Azimuth increases eastward (clockwise from above) → reflected in X axis
- **HADec**: Hour Angle is negative to the east → reflected in Y axis

The transformation matrices correctly account for this.

### Rotation Matrix Details

**For AltAz:**
```python
mat = (minus_x
       @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
       @ rotation_matrix(elong, 'z', unit=u.radian))
```

**For HADec:**
```python
mat = (minus_y
       @ rotation_matrix(elong, 'z', unit=u.radian))
```

## Usage Examples

### Simple Case: Overhead Object

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

t = Time('J2010')
obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

# Get ITRS position of object
obj_itrs = obj.get_itrs(t)

# Transform directly to AltAz
aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

# Result: alt = 90 degrees (exactly overhead)
print(aa.alt)  # 90 deg
```

### Satellite Tracking

```python
# Satellite at known ITRS position
satellite_itrs = ITRS(x=..., y=..., z=..., obstime=t)

# Transform to observer's AltAz frame
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg)
aa = satellite_itrs.transform_to(AltAz(obstime=t, location=observer))

print(f"Altitude: {aa.alt}, Azimuth: {aa.az}, Distance: {aa.distance}")
```

## When to Use

### Use Direct ITRS Transformations For:
- Satellites and spacecraft in Earth orbit
- Aircraft
- Drones
- Ground-based objects (mountains, buildings, etc.)
- Any object whose natural reference frame is ITRS/Earth-fixed

### Use Traditional CIRS/ICRS Transformations For:
- Stars
- Planets
- The Moon
- Other celestial objects
- Any object requiring aberration, precession, and nutation corrections

## Testing

The test suite includes:
- **Basic functionality**: Objects directly overhead, at various distances
- **Round-trip accuracy**: ITRS -> Observed -> ITRS
- **Multiple locations**: Same ITRS position from different observers
- **Time invariance**: ITRS positions treated as Earth-fixed
- **Distance preservation**: Transformations preserve physical distances
- **Consistency checks**: Comparison with existing test cases
- **Array handling**: Multiple positions transformed simultaneously

All tests use sub-millimeter accuracy requirements for nearby objects.

## Backward Compatibility

- **No breaking changes**: Existing transformation paths remain available
- **Automatic selection**: The coordinate transformation graph will automatically use the most direct path
- **Legacy workarounds still valid**: The old CIRS-based workaround continues to work

## Performance

The direct ITRS<->observed transformations are more efficient than the previous multi-hop path through CIRS because:
1. Fewer transformation steps
2. No need for time-dependent matrices (precession, nutation, ERA)
3. Simple geometric rotations only

## References

- Issue #13319: Original issue requesting better handling of ITRS to AltAz transformations
- `test_straight_overhead()`: Test case demonstrating the aberration issue
- ERFA library documentation: For understanding coordinate system conventions

## Authors

Implementation based on the approach proposed in issue #13319 and discussions in the Astropy community.
