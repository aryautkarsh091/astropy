# Direct ITRS to Observed Transformations

## Overview

This implementation adds direct transformation functions between ITRS (International Terrestrial Reference System) and the observed frames (AltAz and HADec). These transformations stay entirely within the ITRS frame and avoid the issues associated with geocentric vs topocentric aberration corrections that arise when transforming through ICRS/GCRS/CIRS.

## Motivation

Users frequently encounter issues when trying to observe nearby objects (satellites, aircraft, mountains, neighboring buildings) using the standard ICRS->AltAz transformation path. The problem stems from:

1. **Aberration effects**: The ICRS->GCRS->CIRS->AltAz path applies aberration corrections appropriate for distant astronomical objects, but these corrections are problematic for nearby objects where geocentric and topocentric aberration differ significantly.

2. **ITRS time handling**: The existing ITRS->ITRS transformation for different obstimes references coordinates to the Solar System Barycenter (SSB) rather than the rotating Earth, causing positions of Earth-fixed objects to drift by millions of kilometers.

## Solution

The new transformations:

1. **Treat ITRS coordinates as time-invariant** and tied to the rotating Earth
2. **Use simple rotation matrices** to convert between ITRS, AltAz, and HADec coordinate systems
3. **Avoid aberration corrections** that are inappropriate for nearby objects
4. **Maintain high precision** for round-trip transformations

## Implementation Details

### Files Added/Modified

1. **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`** (NEW)
   - Contains the transformation functions and matrix computation
   - Implements `itrs_to_observed()` and `observed_to_itrs()` transformations
   - Registers transformations for both ITRS<->AltAz and ITRS<->HADec

2. **`astropy/coordinates/builtin_frames/__init__.py`** (MODIFIED)
   - Added import for `itrs_observed_transforms` module

3. **`astropy/coordinates/tests/test_intermediate_transformations.py`** (MODIFIED)
   - Added comprehensive test suite for the new transformations
   - Tests include: straight overhead, round-trip, satellite tracking, time invariance

### Transformation Matrices

#### ITRS to AltAz

The AltAz frame has:
- Azimuth (lon): East of North (N=0°, E=90°)
- Altitude (lat): Above horizon (horizon=0°, zenith=90°)

Transformation steps:
1. Rotate by longitude around z-axis to align with local meridian
2. Rotate by (90° - latitude) around y-axis to align z-axis with zenith
3. Negate x-axis to get azimuth increasing eastward (left-handed frame)

```
Matrix = minus_x @ R_y(90° - lat) @ R_z(lon)
```

#### ITRS to HADec

The HADec frame has:
- Hour Angle (lon): Westward from meridian
- Declination (lat): Angular distance from celestial equator

Transformation steps:
1. Rotate by longitude around z-axis to align with local meridian
2. Negate y-axis to get hour angle increasing westward (left-handed frame)

```
Matrix = minus_y @ R_z(lon)
```

### Key Features

1. **Topocentric coordinates**: Transformations automatically account for observer location by subtracting the observer's ITRS position from the object's ITRS position.

2. **Time invariance**: The obstime of the input ITRS coordinate is treated as a label only. The transformation uses the obstime of the target frame.

3. **No refraction**: These transformations do not apply atmospheric refraction corrections. Users who need refraction should use the ICRS->Observed path or apply corrections separately.

4. **Precise round-tripping**: Transformations maintain millimeter-level precision for round-trip conversions.

## Usage Examples

### Example 1: Satellite Tracking

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u
from astropy.coordinates.representation import CartesianRepresentation

# Observer location
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=10*u.m)
obs_time = Time('2020-01-01T12:00:00')

# Satellite position in ITRS (e.g., from TLE propagation)
observer_itrs = observer.get_itrs(obs_time)
satellite_offset = CartesianRepresentation([0, 0, 400]*u.km)
satellite_itrs = ITRS(observer_itrs.cartesian + satellite_offset, obstime=obs_time)

# Direct transformation to AltAz
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=obs_time, location=observer))

print(f"Altitude: {satellite_altaz.alt}, Azimuth: {satellite_altaz.az}")
```

