# Direct ITRS to Observed Transformations Implementation Notes

## Overview

This implementation adds direct transformation functions between ITRS and observed frames (AltAz and HADec) that stay entirely within the ITRS frame. This approach is more intuitive and accurate for nearby objects (satellites, mountains, buildings) where the standard ICRS-based transformations can introduce confusion due to aberration effects.

## Key Features

1. **Stays Within ITRS**: Transformations don't reference coordinates to the SSB, keeping them tied to the rotating Earth.

2. **Time Invariant Treatment**: ITRS coordinates are treated as time invariant, which is appropriate for Earth-fixed objects.

3. **Simple Rotation-Based**: The transformations are pure rotations based on the observer's location, without time-dependent transformations or aberration corrections.

4. **Resolves Geocentric vs Topocentric Aberration Confusion**: By staying in ITRS, we avoid the problematic situation where objects appear offset due to aberration being applied differently at geocentric vs topocentric reference points.

## Implementation Details

### Files Added

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - New transformation module containing the direct ITRS <-> AltAz/HADec transforms
   - Registered in `__init__.py` to ensure transforms are loaded

2. **`astropy/coordinates/tests/test_itrs_observed_transformations.py`**
   - Comprehensive test suite for the new transformations
   - Tests include:
     - Straight overhead objects (key use case)
     - Roundtrip transformations
     - Time invariance
     - Consistency between AltAz and HADec
     - Realistic examples (satellites, mountains)
     - Distance preservation

### Transformation Mathematics

#### ITRS to AltAz

The transformation consists of:
1. Compute topocentric ITRS vector: `topo = geocentric_obj - geocentric_observer`
2. Apply rotation matrix: `altaz = R_altaz(lon, lat) @ topo`

Where R_altaz is:
```
R_altaz = [-I_x] @ Ry(π/2 - lat) @ Rz(lon)
```

The `-I_x` (flip x-axis) accounts for AltAz being a left-handed coordinate system.

#### ITRS to HADec

Similar to AltAz but simpler:
1. Compute topocentric ITRS vector
2. Apply rotation matrix: `hadec = R_hadec(lon) @ topo`

Where R_hadec is:
```
R_hadec = [-I_y] @ Rz(lon)
```

The `-I_y` (flip y-axis) accounts for HADec being a left-handed coordinate system.

#### Inverse Transformations

Since rotation matrices are orthogonal:
```
R^(-1) = R^T
```

So the inverse transforms simply use the transpose of the forward transformation matrices.

### Design Decisions

#### Multiple Transformation Paths

The implementation adds new transformation paths through ITRS, which coexist with the existing paths through ICRS:

- **Via ICRS**: AltAz <-> ICRS <-> AltAz (existing)
- **Via ITRS**: AltAz <-> ITRS <-> AltAz (new)

The transform graph will use the shortest/most appropriate path. For nearby objects in ITRS, the direct path is preferable and more accurate.

#### Time Handling

The key insight is that ITRS<->ITRS transforms with different obstimes are problematic because they reference coordinates to the SSB. For Earth-fixed objects, we want to stay in the rotating ITRS frame. Therefore:

- When transforming ITRS -> Observed, we use the ITRS position as-is (time invariant)
- The obstime from the target observed frame is adopted for the output
- No ITRS->ITRS transform is performed to "synchronize" times

This is the major difference from the ICRS-based approach and resolves the issues with nearby objects.

## Use Cases

### 1. Satellite Tracking

```python
# Satellite position in ITRS (from TLE or other source)
sat_itrs = ITRS(x=..., y=..., z=..., obstime=time)

# Direct transform to observer's AltAz
sat_altaz = sat_itrs.transform_to(AltAz(obstime=time, location=observer))
```

This gives the correct apparent position without aberration confusion.

### 2. Terrestrial Object Observation

```python
# Mountain peak as EarthLocation
peak = EarthLocation(lon=..., lat=..., height=...)
peak_itrs = peak.get_itrs(time)

# Transform to observer's frame
peak_altaz = peak_itrs.transform_to(AltAz(obstime=time, location=valley))
```

### 3. Building/Tower Observation

Similar to the mountain case - any Earth-fixed structure can be easily transformed to observer coordinates.

## Comparison with ICRS-based Approach

### ICRS-based (existing)

Pros:
- Handles stellar aberration correctly for distant objects
- Consistent with astrometric standards
- Works for objects at arbitrary distances

Cons:
- Confusing for nearby objects due to geocentric vs topocentric aberration
- Requires workaround (test_straight_overhead pattern) for Earth-fixed objects
- ITRS->ITRS transforms reference to SSB, losing Earth-fixed nature

### ITRS-based (new)

Pros:
- Intuitive for nearby, Earth-fixed objects
- Direct, simple transformations
- No aberration confusion
- Preserves Earth-fixed nature of ITRS

Cons:
- Not appropriate for distant celestial objects
- Doesn't account for stellar aberration (by design)

Both approaches are valid; users should choose based on their use case:
- **Distant objects (stars, galaxies)**: Use ICRS-based path
- **Nearby objects (satellites, mountains)**: Use ITRS-based path

## Testing

The test suite covers:

1. **Basic Correctness**: Objects directly overhead appear at Alt=90° or HA=0°
2. **Roundtrip Consistency**: ITRS -> Observed -> ITRS preserves coordinates
3. **Frame Consistency**: Transforms via AltAz and HADec are consistent
4. **Time Invariance**: ITRS positions don't change with different obstimes
5. **Realistic Scenarios**: Satellite tracking, mountain observation
6. **Numerical Accuracy**: Distance preservation, matrix orthogonality

## Future Enhancements

Potential additions (not implemented in this PR):

1. **Refraction Correction**: Could add refraction handling similar to ICRS-based transforms
2. **Proper Motion**: For objects with velocity in ITRS
3. **Documentation**: User guide explaining when to use ITRS vs ICRS paths
4. **Performance**: Benchmarking and optimization if needed

## References

- Issue #13319: Discussion of the problem this solves
- `test_straight_overhead()`: The workaround pattern that inspired this implementation
- ITRS definition: International Terrestrial Reference System
- WGS84: World Geodetic System 1984 (used for lat/lon/height)
