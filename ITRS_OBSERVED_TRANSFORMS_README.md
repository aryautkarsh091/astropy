# Direct ITRS to Observed Transformations

## Overview

This implementation adds direct transformation functions for converting between ITRS (International Terrestrial Reference System) and observed coordinate frames (AltAz and HADec). This approach is specifically designed for nearby objects like satellites, airplanes, and terrestrial features.

## Motivation

Previously, transforming from ITRS to AltAz or HADec required going through intermediate frames like CIRS or GCRS. This approach works well for distant astronomical objects but creates complications for nearby objects due to the different treatment of geocentric vs. topocentric aberration.

The classic example is an object directly overhead: when using the CIRS path, getting the correct Alt=90° position requires the non-intuitive workaround shown in `test_straight_overhead()`, where you must manually construct topocentric CIRS coordinates.

## The Direct Approach

The new direct transformations:
1. Stay entirely within the ITRS frame
2. Treat ITRS coordinates as time-invariant (as they should be, since they're tied to Earth's surface)
3. Use simple rotation matrices based on the observer's geodetic location
4. Avoid the complications of geocentric vs. topocentric aberration

### Key Features

- **Time Invariance**: ITRS coordinates are treated as fixed to Earth's surface. The transformation does NOT attempt to synchronize obstimes between input and output frames, because doing so would incorrectly reference the position to the solar system barycenter.

- **Simplicity**: Just get your ITRS position and transform directly to AltAz or HADec.

- **Accuracy**: Perfect for nearby objects where topocentric effects dominate.

## Usage Examples

### Example 1: Satellite Tracking

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Define observation time and location
t = Time('2020-01-01T12:00:00')
ground_station = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100*u.m)

# Satellite at ISS-like altitude
satellite_loc = EarthLocation(lon=10.1*u.deg, lat=45.5*u.deg, height=400*u.km)
satellite_itrs = satellite_loc.get_itrs(t)

# Direct transformation to AltAz
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=t, location=ground_station))

print(f"Azimuth: {satellite_altaz.az}")
print(f"Altitude: {satellite_altaz.alt}")
print(f"Distance: {satellite_altaz.distance}")
```

### Example 2: Object Directly Overhead

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
from astropy.time import Time
from astropy import units as u

t = Time('J2010')

# Observer and object at same lat/lon, different heights
observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
object_above = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10*u.km)

# Get ITRS position and transform
object_itrs = object_above.get_itrs(t)
object_altaz = object_itrs.transform_to(AltAz(obstime=t, location=observer))

# Will be at Alt=90° (directly overhead)
print(f"Altitude: {object_altaz.alt}")  # 90 degrees

# Also works for HADec
object_hadec = object_itrs.transform_to(HADec(obstime=t, location=observer))
print(f"Hour Angle: {object_hadec.ha}")  # 0 hours
print(f"Declination: {object_hadec.dec}")  # equals observer latitude (52°)
```

### Example 3: Mountain Observation

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

t = Time('2020-06-21T18:00:00')

# Observer in a valley
observer = EarthLocation(lon=7.5*u.deg, lat=46.0*u.deg, height=500*u.m)

# Mountain peak
mountain = EarthLocation(lon=7.6*u.deg, lat=46.1*u.deg, height=4000*u.m)

# Where to point telescope
mountain_itrs = mountain.get_itrs(t)
mountain_altaz = mountain_itrs.transform_to(AltAz(obstime=t, location=observer))

print(f"Azimuth: {mountain_altaz.az}")
print(f"Altitude: {mountain_altaz.alt}")
print(f"Distance: {mountain_altaz.distance.to(u.km)}")
```

## When to Use This Transformation

**Use the direct ITRS transformation for:**
- Satellites and spacecraft in Earth orbit
- Airplanes
- Terrestrial objects (mountains, buildings, etc.)
- Any object whose position is defined relative to Earth's surface
- Objects where topocentric effects are important

**Use the standard ICRS/GCRS → CIRS → AltAz path for:**
- Stars and distant astronomical objects
- Solar system bodies where barycentric effects matter
- When stellar aberration, precession, and nutation are important
- When you need to account for light travel time from distant objects

## Implementation Details

### Transformation Matrices

For **ITRS → AltAz**:
```
mat = minus_x @ R_y(90° - lat) @ R_z(lon)
```
where `minus_x` is a reflection matrix (because AltAz is left-handed).

For **ITRS → HADec**:
```
mat = minus_y @ R_z(lon)
```
where `minus_y` is a reflection matrix (because HADec is left-handed).

### Time Handling

The transformation explicitly does NOT synchronize obstimes between frames. This is intentional:
- ITRS coordinates are tied to Earth's surface
- Making them time-dependent would reference positions to the SSB (Solar System Barycenter)
- For a satellite or mountain, this would place it millions of kilometers from Earth!
- The obstime of the output frame is simply adopted, even if it's `None`

## Testing

Comprehensive tests are provided in `astropy/coordinates/tests/test_itrs_observed_transforms.py`:

- `test_itrs_to_altaz_straight_overhead()`: Object directly overhead
- `test_itrs_to_hadec_straight_overhead()`: HADec for overhead object
- `test_itrs_altaz_roundtrip()`: Round-trip accuracy
- `test_itrs_hadec_roundtrip()`: Round-trip accuracy
- `test_itrs_observed_different_times()`: Time invariance
- `test_itrs_altaz_multiple_locations()`: Different observer locations
- `test_satellite_like_object()`: Realistic satellite scenario
- And more...

## Files Modified/Created

### New Files:
- `astropy/coordinates/builtin_frames/itrs_observed_transforms.py` - Transformation functions
- `astropy/coordinates/tests/test_itrs_observed_transforms.py` - Comprehensive tests
- `ITRS_OBSERVED_TRANSFORMS_README.md` - This documentation

### Modified Files:
- `astropy/coordinates/builtin_frames/__init__.py` - Added import of new transformation module

## References

- Issue #13319: Users experiencing apparent inaccuracy in ITRS to AltAz transforms
- `test_straight_overhead()` in `test_intermediate_transformations.py`: The workaround that motivated this simpler approach
- ERFA library: Used for some of the underlying calculations in other transforms

## Notes

- Refraction corrections are NOT included in this transformation (consistent with the proposed implementation in the issue). Users should set `pressure=0` in AltAz/HADec frames for unrefracted coordinates, or use the existing CIRS-based transformations if refraction is needed.

- The transformation is compatible with array inputs and broadcasts correctly.

- This approach is complementary to existing transformations, not a replacement. Both the direct ITRS path and the CIRS/GCRS path remain available in the transformation graph.
