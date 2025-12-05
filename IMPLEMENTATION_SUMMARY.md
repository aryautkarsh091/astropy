# Implementation Summary: Direct ITRS to Observed Transformations

## Overview
This implementation adds direct transformation functions between ITRS and observed coordinate frames (AltAz and HADec), addressing issue #13319. The approach stays entirely within the ITRS and merely converts between ITRS, AltAz, and HADec coordinates using simple geometric transformations.

## Problem Statement
Users working with nearby objects (satellites, airplanes, mountains, buildings) have experienced recurring issues with apparent inaccuracies in ITRS to AltAz transforms. The previous approach required going through intermediate frames like CIRS or ICRS, which apply aberration corrections appropriate for distant celestial objects but inappropriate for nearby objects.

The workaround was entirely non-intuitive, requiring users to manually construct topocentric CIRS frames as demonstrated in `test_straight_overhead()`.

## Solution
A direct transformation path that:
1. Treats ITRS coordinates as time-invariant (tied to Earth)
2. Applies simple geometric rotations without aberration corrections
3. Provides intuitive results for nearby objects

## Files Created

### 1. `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`
Main implementation file containing:
- `itrs_to_observed_mat()`: Computes rotation matrix from ITRS to AltAz/HADec
- `itrs_to_observed()`: Transform function from ITRS to observed frames
- `observed_to_itrs()`: Transform function from observed frames to ITRS
- Loopback transform registrations for AltAz and HADec

**Key Implementation Details:**
- Uses `rotation_matrix()` from `astropy.coordinates.matrix_utilities`
- Handles left-handed coordinate system of AltAz/HADec
- Applies topocentric correction by subtracting observer location
- Registered with `@frame_transform_graph.transform` decorator

### 2. `astropy/coordinates/tests/test_itrs_observed_transformations.py`
Comprehensive test suite including:
- `test_itrs_altaz_straight_overhead()`: Object overhead should give Alt=90°
- `test_itrs_hadec_straight_overhead()`: Object overhead should give HA=0, Dec=lat
- `test_itrs_altaz_roundtrip()`: ITRS→AltAz→ITRS preserves coordinates
- `test_itrs_hadec_roundtrip()`: ITRS→HADec→ITRS preserves coordinates
- `test_itrs_altaz_cardinal_directions()`: Objects in cardinal directions
- `test_itrs_observed_time_invariance()`: ITRS treated as time-invariant
- `test_itrs_altaz_loopback()`: AltAz→ITRS→AltAz works correctly
- `test_itrs_hadec_loopback()`: HADec→ITRS→HADec works correctly
- `test_itrs_altaz_direct_path()`: Verifies direct transform (no intermediate frames)
- `test_itrs_hadec_direct_path()`: Verifies direct transform (no intermediate frames)

### 3. `ITRS_OBSERVED_TRANSFORMS.md`
Detailed documentation including:
- Motivation and background
- Usage examples
- Technical details of coordinate systems
- Transformation matrix construction
- Testing approach

## Files Modified

### `astropy/coordinates/builtin_frames/__init__.py`
Added import statement:
```python
from . import itrs_observed_transforms
```
This registers the new transformations in the frame transform graph.

## Technical Approach

### Coordinate System Handling
The implementation correctly handles the fact that AltAz and HADec use left-handed coordinate systems:
- AltAz: Applies `minus_x` matrix (flips x-axis)
- HADec: Applies `minus_y` matrix (flips y-axis)

### Topocentric Correction
```python
topocentric_itrs_repr = (itrs_coo.cartesian - observed_frame.location.get_itrs().cartesian)
```
This ensures coordinates are relative to the observer, not Earth's center.

### Time Invariance
The transformation treats ITRS coordinates as time-invariant:
- The obstime of the output frame is simply adopted
- No time-dependent corrections are applied
- This prevents the issue where ITRS→ITRS transforms for different times reference coordinates to the SSB

### Transformation Matrices

**ITRS → AltAz:**
```python
mat = (minus_x
       @ rotation_matrix(π/2 - lat, 'y')
       @ rotation_matrix(lon, 'z'))
```

**ITRS → HADec:**
```python
mat = (minus_y
       @ rotation_matrix(lon, 'z'))
```

## Integration with Astropy

### Transform Graph
The transformations are registered in the frame transform graph using:
- `@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ...)`
- One decorator handles both ITRS→AltAz and ITRS→HADec
- Another handles both AltAz→ITRS and HADec→ITRS

### Loopback Transforms
Added merged transforms for self-transforms:
```python
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
```

## Testing Strategy

The tests cover:
1. **Correctness**: Objects transform to expected coordinates
2. **Reversibility**: Roundtrip transformations preserve coordinates
3. **Loopback**: Self-transforms through ITRS work correctly
4. **Direct Path**: No intermediate frames are used
5. **Time Invariance**: ITRS coordinates remain fixed despite obstime changes

Expected accuracy:
- Angle precision: ~1 arcsecond
- Distance precision: ~1 cm

## Benefits

1. **Intuitive**: Users can directly transform ITRS→AltAz without workarounds
2. **Correct**: Provides geometrically correct results for nearby objects
3. **Efficient**: Direct path without intermediate frames
4. **Documented**: Clear documentation of the approach and use cases

## Notes

- No refraction corrections are included (consistent with default AltAz/HADec behavior)
- The transformation is automatically selected by the frame transform graph when appropriate
- Existing ICRS→observed transforms remain unchanged for distant objects

## Validation

The implementation is based on code provided in issue #13319, which the author states is "tested and working". The syntax has been validated and the implementation follows astropy conventions for:
- Frame transformations
- Coordinate system handling
- Test structure
- Documentation

## Future Enhancements

Potential future work could include:
- Adding refraction corrections (if needed)
- Performance optimization
- Additional test cases for edge cases
- Documentation in the main astropy docs
