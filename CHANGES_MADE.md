# Changes Made: Direct ITRS to Observed Transformations

## Summary

This implementation adds direct transformation paths between ITRS and observed coordinate frames (AltAz and HADec) that stay entirely within the ITRS frame. This provides an intuitive solution for observing nearby Earth-fixed objects like satellites, airplanes, and terrestrial structures.

## Files Created

### 1. `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`
**Purpose**: Implements direct ITRS↔AltAz and ITRS↔HADec transformations

**Key Functions**:
- `itrs_to_observed_mat(observed_frame)`: Creates rotation matrices for ITRS→Observed transformations
- `itrs_to_observed(itrs_coo, observed_frame)`: Transforms ITRS coordinates to AltAz or HADec
- `observed_to_itrs(observed_coo, itrs_frame)`: Transforms AltAz or HADec coordinates to ITRS

**Key Features**:
- Treats ITRS coordinates as time-invariant (Earth-fixed)
- Performs purely geometric rotations without aberration corrections
- Properly handles topocentric corrections
- Supports both AltAz and HADec observed frames

### 2. `astropy/coordinates/tests/test_itrs_observed_transforms.py`
**Purpose**: Comprehensive test suite for the new transformations

**Test Coverage** (11 tests):
1. `test_itrs_to_altaz_straight_overhead`: Objects directly overhead appear at Alt=90°
2. `test_itrs_to_hadec_straight_overhead`: Objects overhead have HA=0, Dec=latitude
3. `test_itrs_altaz_roundtrip`: ITRS→AltAz→ITRS round-trip accuracy
4. `test_itrs_hadec_roundtrip`: ITRS→HADec→ITRS round-trip accuracy
5. `test_itrs_altaz_different_locations`: Different observers see different coordinates
6. `test_itrs_hadec_different_locations`: HA differs for different longitudes
7. `test_altaz_to_hadec_via_itrs`: Consistency with ERFA conversion functions
8. `test_itrs_observed_time_invariant`: Time-invariance behavior verification
9. `test_itrs_altaz_cardinal_directions`: Cardinal direction checks
10. `test_itrs_observed_multiple_objects`: Multiple object transformations
11. `test_itrs_observed_consistency_with_earth_location`: EarthLocation consistency

**Result**: All tests pass ✓

## Files Modified

### `astropy/coordinates/builtin_frames/__init__.py`
**Change**: Added import statement

```python
from . import itrs_observed_transforms
```

**Location**: Line 52 (after `intermediate_rotation_transforms` import)

**Purpose**: Registers the new transformation functions in the frame transformation graph

## Implementation Details

### Coordinate Transformation Approach

The implementation uses rotation matrices to perform purely geometric transformations:

**ITRS → AltAz**:
1. Compute topocentric vector: `object_ITRS - observer_ITRS`
2. Apply rotation matrix:
   - Rotate by observer longitude (Z-axis)
   - Rotate by (90° - observer latitude) (Y-axis)
   - Flip X-axis (for left-handed AltAz frame)
3. Result is AltAz Cartesian coordinates

**ITRS → HADec**:
1. Compute topocentric vector: `object_ITRS - observer_ITRS`
2. Apply rotation matrix:
   - Rotate by observer longitude (Z-axis)
   - Flip Y-axis (for left-handed HADec frame)
3. Result is HADec Cartesian coordinates

**Reverse transformations** use the transpose of the rotation matrix (orthogonal property) and add back the observer position.

### Key Design Decisions

1. **Time-Invariant Treatment**: ITRS coordinates are treated as Earth-fixed and don't change with time. The transformation adopts the target frame's `obstime` rather than attempting time propagation.

2. **No Aberration Corrections**: Since these transformations are for nearby Earth-fixed objects, aberration corrections (appropriate for distant celestial sources) are not applied.

3. **No Refraction**: Atmospheric refraction corrections are not included in this direct transformation. If needed, they should be handled separately via the standard ICRS→Observed path or frame parameters.

4. **Left-Handed Frame Handling**: Both AltAz and HADec use left-handed coordinate systems, requiring sign flips in the rotation matrices.

## Verification Results