### Example 2: Object Directly Overhead

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Object and observer at same lat/lon, different heights
obj_loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)
obs_loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.km)
time = Time('J2010')

# Get ITRS position and transform to AltAz
obj_itrs = obj_loc.get_itrs(time)
obj_altaz = obj_itrs.transform_to(AltAz(obstime=time, location=obs_loc))

# Will show alt=90° (directly overhead)
print(f"Altitude: {obj_altaz.alt:.6f}")  # 90.000000 deg
```

### Example 3: Round-trip Verification

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u
from astropy.coordinates.representation import CartesianRepresentation

loc = EarthLocation(lat=45*u.deg, lon=-90*u.deg, height=1000*u.m)
time = Time('2020-01-15T12:00:00')

# Create an ITRS position
itrs_pos = loc.get_itrs(time)
offset = CartesianRepresentation([1, 2, 3]*u.km)
itrs_offset = ITRS(itrs_pos.cartesian + offset, obstime=time)

# Round-trip: ITRS -> AltAz -> ITRS
aa = itrs_offset.transform_to(AltAz(obstime=time, location=loc))
itrs_back = aa.transform_to(ITRS(obstime=time))

# Check accuracy
diff = (itrs_offset.cartesian - itrs_back.cartesian).norm()
print(f"Round-trip error: {diff.to(u.mm)}")  # < 1 mm
```

## Testing

The test suite includes:

1. **test_itrs_to_altaz_straight_overhead**: Verifies an object directly overhead shows alt=90°
2. **test_itrs_to_hadec_straight_overhead**: Verifies an object overhead shows ha=0, dec=latitude
3. **test_itrs_altaz_roundtrip**: Tests round-trip accuracy at multiple locations and times
4. **test_itrs_hadec_roundtrip**: Tests round-trip accuracy for HADec
5. **test_itrs_observed_satellite**: Tests realistic satellite tracking scenario
6. **test_itrs_observed_time_invariance**: Verifies ITRS positions aren't referenced to SSB
7. **test_itrs_observed_consistency_with_cirs**: Compares with CIRS-based transformation

Run tests with:
```bash
pytest astropy/coordinates/tests/test_intermediate_transformations.py::test_itrs_to_altaz_straight_overhead -v
pytest astropy/coordinates/tests/test_intermediate_transformations.py::test_itrs_altaz_roundtrip -v
# etc.
```

## Comparison with ICRS/CIRS Path

| Aspect | ICRS->CIRS->AltAz | ITRS->AltAz (New) |
|--------|-------------------|-------------------|
| **Use case** | Distant astronomical objects | Nearby objects (satellites, aircraft, etc.) |
| **Aberration** | Full stellar aberration | None (appropriate for nearby objects) |
| **Refraction** | Optional (via pressure param) | Not included |
| **Precision** | Sub-microarcsecond | Millimeter-level for round-trips |
| **Performance** | Slower (more transforms) | Faster (direct path) |
| **Complexity** | Complex (multiple frames) | Simple (rotation matrices only) |

## Limitations and Considerations

1. **No refraction**: Users need atmospheric refraction should use the ICRS->Observed path with non-zero pressure, or apply corrections separately.

2. **No aberration**: Appropriate for nearby objects, but not for distant astronomical sources where stellar aberration matters.

3. **ITRS definition**: ITRS is defined by reference stations on Earth, not a perfect geocentric frame. For sub-millimeter precision, this may matter.

4. **Time handling**: The transformation treats ITRS positions as time-invariant. This is correct for Earth-fixed objects but may need consideration for moving objects.

## Future Enhancements

Possible future additions:

1. **Refraction support**: Add optional refraction corrections to the ITRS->Observed path
2. **Velocity support**: Ensure proper handling of differential coordinates (velocities)
3. **Documentation**: Add detailed user guide and examples to the main documentation
4. **Performance**: Optimize for array operations

## References

- Issue #13319: Discussion of apparent inaccuracy in ITRS->AltAz transforms
- Test `test_straight_overhead()`: Original test case demonstrating the problem
- ITRS definition: https://www.iers.org/IERS/EN/DataProducts/ITRF/itrf.html

## Credits

This implementation follows the approach outlined in issue #13319 and extends it with comprehensive testing and documentation.
