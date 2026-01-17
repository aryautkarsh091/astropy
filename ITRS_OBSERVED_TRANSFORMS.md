# Direct ITRS to Observed Transformations

## Overview

This feature implements direct transformations between ITRS (International Terrestrial Reference System) and observed coordinate frames (AltAz and HADec). These transformations stay entirely within the Earth-fixed ITRS frame and are designed for tracking nearby objects such as satellites, aircraft, and terrestrial features.

## Motivation

Previously, transformations from ITRS to AltAz/HADec would go through intermediate frames like CIRS, which include corrections for stellar aberration and other effects appropriate for distant celestial objects. However, for nearby objects:

1. **Geocentric vs Topocentric Aberration**: The standard CIRS-based path applies geocentric aberration, which is inappropriate for nearby objects where topocentric effects dominate.

2. **ITRS Time Dependency**: The existing ITRS->ITRS transform at different obstimes incorrectly references ITRS coordinates to the Solar System Barycenter (SSB), causing Earth-fixed positions to appear to drift millions of kilometers.

3. **User Experience**: The workaround for these issues (as demonstrated in `test_straight_overhead()`) was non-intuitive and difficult to explain to users tracking satellites and other nearby objects.

## Implementation

The new implementation provides direct transformation functions:

- `itrs_to_observed()`: Transforms ITRS coordinates to AltAz or HADec
- `observed_to_itrs()`: Transforms AltAz or HADec coordinates to ITRS
- `itrs_to_observed_mat()`: Computes the rotation matrix for the transformation

### Key Features

1. **Time Invariance**: ITRS positions are treated as time-invariant. When transforming to an observed frame with a different obstime, the transformation does NOT attempt to move the ITRS position through space, correctly treating it as Earth-fixed.

2. **No Aberration Corrections**: The transformations are pure rotations without stellar aberration corrections, which is appropriate for nearby objects.

3. **Efficient**: Direct matrix multiplication without intermediate frame transformations.

### Transformation Matrices

For **AltAz** (left-handed frame):
```
M = [-1  0  0]   [cos(co-lat)  0  -sin(co-lat)]   [cos(lon)  -sin(lon)  0]
    [ 0  1  0] @ [     0       1       0      ] @ [sin(lon)   cos(lon)  0]
    [ 0  0  1]   [sin(co-lat)  0   cos(co-lat)]   [   0         0      1]
```

For **HADec** (left-handed frame):
```
M = [1   0  0]   [cos(lon)  -sin(lon)  0]
    [0  -1  0] @ [sin(lon)   cos(lon)  0]
    [0   0  1]   [   0         0      1]
```

## Usage

### Basic Example

```python
from astropy import units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Observer location
observer = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=100*u.m)

# Satellite position in ITRS
satellite = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km,
                obstime=Time('2020-01-01 12:00:00'))

# Transform to AltAz to get viewing angles
altaz = satellite.transform_to(AltAz(obstime=satellite.obstime, location=observer))
print(f"Altitude: {altaz.alt}, Azimuth: {altaz.az}")
```

### Satellite Tracking

```python
# Typical use case: tracking a satellite from TLE propagation
from astropy.coordinates import ITRS, AltAz

# Propagate TLE to get ITRS position (using your TLE propagator)
satellite_itrs = ITRS(x=..., y=..., z=..., obstime=observation_time)

# Get pointing angles for telescope
pointing = satellite_itrs.transform_to(
    AltAz(obstime=observation_time, location=telescope_location)
)
```

### Object Directly Overhead

```python
# Demonstrate that overhead objects are handled correctly
overhead = EarthLocation(lat=observer.lat, lon=observer.lon,
                        height=observer.height + 10*u.km)
overhead_itrs = overhead.get_itrs(obs_time)

# Transform to AltAz - will show alt=90 degrees
overhead_altaz = overhead_itrs.transform_to(
    AltAz(obstime=obs_time, location=observer)
)
assert overhead_altaz.alt.deg ≈ 90.0
```

## Testing

Comprehensive tests are provided in `astropy/coordinates/tests/test_itrs_observed_transforms.py`:

- `test_itrs_to_altaz_straight_up`: Verify overhead objects appear at alt=90°
- `test_itrs_to_hadec_straight_up`: Verify overhead objects have ha=0, dec=lat
- `test_itrs_altaz_roundtrip`: Verify transformations roundtrip accurately
- `test_itrs_hadec_roundtrip`: Verify HADec transformations roundtrip
- `test_itrs_time_invariance`: Verify ITRS positions remain Earth-fixed
- `test_nearby_satellite`: Real-world satellite tracking scenario
- Additional tests for matrix shapes, horizon objects, etc.

## Comparison with CIRS Path

For **distant objects** (stars, galaxies), the traditional CIRS-based path remains appropriate as it includes:
- Stellar aberration corrections
- Light-time corrections
- Gravitational light deflection

For **nearby objects** (satellites, aircraft, terrestrial features), the direct ITRS path is more appropriate as it:
- Treats positions as Earth-fixed
- Avoids incorrect aberration corrections
- Provides intuitive behavior for tracking applications

## Files Modified/Added

- **New**: `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`
- **New**: `astropy/coordinates/tests/test_itrs_observed_transforms.py`
- **New**: `examples/coordinates/itrs_observed_example.py`
- **Modified**: `astropy/coordinates/builtin_frames/__init__.py` (imports new transforms)

## Related Issues

This implementation addresses concerns raised in issue #13319 and provides a more intuitive solution than the workaround described in `test_straight_overhead()`.

## Future Enhancements

Potential future additions:
1. **Refraction corrections**: Currently disabled (pressure=0 by default), but could be added if needed
2. **Velocity transformations**: Could extend to handle proper motions and radial velocities
3. **Documentation updates**: Add to official astropy documentation with examples