### Transformation Graph
- ITRS → AltAz: **1 hop (direct)**
- AltAz → ITRS: **1 hop (direct)**
- ITRS → HADec: **1 hop (direct)**
- HADec → ITRS: **1 hop (direct)**

### Test Results
```
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_to_altaz_straight_overhead PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_to_hadec_straight_overhead PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_altaz_roundtrip PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_hadec_roundtrip PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_altaz_different_locations PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_hadec_different_locations PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_altaz_to_hadec_via_itrs PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_observed_time_invariant PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_altaz_cardinal_directions PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_observed_multiple_objects PASSED
astropy/coordinates/tests/test_itrs_observed_transforms.py::test_itrs_observed_consistency_with_earth_location PASSED

============================== 11 passed in 0.16s ==============================
```

### Key Test Case: Object Directly Overhead
```python
t = Time('J2010')
home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)

obj_itrs = obj.get_itrs(t)
aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

# Result:
# Altitude:  90.000000 deg  ✓
# Distance:  10.000 km      ✓
```

## Usage Examples

### Example 1: Satellite Observation
```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Observer location
observer = EarthLocation(0*u.deg, 45*u.deg, height=0.*u.km)

# Satellite position (e.g., from TLE or orbital elements)
satellite = EarthLocation(10*u.deg, 45*u.deg, height=400.*u.km)

# Get satellite's ITRS position
t = Time.now()
sat_itrs = satellite.get_itrs(t)

# Transform to observer's horizon frame
sat_altaz = sat_itrs.transform_to(AltAz(obstime=t, location=observer))

print(f"Satellite altitude: {sat_altaz.alt}")
print(f"Satellite azimuth: {sat_altaz.az}")
print(f"Distance: {sat_altaz.distance}")
```

### Example 2: Mountain Peak Observation
```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Observer at base of mountain
base = EarthLocation(-105*u.deg, 40*u.deg, height=1600.*u.m)

# Mountain peak
peak = EarthLocation(-105*u.deg, 40.01*u.deg, height=4400.*u.m)

# Transform to observer's view
t = Time.now()
peak_itrs = peak.get_itrs(t)
peak_altaz = peak_itrs.transform_to(AltAz(obstime=t, location=base))

print(f"Peak appears at altitude: {peak_altaz.alt}")
print(f"Peak appears at azimuth: {peak_altaz.az}")
```

### Example 3: Aircraft Tracking
```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, HADec

# Observer at airport
airport = EarthLocation(-75*u.deg, 40*u.deg, height=10.*u.m)

# Aircraft position
aircraft = EarthLocation(-74.5*u.deg, 40.5*u.deg, height=10.*u.km)

# Transform to Hour Angle/Declination
t = Time.now()
aircraft_itrs = aircraft.get_itrs(t)
aircraft_hadec = aircraft_itrs.transform_to(HADec(obstime=t, location=airport))

print(f"Aircraft Hour Angle: {aircraft_hadec.ha}")
print(f"Aircraft Declination: {aircraft_hadec.dec}")
```

## Benefits

1. **Intuitive Results**: Objects at the same latitude/longitude as observer appear at zenith
2. **Accurate for Nearby Objects**: No inappropriate aberration corrections
3. **Computationally Efficient**: Direct 1-hop transformation
4. **Time-Stable**: Earth-fixed objects maintain geometric relationships
5. **Well-Tested**: Comprehensive test suite with 11 passing tests
6. **Satellite-Friendly**: Ideal for tracking Earth-orbiting objects

## Compatibility

- **Python**: 3.11+
- **Dependencies**: numpy, pyerfa, astropy (existing dependencies)
- **Breaking Changes**: None - adds new transformation paths without removing existing ones
- **Backward Compatibility**: Full - existing ICRS→Observed paths still available

## Future Work

Potential enhancements:
1. Add optional refraction corrections
2. Performance benchmarking vs ICRS path
3. Documentation with more examples
4. Integration examples with satellite tracking packages

## References

- GitHub Issue: #13319
- Motivation: Recurring issues with ITRS→AltAz for nearby objects
- Key test case: `test_straight_overhead()` in test_intermediate_transformations.py
- ERFA functions: `erfa.ae2hd`, `erfa.hd2ae`
