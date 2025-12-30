# Direct ITRS to Observed Coordinate Transformations

## Overview

This implementation adds direct transformation functions between ITRS (International Terrestrial Reference System) and observed coordinate frames (AltAz and HADec).

## Motivation

The new direct approach addresses recurring issues with transforming nearby objects (satellites, aircraft, terrestrial features) where:

1. **Geocentric vs Topocentric Aberration** is confusing when going through intermediate frames
2. **ITRS Time Variance** causes positions to reference the Solar System Barycenter instead of staying Earth-fixed
3. **Complex Workarounds** were previously required for simple overhead position calculations

## What's New

### New File: `builtin_frames/itrs_observed_transforms.py`

Direct transformations that treat ITRS coordinates as Earth-fixed:
- `itrs_to_observed()`: ITRS → AltAz/HADec
- `observed_to_itrs()`: AltAz/HADec → ITRS
- `itrs_to_observed_mat()`: Transformation matrix computation

### Key Features

- **Time-Invariant Treatment**: ITRS positions stay fixed to Earth
- **No Aberration**: Appropriate for nearby, Earth-relative objects
- **Topocentric Geometry**: Automatic observer-relative coordinates
- **Simple API**: Just transform from ITRS to AltAz/HADec directly

## Usage

### Satellite Tracking

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Satellite position (from TLE propagation)
satellite = ITRS(x=4000*u.km, y=5000*u.km, z=3000*u.km,
                 obstime=Time('2020-01-01T12:00:00'))

# Ground station
station = EarthLocation(lon=10*u.deg, lat=45*u.deg)

# Transform to AltAz - uses direct path!
altaz = satellite.transform_to(AltAz(location=station,
                                     obstime=Time('2020-01-01T12:00:00')))
```

### Overhead Object (Now Simple!)

```python
# Before: Complex multi-step workaround with topocentric CIRS frames
# After: Just transform from ITRS to AltAz!

t = Time('J2010')
obj = EarthLocation(-1*u.deg, 52*u.deg, height=10*u.km)
home = EarthLocation(-1*u.deg, 52*u.deg, height=0*u.km)

itrs_obj = obj.get_itrs(t)
aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))
# aa.alt is 90 degrees (straight up)
```

## When to Use

### Use ITRS → AltAz for:
- Satellites and spacecraft
- Aircraft
- Terrestrial objects (buildings, mountains)
- Any Earth-fixed position

### Use ICRS/GCRS → CIRS → AltAz for:
- Stars
- Planets
- Solar system bodies
- Distant celestial objects

## Technical Details

### Transform Path Priority

- **ITRS → AltAz**: 1 hop (direct, preferred)
- **ITRS → CIRS → AltAz**: 2 hops (old path)
- **GCRS → CIRS → AltAz**: 2 hops (unchanged, for celestial objects)

The transform graph automatically selects the shortest path.

### Transformation Mathematics

**AltAz**: Applies longitude rotation, latitude rotation, and x-axis flip
```
M = minus_x @ R_y(90° - lat) @ R_z(lon)
```

**HADec**: Applies longitude rotation and y-axis flip
```
M = minus_y @ R_z(lon)
```

## Important Notes

### Breaking Change

The test `test_gcrs_altaz_bothroutes` may fail because it expects:
```python
GCRS → ICRS → AltAz == GCRS → ITRS → AltAz
```

This is **no longer true** by design:
- Left path: Full aberration corrections (correct for celestial objects)
- Right path: No aberration in ITRS→AltAz step (correct for Earth-fixed objects)

**Action Required**: Update test to either skip ITRS path for celestial objects or document the expected difference.

### Design Decision

When you place an object in ITRS, you're declaring it as **Earth-fixed**. The direct ITRS→AltAz transform reinforces this semantic by treating the position as time-invariant with no aberration corrections.

## Testing

Comprehensive test suite in `tests/test_itrs_observed_transforms.py`:
- Overhead position (Alt = 90°)
- Meridian position (HA = 0)
- Round-trip accuracy (< 1mm)
- Distance preservation
- Time invariance
- SkyCoord integration

## References

- **Issue**: #13319 - Apparent inaccuracy of ITRS to AltAz transform
- **Original Test**: `test_intermediate_transformations.py::test_straight_overhead()`
- **Documentation**: See `ITRS_TO_OBSERVED_TRANSFORMS.md` for detailed technical documentation

## Questions?

This is a significant semantic change in how ITRS coordinates are treated when transforming to observed frames. The change makes satellite tracking and nearby object observation much more intuitive, at the cost of different behavior for celestial objects explicitly transformed through ITRS.

If you have questions or concerns about this design decision, please refer to the detailed analysis in the issue discussion or contact the coordinates maintainers.
