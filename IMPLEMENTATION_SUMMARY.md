# Implementation Summary: Direct ITRS to Observed Transformations

## What Was Implemented

This implementation adds direct coordinate transformations between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec), as requested in the GitHub issue.

## Files Changed/Created

### New Files

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Contains the direct transformation functions
   - Implements `itrs_to_observed()` for ITRS → AltAz/HADec
   - Implements `observed_to_itrs()` for AltAz/HADec → ITRS
   - Implements `itrs_to_observed_mat()` helper for rotation matrices

2. **`astropy/coordinates/tests/test_itrs_observed_transformations.py`**
   - Comprehensive test suite for the new transformations
   - Tests basic transformations, roundtrip consistency, time invariance
   - Tests realistic scenarios (satellite tracking, overhead objects)
   - Tests array handling for multiple targets

3. **`ITRS_OBSERVED_TRANSFORMS_EXPLANATION.md`**
   - Detailed documentation explaining the approach
   - Usage examples and mathematical details
   - Notes on when to use direct vs traditional transforms

### Modified Files

1. **`astropy/coordinates/builtin_frames/__init__.py`**
   - Added import for `itrs_observed_transforms` module
   - This registers the new transformations with the frame graph

## Key Implementation Details

### Mathematical Approach

The transformations use simple rotation matrices without aberration corrections:

**ITRS to AltAz:**
```
M_AltAz = M_flip_x @ R_y(π/2 - φ) @ R_z(λ)
```
Where:
- λ = observer longitude (radians)
- φ = observer latitude (radians)
- M_flip_x = diag(-1, 1, 1) for left-handed frame
- R_z(λ) = rotation about z-axis by λ
- R_y(π/2 - φ) = rotation about y-axis by (π/2 - φ)

**ITRS to HADec:**
```
M_HADec = M_flip_y @ R_z(λ)
```
Where:
- M_flip_y = diag(1, -1, 1) for left-handed frame

### Transformation Steps

**ITRS → AltAz/HADec:**
1. Compute topocentric ITRS position: `target - observer`
2. Apply rotation matrix to get local coordinates
3. Return coordinate in observed frame

**AltAz/HADec → ITRS:**
1. Apply inverse rotation (matrix transpose)
2. Add observer's ITRS position to get geocentric coordinates
3. Return coordinate in ITRS frame

### Time Handling

Critical feature: **ITRS positions are treated as time-invariant**

The implementation does NOT synchronize obstimes because:
- ITRS coordinates are tied to Earth's surface
- Transforming ITRS→ITRS with different obstimes incorrectly references to SSB
- For nearby objects, position should stay fixed to Earth

### Frame Registration

The transformations are registered via decorators:
```python
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    ...
```

This makes them automatically available when astropy.coordinates is imported.

## Benefits

1. **Intuitive for Nearby Objects**: No confusing aberration issues for satellites, aircraft, etc.
2. **Mathematically Simple**: Pure geometric rotations, easy to understand and verify
3. **Computationally Efficient**: No expensive astronomical calculations needed
4. **Backward Compatible**: Doesn't affect existing ICRS/CIRS-based transforms
5. **Time Stable**: ITRS positions stay fixed to Earth as expected

## Use Cases

Perfect for:
- Satellite and spacecraft tracking
- Aircraft and drone observation
- Terrestrial features (mountains, buildings, towers)
- Ground-based radar and optical tracking systems
- Any objects within a few Earth radii

Not appropriate for:
- Distant astronomical objects (stars, planets, galaxies)
- High-precision astrometry requiring aberration corrections
- Objects at significant fraction of AU from Earth

## Testing Strategy

The test suite covers:

1. **Basic Functionality**
   - Zenith points transform to alt=90°
   - Overhead objects at correct positions

2. **Mathematical Correctness**
   - Roundtrip ITRS → AltAz → ITRS preserves coordinates
   - Roundtrip ITRS → HADec → ITRS preserves coordinates
   - Matrix orthogonality and handedness

3. **Physical Scenarios**
   - Satellite tracking at realistic altitudes
   - Multiple targets handled correctly
   - Distance calculations accurate

4. **Frame Consistency**
   - AltAz and HADec give consistent results
   - Conversion between frames matches ERFA calculations

5. **Time Handling**
   - ITRS positions stay fixed to Earth
   - Obstime changes only affect coordinate representation

## Validation

The implementation matches the code snippet provided in the original issue, with enhancements:

1. ✅ Uses same rotation matrix construction
2. ✅ Treats ITRS as time-invariant
3. ✅ Handles both AltAz and HADec frames
4. ✅ Uses matrix transpose for inverse transforms
5. ✅ Properly registered with frame transform graph
6. ✅ Includes comprehensive documentation
7. ✅ Includes test suite

## Code Quality

- Follows astropy coding conventions
- Includes docstrings for all functions
- Type hints in documentation
- Clear comments explaining approach
- BSD 3-clause license header

## Next Steps for Maintainers

To fully integrate this feature:

1. **Review the implementation** for correctness and style
2. **Run the test suite** to verify functionality
3. **Check backward compatibility** with existing tests
4. **Consider documentation** updates in main docs
5. **Evaluate refraction** support (currently delegated to AltAz/HADec attributes)
6. **Performance testing** for large arrays
7. **Consider deprecation** of old workarounds once this stabilizes

## Performance Considerations

The direct transforms should be faster than ICRS/CIRS path because:
- No expensive astronomical calculations (precession, nutation, etc.)
- No aberration or light deflection computations
- Just simple rotation matrices
- No IERS table lookups needed (except for polar motion if used)

## Known Limitations

1. **No refraction in transform itself** (handled by AltAz/HADec frame attributes)
2. **Assumes rigid Earth** (no tidal deformations or plate tectonics)
3. **Uses WGS84 ellipsoid** for geodetic coordinates
4. **Polar motion effects** depend on IERS data availability

## Compatibility Notes

- Requires numpy for matrix operations
- Uses astropy.units for quantity handling
- Compatible with astropy's coordinate differential system
- Works with both scalar and array coordinates
- Thread-safe (no global state)

## Related Issues/PRs

- Issue #13319: Original issue requesting this feature
- `test_straight_overhead()`: Test showing the old workaround
- ITRS specification: IERS Technical Notes

## Conclusion

This implementation provides a direct, intuitive, and efficient path for transforming between ITRS and observed frames, specifically designed for nearby terrestrial objects. It solves the long-standing issue of confusing aberration effects and ITRS time handling, making astropy more user-friendly for satellite tracking and similar applications.
