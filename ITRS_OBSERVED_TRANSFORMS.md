# Direct ITRS to Observed Transformations

## Overview

This implementation provides direct transformation functions between ITRS (International Terrestrial Reference System) and observed coordinate frames (AltAz and HADec). These transformations are designed for nearby objects such as satellites, aircraft, mountains, and other terrestrial features.

## Motivation

The standard coordinate transformation path (ITRS → GCRS/CIRS → AltAz) includes corrections for:
- Stellar aberration due to Earth's motion around the Sun
- Light deflection by solar gravity
- Barycentric/heliocentric parallax

These corrections are appropriate for distant astronomical objects but can cause confusion and apparent inaccuracies when observing nearby objects. For example:
- A satellite directly overhead should have altitude = 90°
- A mountain peak at a known terrestrial position should transform correctly
- Aircraft positions from ADS-B should map accurately

The workaround described in `test_straight_overhead()` was non-intuitive and required users to manually construct topocentric CIRS frames.

## Solution

The new direct transformations:
1. Stay entirely within ITRS (Earth-fixed reference frame)
2. Treat ITRS coordinates as time-invariant (fixed to Earth's surface)
3. Apply only geometric rotations based on observer location
4. Do not include aberration, light deflection, or barycentric corrections

## Implementation Details

### File: `itrs_observed_transforms.py`

The implementation includes:

1. **`itrs_to_observed_mat(observed_frame)`**: Computes rotation matrix from ITRS to observed frame
   - For AltAz: Applies rotations for longitude, latitude, and coordinate handedness
   - For HADec: Applies rotation for longitude and coordinate handedness

2. **`itrs_to_observed(itrs_coo, observed_frame)`**: Transforms ITRS to AltAz/HADec
   - Computes topocentric position by subtracting observer location
   - Applies rotation matrix
   - Returns coordinate in observed frame

3. **`observed_to_itrs(observed_coo, itrs_frame)`**: Transforms AltAz/HADec to ITRS
   - Applies inverse rotation matrix
   - Adds observer location to get geocentric position
   - Returns coordinate in ITRS frame

### Key Features

**Time Invariance**: The transformation treats ITRS coordinates as fixed to Earth. The `obstime` of the output frame is adopted from the target frame, not synchronized from the input. This is correct because:
- ITRS coordinates represent positions fixed to Earth's surface
- Standard ITRS→ITRS transforms (at different obstimes) reference coordinates to the Solar System Barycenter
- For terrestrial objects, this SSB reference is incorrect and would place objects millions of km from their true position

**No Refraction**: The direct transformations are purely geometric and do not include atmospheric refraction. Refraction can still be applied by setting the `pressure` attribute on AltAz/HADec frames when needed.

**Array Support**: The transformations support array inputs for efficient batch processing of multiple objects.

## Usage Examples

### Basic Overhead Object

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Observer location
loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
t = Time('2020-01-01T00:00:00')

# Get observer's ITRS position
obs_itrs = loc.get_itrs(t)

# Create position 10 km directly overhead
obs_cart = obs_itrs.cartesian
radial_unit = obs_cart / obs_cart.norm()
overhead_cart = obs_cart + 10*u.km * radial_unit
overhead_itrs = ITRS(overhead_cart, obstime=t)

# Transform to AltAz - will be at altitude ≈ 90°
altaz_frame = AltAz(location=loc, obstime=t)
overhead_altaz = overhead_itrs.transform_to(altaz_frame)
print(f"Altitude: {overhead_altaz.alt}")  # Should be ~90 degrees
```

### Satellite Tracking

```python
# Satellite position in ITRS (from TLE or other source)
sat_itrs = ITRS(x=..., y=..., z=..., obstime=t)

# Transform to observer's AltAz frame
sat_altaz = sat_itrs.transform_to(AltAz(location=observer_loc, obstime=t))

# Now you have correct azimuth, altitude, and distance
print(f"Az: {sat_altaz.az}, Alt: {sat_altaz.alt}, Dist: {sat_altaz.distance}")
```

### Multiple Objects

```python
import numpy as np

# Array of ITRS positions
positions_itrs = ITRS(x=x_array*u.m, y=y_array*u.m, z=z_array*u.m, obstime=t)

# Transform all at once
positions_altaz = positions_itrs.transform_to(AltAz(location=loc, obstime=t))

# Results are arrays
print(positions_altaz.alt)  # Array of altitudes
```

## Testing

Comprehensive tests are included in `test_intermediate_transformations.py`:

- `test_itrs_to_altaz_direct()`: Basic overhead transformation
- `test_itrs_to_hadec_direct()`: HADec transformation
- `test_itrs_altaz_satellite()`: Satellite-like orbit
- `test_itrs_observed_time_invariance()`: Time invariance behavior
- `test_itrs_altaz_multiple_objects()`: Array broadcasting
- `test_itrs_observed_no_refraction()`: Geometric-only transformation

## Comparison with Existing Transforms

### Old Approach (via CIRS)
```
ITRS → CIRS → AltAz
```
- Includes stellar aberration (inappropriate for nearby objects)
- Requires complex workarounds for correct topocentric positions
- Path: `test_straight_overhead()` demonstrates the workaround

### New Direct Approach
```
ITRS → AltAz (direct)
```
- Purely geometric transformation
- No aberration corrections
- Appropriate for nearby objects
- Simple and intuitive

## When to Use Each Approach

### Use Direct ITRS Transformations For:
- Satellites in Earth orbit
- Aircraft positions
- Ground-based objects (mountains, buildings, etc.)
- Any object where stellar aberration is negligible
- Situations where you have ITRS coordinates and need observed coordinates

### Use Standard Transformations (via CIRS/GCRS) For:
- Stars and distant astronomical objects
- Solar system bodies (Sun, Moon, planets)
- Any situation requiring accurate aberration corrections
- Converting between different astronomical reference frames

## Backward Compatibility

The new transformations are registered in the frame transformation graph with higher priority for direct ITRS↔AltAz/HADec paths. This means:

1. Direct transformations will be used automatically when transforming between ITRS and observed frames
2. Existing code using the CIRS path still works
3. Tests verify round-trip consistency
4. The transformation graph automatically chooses the most direct path

## References

- Original issue: #13319
- Related test: `test_straight_overhead()` in `test_intermediate_transformations.py`
- ITRS definition: International Earth Rotation and Reference Systems Service (IERS)
- WGS84 ellipsoid: Used for geodetic conversions

## Implementation Notes

### Coordinate System Handedness

Both AltAz and HADec use left-handed coordinate systems:
- **AltAz**: Left-handed (requires -X flip)
- **HADec**: Left-handed (requires -Y flip)

These flips are incorporated into the rotation matrices.

### Rotation Matrix Construction

The rotation matrices are composed using:
- `rotation_matrix()` from `astropy.coordinates.matrix_utilities`
- Standard rotation conventions (right-hand rule)
- Geodetic coordinates from WGS84 ellipsoid

### Performance

The direct transformations are faster than the CIRS path because they:
- Skip intermediate frame transformations
- Avoid aberration calculations
- Use simple matrix multiplications
- Don't require IERS Earth orientation data for the geometric transformation itself

## Future Enhancements

Potential future improvements:
1. Add optional refraction correction within the direct transform
2. Support for additional observed frames
3. Vectorization optimizations for large arrays
4. Integration with satellite tracking libraries
