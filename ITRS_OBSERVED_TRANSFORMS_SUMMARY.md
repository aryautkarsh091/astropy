# Direct ITRS to Observed Frame Transformations - Implementation Summary

## Overview

This implementation adds direct transformations between ITRS and observed frames (AltAz and HADec) that stay within the ITRS reference frame. This approach avoids the geocentric vs topocentric aberration issues that arise when transforming through intermediate frames like CIRS or GCRS.

## Problem Statement

Users observing nearby objects (satellites, aircraft, terrestrial targets) have encountered issues with apparent inaccuracy in ITRS to AltAz transformations. The problem stems from the way geocentric vs topocentric aberration is handled when going through intermediate reference frames.

The previous transformation path (ITRS → CIRS → AltAz) would apply aberration corrections that are appropriate for distant celestial objects but not for nearby Earth-orbiting objects whose positions are naturally expressed in ITRS.

## Solution

The new implementation provides direct transformations:
- ITRS ↔ AltAz
- ITRS ↔ HADec

These transformations:

1. **Treat ITRS coordinates as time-invariant**: ITRS positions are tied to the rotating Earth, not to the solar system barycenter. An ITRS→ITRS transform at different obstimes would incorrectly reference coordinates to the SSB.

2. **Use simple rotation matrices**: The transformations involve only:
   - Converting from geocentric to topocentric ITRS coordinates (vector subtraction)
   - Applying rotation matrices to convert between coordinate systems
   - No aberration, light-time, or other corrections that are appropriate for distant objects

3. **Maintain accuracy for nearby objects**: For objects like satellites where the position is naturally expressed in ITRS, this approach gives the physically correct result.

## Implementation Details

### File: `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`

The core transformation functions:

1. **`itrs_to_observed_mat(observed_frame)`**: Computes the rotation matrix from topocentric ITRS to the observed frame (AltAz or HADec).

2. **`itrs_to_observed(itrs_coo, observed_frame)`**: Transforms ITRS coordinates to observed frames by:
   - Computing topocentric ITRS position (subtracting observer location)
   - Applying the rotation matrix
   - Returning coordinates in the observed frame

3. **`observed_to_itrs(observed_coo, itrs_frame)`**: Inverse transformation from observed frames back to ITRS.

### Rotation Matrices

For **AltAz**:
- Rotate by longitude around Z-axis
- Rotate by (90° - latitude) around Y-axis
- Apply left-hand flip (negate X)
- This gives the standard Alt-Az convention (N=0°, E=90°)

For **HADec**:
- Rotate by longitude around Z-axis
- Apply left-hand flip (negate Y)
- This gives the Hour Angle - Declination system

### Tests: `astropy/coordinates/tests/test_itrs_observed_transforms.py`

Comprehensive tests covering:
- Straight overhead objects (should give Alt=90°, HA=0)
- Round-trip transformations (ITRS→AltAz→ITRS)
- Time-invariance verification
- Different observer locations
- Array inputs
- Edge cases (poles, equator)
- Coordinates with distance information

### Key Test Case

The critical test from `test_straight_overhead()`:
```python
# Object 10km above observer at same lat/lon
obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

itrs_obj = obj.get_itrs(t)
aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

# Should be exactly 90 degrees
assert aa.alt == 90*u.deg  # (within 1 mas)
```

This test passes with the direct ITRS→AltAz transformation but would fail with the old ITRS→CIRS→AltAz path due to aberration effects.

## Usage Example

```python
from astropy import units as u
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time

# Define observer and time
location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)
time = Time('2020-01-01 12:00:00')

# Satellite position in ITRS (e.g., from TLE propagation)
satellite = ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=time)

# Direct transformation to AltAz
altaz = satellite.transform_to(AltAz(obstime=time, location=location))

print(f"Azimuth: {altaz.az}, Altitude: {altaz.alt}")
```

## Benefits

1. **Physical Correctness**: For nearby objects whose natural reference frame is ITRS (satellites, aircraft, etc.), this gives the physically correct transformation.

2. **Simplicity**: No need for the non-intuitive workaround described in `test_straight_overhead()`.

3. **Performance**: Direct transformation is faster than going through intermediate frames.

4. **Clarity**: Makes it clear that ITRS coordinates are tied to the Earth, not the barycenter.

## Backward Compatibility

The new transformations are registered in the frame transformation graph alongside existing transformations. The graph will automatically select the most direct path, so:

- ITRS ↔ AltAz will now use the direct transformation
- ITRS ↔ HADec will now use the direct transformation
- All other transformation paths remain unchanged

Existing code will automatically benefit from the new, more accurate transformations for nearby objects without any code changes required.

## Files Changed

1. **New Files**:
   - `astropy/coordinates/builtin_frames/itrs_observed_transforms.py` - Core transformation implementation
   - `astropy/coordinates/tests/test_itrs_observed_transforms.py` - Comprehensive test suite
   - `docs/changes/coordinates/13319.feature.rst` - Changelog entry
   - `examples/itrs_to_observed_example.py` - Usage examples

2. **Modified Files**:
   - `astropy/coordinates/builtin_frames/__init__.py` - Added import for new transformations

## References

- GitHub Issue: #13319
- Original concept code provided in issue description
- Related test: `test_straight_overhead()` in `test_intermediate_transformations.py`

## Future Work

Possible enhancements:
- Add refraction corrections for AltAz/HADec (if requested)
- Add documentation examples in the coordinate frames guide
- Consider adding similar direct transformations for other nearby object use cases
