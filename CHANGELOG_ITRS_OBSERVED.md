# Changelog Entry: Direct ITRS to Observed Transformations

## Feature

Added direct transformation paths between ITRS and observed coordinate systems (AltAz and HADec) that stay entirely within the ITRS frame.

## Motivation

Previously, transforming nearby Earth-fixed objects (satellites, airplanes, mountains, etc.) to observed coordinates would go through ICRS, applying aberration corrections that are inappropriate for objects stationary relative to Earth. This led to confusing results where an object directly overhead would not appear at altitude=90°.

Additionally, the ITRS->ITRS self-transform has problematic behavior where it references ITRS coordinates to the Solar System Barycenter (SSB) rather than keeping them tied to the rotating Earth.

## Changes

### New Module

- `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`
  - Implements `itrs_to_observed()` transformation (ITRS -> AltAz/HADec)
  - Implements `observed_to_itrs()` transformation (AltAz/HADec -> ITRS)
  - Implements `itrs_to_observed_mat()` helper for rotation matrices

### Modified Files

- `astropy/coordinates/builtin_frames/__init__.py`
  - Added import of `itrs_observed_transforms` module

### New Tests

- `astropy/coordinates/tests/test_itrs_observed_transforms.py`
  - Tests for straight overhead objects
  - Round-trip transformation tests
  - Time invariance tests
  - Multiple observer location tests

## API Changes

### New Transformation Paths

The transformation graph now includes direct paths:
- ITRS <-> AltAz
- ITRS <-> HADec

These paths will be automatically used when appropriate. Existing code continues to work unchanged.

### Behavior

- ITRS coordinates are treated as time-invariant (tied to Earth)
- No aberration corrections are applied
- Obstime of output frame is adopted without ITRS->ITRS transform

## Usage Example

```python
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz
import astropy.units as u

# Observer location
home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.km)
t = Time('J2010')

# Object location (e.g., a satellite 10 km overhead)
obj = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)

# Get ITRS coordinates
obj_itrs = obj.get_itrs(t)

# Transform to AltAz - now gives intuitive results
aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
print(f"Altitude: {aa.alt}")  # ~90° as expected
```

## Benefits

1. **Intuitive results**: Nearby objects appear where expected in observed coordinates
2. **Correct semantics**: ITRS coordinates stay tied to Earth
3. **Efficient**: Direct transformation without intermediate frames
4. **Backward compatible**: Existing code continues to work

## Related Issues

Addresses recurring issues with geocentric vs topocentric aberration for nearby objects, as discussed in issue #13319 and the `test_straight_overhead()` test case.

## Testing

All new transformations are tested for:
- Accuracy (< 1mm round-trip error)
- Correct handling of straight-overhead cases
- Time invariance of ITRS coordinates
- Multiple observer locations

## Documentation

- Comprehensive docstrings in the module
- Test examples demonstrating usage
- Explanation document (ITRS_OBSERVED_TRANSFORMS_EXPLANATION.md)
