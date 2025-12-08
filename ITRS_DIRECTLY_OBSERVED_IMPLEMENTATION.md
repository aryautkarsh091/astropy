# Direct ITRS to Observed Transformations Implementation

## Overview

This implementation adds direct transformation functions between ITRS (International Terrestrial Reference System) and observed coordinate frames (AltAz and HADec) that stay entirely within the ITRS frame. This approach avoids the geocentric vs topocentric aberration issues that arise when transforming through ICRS or other intermediate frames.

## Problem Statement

Previous implementations experienced recurring issues for users observing satellites, airplanes, and other nearby objects. The main problem was the apparent inaccuracy of the ITRS to AltAz transform due to:

1. **Geocentric vs Topocentric Aberration**: When transforming through ICRS, the aberration corrections are applied geocentrically, which is incorrect for topocentric observations of nearby objects.

2. **ITRS Position Loss**: The existing ITRS→ITRS transform for differing obstimes references ITRS coordinates to the Solar System Barycenter (SSB) rather than keeping them tied to the rotating Earth, causing positions to be lost in the wake of Earth's orbit.

## Solution

The new implementation:

1. **Stays within ITRS**: Transforms are purely geometric rotations that convert between ITRS, AltAz, and HADec coordinates without going through ICRS or other intermediate frames.

2. **Time Invariance**: Treats ITRS positions as time-invariant, which makes sense since ITRS is tied to the Earth's surface.

3. **Direct Matrix Approach**: Uses rotation matrices to directly convert topocentric ITRS coordinates to observed frame coordinates.

## Implementation Details

### Files Created/Modified

1. **astropy/coordinates/builtin_frames/itrs_directly_observed.py** (NEW)
   - Contains the transformation matrix generation function `itrs_to_observed_mat()`
   - Implements `itrs_to_observed()` transform (ITRS → AltAz/HADec)
   - Implements `observed_to_itrs()` transform (AltAz/HADec → ITRS)
   - Registers the transforms with the frame transformation graph

2. **astropy/coordinates/builtin_frames/__init__.py** (MODIFIED)
   - Added import for `itrs_directly_observed` module to register transforms

3. **astropy/coordinates/tests/test_itrs_directly_observed.py** (NEW)
   - Comprehensive test suite with 14 test functions
   - Tests include: straight-up transformations, roundtrips, topocentric offsets, time invariance, multiple points, etc.

4. **validate_itrs_transforms.py** (NEW)
   - Standalone validation script for mathematical correctness
   - Validates matrix properties, zenith direction, orthogonality, and roundtrips
   - Can be run without building the full astropy package

### Key Design Decisions

#### 1. Left-Handed Coordinate Systems

Both AltAz and HADec are left-handed coordinate systems:

- **AltAz**: Uses a minus sign on the x-axis to create left-handed system
  - Az=0 is North, Az=90 is East (East of North convention)
  - Alt=0 is horizon, Alt=90 is zenith

- **HADec**: Uses a minus sign on the y-axis to create left-handed system
  - HA=0 is on meridian, HA increases westward
  - Dec=0 is equator, Dec=90 is north celestial pole

#### 2. Transformation Matrix Construction

For **AltAz**:
```python
minus_x @ rotation_matrix(π/2 - lat, 'y') @ rotation_matrix(lon, 'z')
```

For **HADec**:
```python
minus_y @ rotation_matrix(lon, 'z')
```

These matrices have determinant = -1 (indicating left-handed systems) and are orthogonal.

#### 3. Time Handling

The implementation explicitly treats ITRS coordinates as time-invariant:
- The ITRS position is NOT adjusted when the output frame has a different obstime
- This prevents the problematic behavior where ITRS positions get referenced to the SSB
- The output frame's obstime is simply adopted

### Mathematical Validation

The standalone validation script (`validate_itrs_transforms.py`) confirms:

✓ Matrix determinants are -1.0 (left-handed systems)
✓ Matrices are orthogonal (M @ M^T = I)
✓ Matrix columns are orthonormal
✓ Zenith direction transforms correctly
✓ Roundtrip transforms preserve coordinates to machine precision
✓ HADec zenith properties are correct

All validations pass, confirming mathematical correctness.

## Usage Example

```python
from astropy import units as u
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time

# Define observer location
loc = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)

# Define an object in ITRS (e.g., a satellite at 400 km altitude)
# Get observer's ITRS position
obs_itrs = loc.get_itrs()

# Create a point 400 km above observer
up_direction = obs_itrs.cartesian.xyz / np.sqrt((obs_itrs.cartesian.xyz**2).sum())
satellite_itrs = ITRS(obs_itrs.cartesian + up_direction * 400*u.km)

# Transform to AltAz - this now uses the direct ITRS->AltAz transform
aa = satellite_itrs.transform_to(AltAz(location=loc))

print(f"Altitude: {aa.alt}")
print(f"Azimuth: {aa.az}")
```

## Benefits

1. **Accurate for Nearby Objects**: Correctly handles topocentric observations of satellites, aircraft, and other nearby objects

2. **Intuitive Behavior**: ITRS positions stay tied to Earth, as expected

3. **No Aberration Confusion**: Eliminates the need for complex workarounds involving geocentric vs topocentric aberration

4. **Consistent with Physics**: ITRS coordinates are naturally time-invariant on Earth's surface

5. **Simple and Direct**: Pure geometric transformation without complex astronomical corrections

## Compatibility

- The new transforms are registered alongside existing transforms
- The frame transformation graph will automatically use the most efficient path
- Existing code continues to work without modification
- Users can explicitly use ITRS as an intermediate frame to get the new behavior

## Testing

### Standalone Validation
```bash
python validate_itrs_transforms.py
```

### Unit Tests (when astropy is built)
```bash
pytest astropy/coordinates/tests/test_itrs_directly_observed.py -v
```

The test suite includes:
- Straight overhead transformations (Alt=90, HA=0)
- Roundtrip consistency tests
- Topocentric offset validation
- Time invariance checks
- Multiple point arrays
- Different observer heights
- Near-pole locations
- Negative altitudes (below horizon)
- Comparison with existing transforms

## Future Enhancements

Potential future additions (not in current implementation):
1. Refraction corrections (if deemed important)
2. Performance optimizations for large arrays
3. Additional documentation and examples

## References

- GitHub Issue #13319: User reports of ITRS→AltAz inaccuracies for satellites
- test_intermediate_transformations.test_straight_overhead(): Example of the complex workaround this simplifies
- ITRS specification: International Earth Rotation and Reference Systems Service (IERS)

## Author Notes

This implementation follows the approach suggested in the GitHub issue, providing a more direct and intuitive solution for transforming between ITRS and observed coordinates. The key insight is that for Earth-fixed positions, staying within ITRS avoids the aberration complications that arise when routing through inertial frames.
