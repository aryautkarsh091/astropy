# ITRS to Observed Transformations - Implementation Summary

## Overview

This implementation adds direct transformations between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec) that stay entirely within the ITRS reference frame. This solves a long-standing issue with satellite and near-Earth object observations.

## Problem Statement

Previously, users observing satellites, airplanes, or other near-Earth objects experienced confusion and apparent inaccuracies when transforming from ITRS to AltAz/HADec coordinates. The issues were:

1. **No direct path**: Users had to go through intermediate frames (ICRS, GCRS, or CIRS)
2. **Aberration confusion**: Geocentric vs topocentric aberration corrections led to unintuitive results
3. **Time handling**: ITRS->ITRS transforms at different obstimes referenced positions to the Solar System Barycenter (SSB) instead of keeping them Earth-fixed, causing positions to drift millions of kilometers

## Solution

The new implementation provides direct ITRS<->AltAz and ITRS<->HADec transformations that:

1. **Stay within ITRS**: No intermediate frame transformations needed
2. **Treat positions as Earth-fixed**: ITRS coordinates are time-invariant
3. **Simple rotation matrices**: Pure geometric transformations based on observer location
4. **No aberration corrections**: Appropriate for Earth-bound objects

## Files Modified/Created

### New Files

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Contains the new transformation functions
   - Implements `itrs_to_observed()` and `observed_to_itrs()`
   - Helper function `itrs_to_observed_mat()` creates rotation matrices
   - Registers loopback transformations for AltAz<->AltAz and HADec<->HADec via ITRS

2. **`astropy/coordinates/tests/test_itrs_observed_transformations.py`**
   - Comprehensive test suite for the new transformations
   - Tests straight-overhead cases, round-tripping, time invariance
   - Validates consistency with existing CIRS path for comparison

3. **`docs/changes/coordinates/13319.feature.rst`**
   - Changelog entry documenting the new feature

### Modified Files

1. **`astropy/coordinates/builtin_frames/__init__.py`**
   - Added import for `itrs_observed_transforms` module
   - This registers the transformations in the frame transform graph

2. **`astropy/coordinates/builtin_frames/itrs.py`**
   - Enhanced docstring with examples and notes
   - Documents the new direct transformations
   - Provides usage examples for satellite observation

## Implementation Details

### Transformation Matrices

#### ITRS to AltAz

```python
mat = minus_x @ Ry(90° - lat) @ Rz(lon)
```

Where:
- `Rz(lon)`: Rotate to align with observer's meridian
- `Ry(90° - lat)`: Rotate to align with local horizontal plane
- `minus_x`: Flip x-axis (AltAz is left-handed: East is negative x)

#### ITRS to HADec

```python
mat = minus_y @ Rz(lon)
```

Where:
- `Rz(lon)`: Rotate to align with observer's meridian
- `minus_y`: Flip y-axis (HADec is left-handed: South is negative y)

### Algorithm

**ITRS to Observed:**
1. Get observer's ITRS position from `location.get_itrs()`
2. Compute topocentric ITRS vector: `object - observer`
3. Apply rotation matrix: `observed = mat @ topocentric_itrs`
4. Return observed frame with result

**Observed to ITRS:**
1. Apply inverse rotation: `topocentric_itrs = mat.T @ observed`
2. Get observer's ITRS position
3. Compute geocentric position: `itrs = topocentric_itrs + observer`
4. Return ITRS frame with result

### Key Design Decisions

1. **Time Invariance**: The obstime of the ITRS input is ignored. The transformation adopts the obstime of the output frame. This is intentional and documented - ITRS positions should be Earth-fixed.

2. **No Refraction**: The implementation does not include refraction corrections. These can be handled separately by the existing pressure/temperature attributes in AltAz/HADec frames if needed.

3. **Loopback Transforms**: Added `_add_merged_transform()` calls to enable AltAz<->AltAz and HADec<->HADec transformations via ITRS as an intermediate.

4. **Use of Existing Infrastructure**: Leverages existing `rotation_matrix()` and `matrix_transpose()` utilities from `matrix_utilities.py`.

## Usage Examples

### Satellite Observation

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Ground station
location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
obstime = Time('2010-01-01T00:00:00')

# Satellite in ITRS (Earth-fixed coordinates)
satellite = ITRS(x=6500*u.km, y=1000*u.km, z=2000*u.km, obstime=obstime)

# Direct transform to AltAz
satellite_altaz = satellite.transform_to(AltAz(obstime=obstime, location=location))

print(f"Azimuth: {satellite_altaz.az}")
print(f"Altitude: {satellite_altaz.alt}")
print(f"Distance: {satellite_altaz.distance}")
```

### Overhead Object

```python
# Object directly overhead should have Alt=90°
location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
observer_itrs = location.get_itrs(obstime)

# 10 km straight up
radial = observer_itrs.cartesian / observer_itrs.cartesian.norm()
overhead = ITRS(observer_itrs.cartesian + radial * 10*u.km, obstime=obstime)

overhead_altaz = overhead.transform_to(AltAz(obstime=obstime, location=location))
# overhead_altaz.alt == 90°
```

## Testing

The test suite includes:

1. **Straight overhead tests**: Verify Alt=90° for overhead objects (AltAz) and HA=0, Dec=lat (HADec)
2. **Round-trip tests**: ITRS->AltAz->ITRS and ITRS->HADec->ITRS
3. **Multiple objects**: Array broadcasting works correctly
4. **Time invariance**: Same ITRS position gives same result at different obstimes
5. **Location dependence**: Same ITRS position gives different results at different observer locations
6. **Loopback transforms**: AltAz->ITRS->AltAz and HADec->ITRS->HADec
7. **Consistency check**: Comparison with existing CIRS path for validation

## Benefits

1. **Intuitive API**: Direct transformations for near-Earth objects
2. **Correct behavior**: ITRS positions stay Earth-fixed as expected
3. **Performance**: Simpler path with fewer matrix operations
4. **Documentation**: Clear examples for satellite observation use case
5. **Backward compatible**: Existing transformations still work; this adds a new path

## References

- Issue #13319: Original feature request
- `test_intermediate_transformations.py::test_straight_overhead()`: Previous workaround approach
- ITRS definition: International Earth Rotation and Reference Systems Service (IERS)

## Future Enhancements

Potential future work could include:

1. Adding optional refraction corrections within these transforms
2. Velocity transformations for moving objects (proper motion in ITRS)
3. Additional documentation examples for specific use cases (airplane tracking, etc.)
4. Performance benchmarks comparing to ICRS/CIRS paths
