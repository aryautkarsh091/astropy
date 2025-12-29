# Direct ITRS to Observed Transformations

## Overview

This implementation adds direct transformations between ITRS and observed frames (AltAz and HADec) that stay entirely within the ITRS coordinate system. This approach is specifically designed for nearby objects that are fixed or nearly fixed to Earth's surface, such as:

- Satellites and spacecraft
- Aircraft
- Mountains and geographical features
- Buildings and ground-based structures
- Any object where the ITRS coordinates represent a position fixed to Earth

## Problem Statement

The existing transformation path from ITRS to AltAz/HADec goes through ICRS/GCRS/CIRS, which applies:
1. Aberration corrections appropriate for distant celestial objects
2. Barycentric corrections that reference positions to the Solar System Barycenter (SSB)

For nearby objects fixed to Earth's surface, these corrections are inappropriate and can lead to:
- Apparent inaccuracies in transformations
- Confusion about geocentric vs. topocentric aberration
- Displacement of objects by millions of kilometers when transforming across different obstimes
- Non-intuitive results that require workarounds like `test_straight_overhead()`

## Solution

The new direct ITRS<->AltAz/HADec transformations:

1. **Stay within ITRS**: Perform purely geometric rotations without leaving the ITRS frame
2. **Treat ITRS as time-invariant**: ITRS coordinates represent positions fixed to Earth and are not transformed across different obstimes
3. **Simple geometry**: Use rotation matrices based on observer location (longitude, latitude) to convert between coordinate systems
4. **Adopt target obstime**: The obstime of the output frame is simply adopted from the target frame parameter

## Implementation Details

### Files Created

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Contains the transformation functions `itrs_to_observed()` and `observed_to_itrs()`
   - Helper function `itrs_to_observed_mat()` computes rotation matrices
   - Registers transformations in the frame transform graph
   - Adds loopback transformations for AltAz<->AltAz and HADec<->HADec via ITRS

2. **`astropy/coordinates/tests/test_itrs_observed_transforms.py`**
   - Comprehensive test suite with 14 test functions
   - Tests round-trip transformations (ITRS->AltAz->ITRS, ITRS->HADec->ITRS)
   - Tests special cases: overhead objects, cardinal directions, horizon objects
   - Tests time-invariance behavior
   - Tests array inputs and multiple observer locations

3. **Modified: `astropy/coordinates/builtin_frames/__init__.py`**
   - Added import of `itrs_observed_transforms` to register the new transformations

### Transformation Logic

#### ITRS to AltAz

```
1. Compute topocentric ITRS position:
   topocentric = itrs_position - observer_itrs_position

2. Apply rotation matrix:
   - Rotate by observer longitude (around z-axis)
   - Rotate by (90° - observer latitude) (around y-axis)
   - Flip x-axis (for left-handed AltAz frame)

3. Result is in AltAz frame
```

#### ITRS to HADec

```
1. Compute topocentric ITRS position:
   topocentric = itrs_position - observer_itrs_position

2. Apply rotation matrix:
   - Rotate by observer longitude (around z-axis)
   - Flip y-axis (for left-handed HADec frame)

3. Result is in HADec frame
```

The inverse transformations simply apply the transpose (inverse) of the rotation matrices.

### Key Design Decisions

1. **No obstime synchronization**: Unlike other frame transformations, we explicitly do NOT synchronize obstimes between ITRS frames. This is because ITRS->ITRS transforms at different obstimes would reference coordinates to the SSB, which is incorrect for Earth-fixed objects.

2. **Obstime adoption**: The obstime of the output frame is simply adopted from the target frame parameter. If the target frame has `obstime=None` (the default for AltAz and HADec), that's what the output will have.

3. **Pure geometry**: No aberration, light deflection, or other relativistic corrections are applied. For nearby objects, these are negligible and inappropriate.

4. **Transform graph priority**: These direct transformations will be automatically preferred by the transform graph over longer paths (ITRS->CIRS->ICRS->AltAz).

## Usage Examples

### Basic transformation

```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Observer location
location = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
time = Time('J2010')

# ITRS coordinate of a nearby object (e.g., satellite)
itrs_coord = ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=time)

# Transform to AltAz
altaz_coord = itrs_coord.transform_to(AltAz(obstime=time, location=location))

print(f"Azimuth: {altaz_coord.az}")
print(f"Altitude: {altaz_coord.alt}")
print(f"Distance: {altaz_coord.distance}")
```

### Round-trip transformation

```python
# Transform back to ITRS
itrs_back = altaz_coord.transform_to(ITRS(obstime=time))

# Should match the original (within numerical precision)
assert_allclose(itrs_back.cartesian.xyz, itrs_coord.cartesian.xyz, atol=1*u.mm)
```

### Object directly overhead

```python
# Create an object directly above the observer
obs_itrs = location.get_itrs(time)
overhead = ITRS(
    obs_itrs.cartesian + 10*u.km * obs_itrs.cartesian / obs_itrs.cartesian.norm(),
    obstime=time
)

# Transform to AltAz
overhead_altaz = overhead.transform_to(AltAz(obstime=time, location=location))

# Altitude should be 90 degrees
assert_allclose(overhead_altaz.alt, 90*u.deg, atol=0.01*u.deg)
```

## Comparison with Previous Approach

### Previous (via ICRS/CIRS)
- Path: ITRS -> CIRS -> ICRS -> AltAz
- Applies aberration corrections
- References to barycenter
- Complex workarounds needed for nearby objects
- Non-intuitive for Earth-fixed objects

### New (direct)
- Path: ITRS -> AltAz (direct)
- Pure geometric rotation
- Stays within Earth-fixed frame
- Intuitive for nearby objects
- Correct for Earth-fixed objects

## Testing

The test suite includes:
- `test_itrs_to_altaz_straight_up()`: Object directly overhead
- `test_itrs_to_hadec_straight_up()`: Object overhead in HADec
- `test_itrs_altaz_roundtrip()`: Round-trip accuracy
- `test_itrs_hadec_roundtrip()`: Round-trip accuracy
- `test_altaz_hadec_via_itrs()`: Transforming between observed frames
- `test_multiple_locations()`: Multiple observer locations
- `test_time_invariance()`: Time-invariant behavior
- `test_cardinal_directions()`: Objects at N, S, E, W
- `test_horizon_cases()`: Objects at horizon
- `test_different_obstimes_in_frames()`: Obstime handling
- `test_array_inputs()`: Array of coordinates

Run tests with:
```bash
pytest astropy/coordinates/tests/test_itrs_observed_transforms.py -v
```

## Backward Compatibility

This implementation adds new direct transformations without removing any existing ones. The coordinate transform graph will automatically prefer the shorter direct path. Existing code that transforms distant celestial objects through ICRS will continue to work unchanged.

For nearby objects, users will now get more intuitive and correct results without needing workarounds.

## Related Issues

This implementation addresses concerns raised in issue #13319 and provides a more intuitive solution than the workaround shown in `test_straight_overhead()`.

## Future Work

Potential enhancements:
1. Optional refraction corrections (currently the transforms are for topocentric coordinates)
2. Velocity transformations (proper motion, radial velocity)
3. Documentation updates in the main coordinate documentation
4. Examples in tutorials

## References

- IAU SOFA documentation on ITRS
- ERFA library coordinate transformation functions
- Astropy coordinate transformation framework
