# Implementation Summary: Direct ITRS to Observed Transformations

## Overview

This implementation adds direct coordinate transformations between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec) that stay entirely within the ITRS frame, avoiding the complications of aberration corrections that are inappropriate for nearby terrestrial objects.

## Files Created/Modified

### New Files

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Main implementation module
   - Contains transformation functions and rotation matrix generation
   - ~160 lines of code
   - Key functions:
     - `itrs_to_observed_mat()`: Creates rotation matrices
     - `itrs_to_observed()`: ITRS→AltAz/HADec transformation
     - `observed_to_itrs()`: AltAz/HADec→ITRS transformation

2. **`astropy/coordinates/tests/test_itrs_observed_transformations.py`**
   - Comprehensive test suite
   - ~280 lines of code
   - 10 test functions covering:
     - Straight overhead observations
     - Round-trip transformations
     - Unit spherical representations
     - Time invariance
     - Different observer locations
     - Array coordinates
     - Satellite-like objects

3. **`examples/coordinates/itrs_satellite_example.py`**
   - Practical usage examples
   - Demonstrates satellite and mountain observations
   - Shows round-trip transformations

4. **`ITRS_OBSERVED_TRANSFORMS.md`**
   - Detailed documentation
   - Usage examples
   - API reference
   - Comparison with traditional approach

5. **`CHANGELOG_ITRS_TRANSFORMS.rst`**
   - Changelog entry for this feature
   - User-facing documentation

### Modified Files

1. **`astropy/coordinates/builtin_frames/__init__.py`**
   - Added import for `itrs_observed_transforms` module
   - Ensures transforms are registered in the frame transform graph

## Technical Implementation

### Transformation Approach

The implementation uses simple rotation matrices based on observer location:

```python
# For ITRS to AltAz:
M_AltAz = [-I_x] @ R_y(90° - lat) @ R_z(lon)

# For ITRS to HADec:
M_HADec = [-I_y] @ R_z(lon)
```

### Key Design Decisions

1. **Time Invariance**: ITRS coordinates are treated as time-invariant, preventing positions from drifting with Earth's orbit

2. **Geocentric Input**: Transformations expect geocentric ITRS coordinates and automatically handle topocentric conversion

3. **Unit Spherical Support**: Special handling for UnitSphericalRepresentation to avoid unit conversion errors

4. **No Aberration**: Deliberately omits aberration corrections as they're inappropriate for nearby Earth-fixed objects

## Test Results

All 10 tests pass successfully:

```
test_itrs_to_altaz_straight_overhead    PASSED
test_itrs_to_hadec_straight_overhead    PASSED
test_itrs_altaz_roundtrip              PASSED
test_itrs_hadec_roundtrip              PASSED
test_itrs_observed_nodist              PASSED
test_itrs_observed_time_invariance     PASSED
test_itrs_observed_different_locations PASSED
test_itrs_observed_array_coordinates   PASSED
test_itrs_observed_satellite_like      PASSED
test_compare_itrs_and_cirs_paths       PASSED
```

## Use Cases

### Primary Use Cases

1. **Satellite Tracking**: Direct transformation from TLE-derived ITRS positions to observer's AltAz
2. **Aircraft Observation**: Real-time tracking of aircraft positions
3. **Terrestrial Features**: Observing mountains, buildings, or other Earth-fixed structures
4. **Ground Station Operations**: Antenna pointing for satellite communications

### Example: Satellite Observation

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation, CartesianRepresentation
from astropy.time import Time
from astropy import units as u

# Observer location
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg)
obs_time = Time('2020-01-01T00:00:00')

# Satellite position (from TLE or other source)
satellite_xyz = [6800, 0, 0] * u.km
satellite_itrs = ITRS(CartesianRepresentation(satellite_xyz), obstime=obs_time)

# Direct transformation to AltAz
satellite_altaz = satellite_itrs.transform_to(AltAz(location=observer, obstime=obs_time))

print(f"Point telescope to: Alt={satellite_altaz.alt}, Az={satellite_altaz.az}")
```

## Benefits

1. **Simplicity**: Single-step transformation instead of multi-hop through ICRS/GCRS/CIRS
2. **Intuitive**: Matches users' mental model for Earth-fixed objects
3. **Accurate**: Avoids inappropriate aberration corrections for nearby objects
4. **Efficient**: Fewer computational steps than traditional approach
5. **Time-Invariant**: ITRS positions don't drift with Earth's orbital motion

## Backward Compatibility

- **Fully backward compatible**: Existing transformations remain unchanged
- **Transparent**: Transform graph automatically chooses appropriate path
- **No breaking changes**: All existing code continues to work
- **Additional path**: Provides an alternative transformation route

## Integration

The transforms are automatically registered when the `astropy.coordinates` module is imported:

```python
from astropy.coordinates import ITRS, AltAz
# Transforms are now available
```

The transform graph automatically selects the most appropriate path based on:
- Frame types
- Available intermediate frames
- Transform priorities

## Future Enhancements

Potential improvements for future versions:

1. **Refraction Corrections**: Optional atmospheric refraction (currently omitted)
2. **Velocity Transformations**: Support for differential coordinates (velocities)
3. **Additional Documentation**: More examples for specific use cases
4. **Performance Optimization**: Further optimization of rotation matrix calculations
5. **Integration with TLE Libraries**: Direct support for satellite TLE formats

## Conclusion

This implementation successfully addresses the recurring issues users experienced with ITRS to observed frame transformations for nearby objects. By providing a direct, intuitive transformation path that stays within the ITRS frame, it makes satellite and terrestrial object observation much more straightforward while maintaining full backward compatibility with existing code.

The comprehensive test suite ensures reliability, and the detailed documentation provides clear guidance for users encountering this common use case.
