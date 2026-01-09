# Implementation Summary: Direct ITRS to Observed Transformations

## Overview

This implementation adds direct transformation paths between ITRS and observed coordinate systems (AltAz and HADec) that stay entirely within the ITRS frame, addressing recurring issues with satellite and nearby object observations.

## Problem Statement

Users observing satellites and nearby objects were experiencing apparent inaccuracies when transforming from ITRS to AltAz/HADec via the traditional GCRS->CIRS->AltAz path. The issues stem from:

1. **Geocentric vs Topocentric Aberration**: The traditional path applies aberration corrections suitable for distant celestial objects but inappropriate for nearby objects
2. **ITRS Time Handling**: ITRS->ITRS transforms with different obstimes incorrectly reference coordinates to the SSB instead of treating them as Earth-fixed

## Solution

The implementation provides direct ITRS<->AltAz and ITRS<->HADec transformations that:

- Stay entirely within ITRS (no intermediate frames)
- Treat ITRS coordinates as time-invariant (fixed to Earth)
- Use proper topocentric positioning
- Apply simple geometric rotations

## Files Changed

### 1. New File: `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`

**Purpose**: Contains the direct transformation functions

**Key Functions**:
- `itrs_to_observed_mat(observed_frame)`: Computes rotation matrix from ITRS to AltAz/HADec
- `itrs_to_observed(itrs_coo, observed_frame)`: Transforms ITRS -> AltAz/HADec
- `observed_to_itrs(observed_coo, itrs_frame)`: Transforms AltAz/HADec -> ITRS

**Key Features**:
- Registers transformations using `@frame_transform_graph.transform` decorator
- Uses `FunctionTransformWithFiniteDifference` for proper velocity handling
- Computes topocentric positions: `topo = object - observer`
- Applies left-handed coordinate system transformations for AltAz and HADec

### 2. Modified: `astropy/coordinates/builtin_frames/__init__.py`

**Change**: Added import statement to register new transformations

```python
from . import itrs_observed_transforms
```

This ensures the transformations are registered in the frame transform graph when the module is imported.

### 3. Modified: `astropy/coordinates/tests/test_intermediate_transformations.py`

**Changes**: Added 5 comprehensive test functions

1. **`test_itrs_to_altaz_straight_overhead()`**
   - Tests that an object directly overhead in ITRS appears at Alt=90° in AltAz
   - Verifies round-trip transformation accuracy

2. **`test_itrs_to_hadec_straight_overhead()`**
   - Tests that an object directly overhead in ITRS appears at HA=0, Dec=latitude in HADec
   - Verifies round-trip transformation accuracy

3. **`test_itrs_observed_satellite()`**
   - Tests transformations for a satellite-like object at 500 km altitude
   - Verifies both AltAz and HADec transformations
   - Checks distance preservation
   - Tests round-trip accuracy

4. **`test_itrs_observed_multiple_locations()`**
   - Tests transformations at various observer locations (equator, mid-latitude, southern hemisphere)
   - Ensures robustness across different Earth locations
   - Verifies round-trip accuracy for both AltAz and HADec

5. **`test_itrs_observed_time_invariance()`**
   - Verifies that ITRS coordinates are treated as time-invariant
   - Tests that Earth-fixed objects maintain expected altitude as Earth rotates

## Technical Details

### Transformation Matrices

**AltAz Transformation**:
```
R_altaz = M_x * R_y(π/2 - lat) * R_z(lon)
```
where:
- `M_x` is a reflection matrix making the frame left-handed: `diag(-1, 1, 1)`
- `R_y` is rotation around Y-axis by co-latitude
- `R_z` is rotation around Z-axis by longitude

**HADec Transformation**:
```
R_hadec = M_y * R_z(lon)
```
where:
- `M_y` is a reflection matrix making the frame left-handed: `diag(1, -1, 1)`
- `R_z` is rotation around Z-axis by longitude

### Time Handling

The implementation treats ITRS coordinates as time-invariant:
- No ITRS->ITRS transformation for differing obstimes
- Output frame's obstime is adopted without modification
- Appropriate for Earth-fixed objects (satellites, aircraft, buildings, mountains)

## Usage Example

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
from astropy.time import Time
from astropy import units as u

# Observer location
observer = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
time = Time('2020-01-01 12:00:00')

# Satellite in ITRS
sat_itrs = ITRS(x=...*u.km, y=...*u.km, z=...*u.km, obstime=time)

# Direct transformation to AltAz (new path)
sat_altaz = sat_itrs.transform_to(AltAz(obstime=time, location=observer))

# Direct transformation to HADec (new path)
sat_hadec = sat_itrs.transform_to(HADec(obstime=time, location=observer))

# Round-trip back to ITRS
sat_itrs_back = sat_altaz.transform_to(ITRS(obstime=time))
```

## Benefits

1. **Simpler**: Direct path without intermediate frames (GCRS, CIRS)
2. **More Accurate**: Appropriate for nearby objects (satellites, aircraft, terrestrial targets)
3. **More Intuitive**: ITRS coordinates stay Earth-fixed as expected
4. **Faster**: Fewer transformation steps in the coordinate graph
5. **Better Documentation**: Clear explanation of the approach for users

## Backward Compatibility

The implementation:
- Adds new transformation paths without removing existing ones
- The coordinate transformation graph will choose the most direct path automatically
- Existing code continues to work unchanged
- Tests verify consistency with existing behavior where appropriate

## Testing

All tests are designed to verify:
- Geometric correctness (overhead objects appear at expected coordinates)
- Round-trip accuracy (transforming to observed frame and back preserves coordinates)
- Multiple locations (robust across various Earth positions)
- Time-invariant behavior (ITRS coordinates stay Earth-fixed)

## References

- Original motivation from issue #13319
- Concept code provided in the issue description
- Related test: `test_straight_overhead()` in existing tests
- ITRS documentation: International Terrestrial Reference System
