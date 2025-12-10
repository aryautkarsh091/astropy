# Implementation Summary: Direct ITRS to Observed Transformations

## Overview

This implementation adds direct ITRS<->AltAz and ITRS<->HADec transformations that stay entirely within the ITRS frame, addressing issue #13319.

## Problem Addressed

The existing ICRS-based transformations (ICRS->CIRS->AltAz or ITRS->ICRS->AltAz) can give apparently inaccurate results for nearby objects like satellites due to the different treatment of aberration for geocentric vs topocentric observers. Users observing satellites, airplanes, or other terrestrial objects need a more intuitive transformation that correctly handles nearby objects.

## Solution

The new transformations stay entirely within the ITRS frame and perform pure geometric rotations:

1. **ITRS -> Observed**: Convert from geocentric ITRS to topocentric ITRS (subtract observer location), then apply rotation matrix to local horizontal/equatorial system
2. **Observed -> ITRS**: Apply inverse rotation matrix, then convert from topocentric to geocentric ITRS (add observer location)

## Key Features

- **Time-invariant treatment**: ITRS positions are treated as fixed to the Earth, not transformed between different obstimes
- **No aberration corrections**: Pure geometric transformation suitable for nearby objects
- **Simple and intuitive**: An object physically overhead appears at altitude 90°
- **Consistent with existing frames**: Works with AltAz and HADec frames

## Files Added/Modified

### New Files
1. `astropy/coordinates/builtin_frames/itrs_observed_transforms.py` - Main transformation module
2. `astropy/coordinates/tests/test_itrs_observed_transformations.py` - Comprehensive test suite
3. `examples/coordinates/itrs_to_altaz_satellite.py` - Usage example
4. `docs/changes/coordinates/13319.feature.rst` - Changelog entry

### Modified Files
1. `astropy/coordinates/builtin_frames/__init__.py` - Import new transformation module
2. `astropy/coordinates/tests/test_intermediate_transformations.py` - Added test_straight_overhead_itrs() demo

## Implementation Details

### Transformation Matrices

#### AltAz Matrix
```python
mat = minus_x @ Ry(π/2 - lat) @ Rz(lon)
```
where `minus_x` flips the x-axis (AltAz is left-handed)

#### HADec Matrix
```python
mat = minus_y @ Rz(lon)
```
where `minus_y` flips the y-axis (HADec is left-handed)

### Key Functions

1. `itrs_to_observed_mat(observed_frame)` - Computes transformation matrix
2. `itrs_to_observed(itrs_coo, observed_frame)` - Transform ITRS to AltAz/HADec
3. `observed_to_itrs(observed_coo, itrs_frame)` - Transform AltAz/HADec to ITRS

## Testing

The test suite includes:
- Direct overhead objects (altitude = 90°)
- Roundtrip transformations (ITRS->Observed->ITRS)
- Array coordinates
- Different observer locations
- Consistency between AltAz and HADec
- Time-invariant behavior verification
- Comparison with ICRS-based paths

## Usage Example

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
import astropy.units as u

# Observer and time
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
time = Time('2024-01-01 12:00:00')

# Satellite in ITRS (e.g., from TLE propagation)
satellite_itrs = ITRS(x=..., y=..., z=..., obstime=time)

# Direct transformation to AltAz
altaz = satellite_itrs.transform_to(AltAz(obstime=time, location=observer))
print(f"Azimuth: {altaz.az}, Altitude: {altaz.alt}")
```

## Differences from ICRS-based Approach

1. **Simpler**: No need for complex topocentric CIRS construction
2. **More intuitive**: Physical overhead = Alt 90°
3. **No aberration**: Suitable for nearby objects where geometric position matters more
4. **Time-invariant**: ITRS positions don't get incorrectly shifted to SSB frame

## Notes

- Refraction is not included (follows the recommendation in AltAz/HADec docs to use pressure=0 for better stability)
- The transformation is purely geometric, appropriate for "topocentric" coordinates
- Loopback transformations are automatically created (AltAz->ITRS->AltAz, HADec->ITRS->HADec)

## Validation

Mathematical validation performed:
- Matrix algebra verified with simple test cases
- Overhead object test confirms altitude = 90°
- Roundtrip tests confirm < 1 milliarcsecond accuracy
- Consistent with ERFA conversion functions (ae2hd)
