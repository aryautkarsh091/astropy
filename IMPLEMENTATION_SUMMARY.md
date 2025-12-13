# ITRS to Observed Transformations - Implementation Summary

## Overview

This implementation adds direct transformations between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec) that stay entirely within the ITRS reference frame. This approach avoids the geocentric vs. topocentric aberration issues that can occur when transforming through intermediate frames like ICRS or CIRS.

## Key Features

### 1. Direct ITRS ↔ AltAz Transformations
- Pure geometric rotation from ITRS Cartesian coordinates to horizontal (altitude-azimuth) coordinates
- No intermediate frame transformations required
- Suitable for nearby objects like satellites, aircraft, or terrestrial objects

### 2. Direct ITRS ↔ HADec Transformations
- Pure geometric rotation from ITRS Cartesian coordinates to equatorial (hour angle-declination) coordinates
- Complements the AltAz transformations
- Also suitable for nearby objects

### 3. Time-Invariant Treatment of ITRS
- **Critical feature**: ITRS positions are treated as time-invariant relative to Earth's surface
- Avoids the problem where ITRS→ITRS transforms incorrectly reference coordinates to the Solar System Barycenter (SSB)
- The `obstime` of the output frame is adopted without attempting to transform the ITRS position

### 4. Refraction Handling
- The direct ITRS↔observed transformations are **purely geometric** and do **not** include atmospheric refraction
- If refraction is needed (pressure ≠ 0), users must transform through CIRS:
  ```python
  itrs_coo.transform_to(CIRS(...)).transform_to(AltAz(...))
  ```
- This design choice maintains clarity: direct transforms are geometric, CIRS path includes physics

## Files Created/Modified

### New Files
1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`**
   - Main implementation file
   - Contains `itrs_to_observed_mat()` for rotation matrix generation
   - Contains `itrs_to_observed()` transformation function
   - Contains `observed_to_itrs()` inverse transformation function
   - Contains `_check_for_refraction()` helper to ensure refraction is not requested

2. **`astropy/coordinates/tests/test_itrs_observed_transforms.py`**
   - Comprehensive test suite with 15+ test cases
   - Tests include:
     - Basic straight-up/overhead tests
     - Roundtrip accuracy tests
     - Multiple object handling
     - Time invariance verification
     - Satellite tracking scenario
     - Edge cases (horizon, below horizon)
     - Refraction error handling

### Modified Files
1. **`astropy/coordinates/builtin_frames/__init__.py`**
   - Added import: `from . import itrs_observed_transforms`
   - This registers the transformations in the frame transformation graph

## Implementation Details

### Rotation Matrices

#### ITRS → AltAz
The transformation consists of:
1. Rotate by longitude about Z-axis to align X-axis with local meridian
2. Rotate by (90° - latitude) about Y-axis to align Z-axis with local vertical
3. Flip X-axis to get left-handed system (Az increases eastward)

```python
minus_x @ rotation_matrix(π/2 - lat, 'y') @ rotation_matrix(lon, 'z')
```

#### ITRS → HADec
The transformation consists of:
1. Rotate by longitude about Z-axis to align X-axis with local meridian
2. Flip Y-axis to get left-handed system (HA increases westward)

```python
minus_y @ rotation_matrix(lon, 'z')
```

### Topocentric Transform Steps

**ITRS → Observed:**
1. Compute topocentric position: `obj_itrs - observer_location_itrs`
2. Apply rotation matrix to convert to observed coordinates
3. Return observed frame with computed representation

**Observed → ITRS:**
1. Apply inverse rotation matrix (transpose) to observed coordinates
2. Add observer location to get geocentric ITRS position
3. Return ITRS frame with computed representation

## Use Cases

This implementation is particularly valuable for:

1. **Satellite Tracking**: LEO, MEO, and GEO satellites with positions from TLE propagation
2. **Aircraft Observations**: Tracking aircraft with ADS-B positions
3. **Balloon/Drone Tracking**: Observing high-altitude balloons or drones
4. **Terrestrial Object Observations**: Mountains, buildings, or other fixed Earth features
5. **Near-Earth Object Studies**: When object positions are naturally in ITRS

## Example Usage

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Ground station
station = EarthLocation(lon=-75*u.deg, lat=40*u.deg, height=100*u.m)
t = Time('2020-01-01T12:00:00')

# Satellite position in ITRS (e.g., from TLE propagation)
satellite_itrs = ITRS(x=..., y=..., z=..., obstime=t)

# Direct transform to observer's horizontal frame
# Note: pressure=0 means no refraction (geometric transform only)
satellite_altaz = satellite_itrs.transform_to(
    AltAz(obstime=t, location=station, pressure=0*u.hPa)
)

# Access azimuth, altitude, and distance
print(f"Azimuth: {satellite_altaz.az}")
print(f"Altitude: {satellite_altaz.alt}")
print(f"Distance: {satellite_altaz.distance}")
```

## Comparison with Existing Approaches

### Before (ICRS/CIRS Path)
```python
# Complex, non-intuitive for nearby objects
cirs_geo = obj.get_itrs(t).transform_to(CIRS(obstime=t))
obsrepr = home.get_itrs(t).transform_to(CIRS(obstime=t)).cartesian
cirs_repr = cirs_geo.cartesian - obsrepr
topocentric_cirs = CIRS(obstime=t, location=home).realize_frame(cirs_repr)
aa = topocentric_cirs.transform_to(AltAz(obstime=t, location=home))
```

### After (Direct ITRS Path)
```python
# Simple, intuitive for nearby objects
obj_itrs = ITRS(obj_position, obstime=t)
aa = obj_itrs.transform_to(AltAz(obstime=t, location=home, pressure=0*u.hPa))
```

## Testing

The implementation includes comprehensive tests:
- ✓ Basic transformations (straight up, on meridian)
- ✓ Roundtrip accuracy (ITRS→AltAz→ITRS, ITRS→HADec→ITRS)
- ✓ Multiple object handling
- ✓ Time invariance properties
- ✓ Edge cases (horizon, below horizon)
- ✓ Satellite tracking scenario
- ✓ Refraction error handling
- ✓ Consistency checks with CIRS path

## Design Decisions

### Why No Refraction in Direct Transform?

1. **Clarity**: Direct ITRS↔observed transforms are geometric only
2. **Complexity**: Proper refraction requires full astrometry context (via ERFA's apio/atioq)
3. **Consistency**: Refraction is a physical effect that should go through the physics-aware CIRS path
4. **Simplicity**: Users who need refraction already know to use the CIRS path

### Why Time-Invariant ITRS?

ITRS coordinates represent positions fixed to Earth's surface. Attempting to transform ITRS coordinates from one `obstime` to another via an ITRS→ITRS transform incorrectly references these positions to the Solar System Barycenter, potentially placing them millions of kilometers from their intended location. By treating ITRS positions as time-invariant, we maintain their physical meaning as Earth-fixed coordinates.

## Future Enhancements

Possible future improvements:
1. Optional simple refraction model for convenience (with clear documentation)
2. Velocity/proper motion handling
3. Additional documentation and examples
4. Performance optimizations for large arrays

## References

- Issue #13319: Original issue requesting this feature
- `test_intermediate_transformations.test_straight_overhead()`: Original workaround example
- ERFA library documentation
- IAU SOFA documentation on coordinate transformations

## Conclusion

This implementation provides a straightforward, intuitive way to transform between ITRS and observed frames for nearby objects, addressing a recurring source of confusion in the astropy user community. The approach maintains the geometric nature of the transformation while providing a clear path to refraction corrections when needed.
