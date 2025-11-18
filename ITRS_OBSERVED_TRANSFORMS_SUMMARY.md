# Direct ITRS to Observed Transformations

## Summary

This implementation adds direct transformation functions between ITRS and "observed" coordinate systems (AltAz and HADec). This approach stays entirely within the ITRS frame and is designed for observing nearby objects like satellites, airplanes, and terrestrial features.

## Motivation

Previously, transforming from ITRS to AltAz or HADec required going through ICRS, which involves:
1. Complex geocentric vs topocentric aberration corrections
2. Confusion for users observing nearby objects
3. Issues with ITRS->ITRS transforms at different obstimes that incorrectly reference coordinates to the Solar System Barycenter (SSB)

For nearby objects that are part of the Earth system, these aberration corrections are inappropriate and confusing. The direct ITRS approach treats ITRS coordinates as time-invariant, which is the correct behavior for Earth-fixed or near-Earth objects.

## Implementation

### New File: `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`

This module contains:

1. **`itrs_to_observed_mat(observed_frame)`**: Creates rotation matrices to convert from ITRS to AltAz or HADec
   - For AltAz: Applies rotation by longitude, then co-latitude, with left-handed coordinate adjustment
   - For HADec: Applies rotation by longitude with left-handed coordinate adjustment

2. **`itrs_to_observed(itrs_coo, observed_frame)`**: Transforms ITRS coordinates to AltAz or HADec
   - Computes topocentric position by subtracting observer location
   - Applies rotation matrix
   - Returns coordinates in the observed frame

3. **`observed_to_itrs(observed_coo, itrs_frame)`**: Transforms AltAz or HADec coordinates back to ITRS
   - Applies inverse rotation matrix
   - Adds observer location to get geocentric position
   - Returns coordinates in ITRS frame

### Key Features

- **Time Invariance**: ITRS coordinates are treated as time-invariant during transformation
- **No Aberration**: Stays within ITRS, avoiding confusing aberration corrections
- **Round-trip Accuracy**: ITRS -> AltAz -> ITRS preserves coordinates to millimeter precision
- **Simple and Intuitive**: Direct geometric transformations that match user expectations

## Modified Files

1. **`astropy/coordinates/builtin_frames/__init__.py`**
   - Added import of `itrs_observed_transforms` module

2. **`astropy/coordinates/tests/test_intermediate_transformations.py`**
   - Added `test_itrs_to_observed_direct()` integration test

## New Test Files

1. **`astropy/coordinates/tests/test_itrs_observed_transformations.py`**
   - Comprehensive test suite with 11 test functions covering:
     - Objects directly overhead
     - Round-trip transformations
     - Time invariance behavior
     - Multiple observer locations
     - Satellite tracking scenarios
     - Array-valued coordinates
     - Edge cases (horizon objects)

## Example Usage

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Define observer and observation time
observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)
obstime = Time('2010-01-01T00:00:00')

# Get ITRS coordinates of a satellite overhead at 400 km
satellite_loc = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=400*u.km)
itrs_satellite = satellite_loc.get_itrs(obstime)

# Transform to AltAz - satellite appears at Alt=90 degrees (straight up)
altaz = itrs_satellite.transform_to(AltAz(obstime=obstime, location=observer))
print(f"Altitude: {altaz.alt}")  # ~90 degrees
print(f"Distance: {altaz.distance}")  # ~400 km

# Transform back to ITRS
itrs_back = altaz.transform_to(ITRS(obstime=obstime))
# Coordinates are preserved to millimeter precision
```

## Benefits

1. **Intuitive for Satellite Tracking**: Objects directly overhead appear at Alt=90°
2. **No Aberration Confusion**: Avoids geocentric vs topocentric aberration issues
3. **Time-Invariant ITRS**: Treats ITRS positions as fixed, avoiding SSB reference issues
4. **High Precision**: Round-trip transformations preserve coordinates to mm level
5. **Performance**: Direct transformations are faster than going through ICRS

## Testing

The implementation includes:
- 11 dedicated test functions in `test_itrs_observed_transformations.py`
- 1 integration test in `test_intermediate_transformations.py`
- Example script demonstrating usage
- All tests verify millimeter-level accuracy for round-trip transformations

## Backward Compatibility

This implementation adds new transformation paths but does not remove or modify existing transformations. The transformation graph will automatically select the most direct path (ITRS<->Observed) when both frames are specified.

## References

- Issue #13319: User confusion about ITRS to AltAz transformations for satellites
- `test_straight_overhead()`: Original test demonstrating the non-intuitive CIRS-based approach
- GitHub issue discussion leading to this implementation

## Future Work

Potential enhancements:
1. Add refraction corrections (currently not implemented)
2. Add proper motion handling for moving objects
3. Optimize matrix computations for array-valued coordinates
4. Add more examples for different use cases (drones, mountains, etc.)
