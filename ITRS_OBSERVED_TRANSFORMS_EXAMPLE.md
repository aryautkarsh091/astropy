# Direct ITRS to Observed Transformations

## Overview

A new direct approach to ITRS-to-Observed transformations has been implemented that stays entirely within the ITRS frame. This approach avoids issues with geocentric versus topocentric aberration when observing nearby objects like satellites, airplanes, mountains, or buildings.

## The Problem with Traditional Transforms

When observing nearby objects using the traditional ICRS->AltAz or CIRS->AltAz transformation paths, geocentric aberration is applied. This is appropriate for distant celestial objects like stars, but causes significant errors for nearby objects. The object needs to be at a specific location on Earth (in ITRS), but the aberration correction treats it as if it were at a distant location in space.

## The Solution: Direct ITRS<->Observed Transforms

The new implementation provides direct transformations between:
- **ITRS <-> AltAz**
- **ITRS <-> HADec**

These transformations:
1. Stay entirely within ITRS coordinates
2. Simply convert between ITRS Cartesian representation and the observed frame's natural representation
3. Treat ITRS positions as time-invariant (tied to the rotating Earth)
4. Avoid inappropriate aberration corrections for nearby objects

## Usage Examples

### Example 1: Satellite Observation

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer location
observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
time = Time('2010-01-01T00:00:00')

# Satellite position in ITRS (e.g., from TLE propagation)
satellite_itrs = ITRS(x=4000*u.km, y=3000*u.km, z=5000*u.km, obstime=time)

# Direct transformation to AltAz
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=time, location=observer))

print(f"Azimuth: {satellite_altaz.az}")
print(f"Altitude: {satellite_altaz.alt}")
print(f"Distance: {satellite_altaz.distance}")
```

### Example 2: Object Directly Overhead

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer and object at same lat/lon, different heights
observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
object_location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10*u.km)
time = Time('2010-01-01T00:00:00')

# Get ITRS position of the object
object_itrs = object_location.get_itrs(time)

# Transform to AltAz - should be straight overhead (alt=90°)
object_altaz = object_itrs.transform_to(AltAz(obstime=time, location=observer))

print(f"Altitude: {object_altaz.alt}")  # Should be ~90 degrees
```

### Example 3: Roundtrip Transformation

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
time = Time('2010-01-01T00:00:00')

# Start with AltAz coordinates
altaz_coords = AltAz(az=45*u.deg, alt=30*u.deg, distance=10*u.km,
                     obstime=time, location=observer)

# Transform to ITRS
itrs_coords = altaz_coords.transform_to(ITRS(obstime=time))

# Transform back to AltAz
altaz_back = itrs_coords.transform_to(AltAz(obstime=time, location=observer))

# Coordinates should match the original
print(f"Original Az: {altaz_coords.az}, Roundtrip Az: {altaz_back.az}")
print(f"Original Alt: {altaz_coords.alt}, Roundtrip Alt: {altaz_back.alt}")
```

## Comparison: Old vs New Approach

### Old Approach (Complex Workaround for Nearby Objects)

```python
from astropy.coordinates import ITRS, CIRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
object_loc = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10*u.km)
time = Time('2010-01-01T00:00:00')

# Complex multi-step workaround:
# 1. Get geocentric CIRS position of object
cirs_geo = object_loc.get_itrs(time).transform_to(CIRS(obstime=time))

# 2. Get geocentric CIRS position of observer
obsrepr = observer.get_itrs(time).transform_to(CIRS(obstime=time)).cartesian

# 3. Compute topocentric CIRS position manually
cirs_repr = cirs_geo.cartesian - obsrepr

# 4. Create topocentric CIRS frame
topocentric_cirs = CIRS(obstime=time, location=observer)
cirs_topo = topocentric_cirs.realize_frame(cirs_repr)

# 5. Finally transform to AltAz
altaz = cirs_topo.transform_to(AltAz(obstime=time, location=observer))
```

### New Approach (Direct and Simple)

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

observer = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
object_loc = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=10*u.km)
time = Time('2010-01-01T00:00:00')

# Simple one-step transformation:
object_itrs = object_loc.get_itrs(time)
altaz = object_itrs.transform_to(AltAz(obstime=time, location=observer))
```

## Technical Details

### Coordinate System Definitions

- **ITRS (International Terrestrial Reference System)**: A geocentric coordinate system that rotates with the Earth. Positions in ITRS are fixed relative to the Earth's surface.

- **AltAz (Altitude-Azimuth)**: Horizontal coordinate system with:
  - Azimuth: Angle measured clockwise from North
  - Altitude: Angle above the horizon
  - Left-handed coordinate system

- **HADec (Hour Angle-Declination)**: Equatorial coordinate system with:
  - Hour Angle: Angle measured westward from the local meridian
  - Declination: Angle above the celestial equator
  - Left-handed coordinate system

### Transformation Mathematics

The transformation from ITRS to observed frames involves:

1. **Topocentric Offset**: Subtract the observer's ITRS position from the object's ITRS position
2. **Rotation Matrix**: Apply a rotation matrix based on observer's geodetic coordinates
   - For AltAz: Rotate by longitude (z-axis), then by (90° - latitude) (y-axis), then flip x-axis
   - For HADec: Rotate by longitude (z-axis), then flip y-axis

### Time Invariance

The ITRS coordinate is treated as time-invariant in these transformations. This is crucial because:
- ITRS coordinates are tied to the Earth's surface
- Doing an ITRS->ITRS transform for different obstimes would incorrectly reference the coordinates to the Solar System Barycenter (SSB)
- For nearby objects, we want the position to remain fixed relative to Earth

## When to Use Which Transformation

### Use Direct ITRS<->Observed for:
- Satellites and space debris
- Aircraft
- Terrestrial objects (mountains, buildings, etc.)
- Any object where the position is defined relative to Earth's surface

### Use ICRS->Observed for:
- Stars and distant celestial objects
- Planets (when high precision aberration is needed)
- Any object where geocentric aberration is appropriate

## Implementation Files

- **Transform implementation**: `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`
- **Tests**: `astropy/coordinates/tests/test_itrs_observed_transformations.py`

## References

- Issue #13319: Problems with ITRS to AltAz transformations for nearby objects
- `test_straight_overhead()` in `test_intermediate_transformations.py`: Demonstrates the complex workaround this implementation replaces
