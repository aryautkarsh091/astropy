# Direct ITRS to Observed Transformations

## Overview

This implementation adds direct transformation paths between ITRS (International Terrestrial Reference System) and observed coordinate frames (AltAz and HADec). This approach stays entirely within the ITRS frame and avoids issues with geocentric versus topocentric aberration that can arise when transforming through intermediate frames like CIRS.

## Motivation

When observing nearby objects like satellites, airplanes, or mountains, the standard transformation path (ITRS → CIRS → AltAz/HADec) can introduce apparent inaccuracies due to aberration corrections that are appropriate for distant celestial objects but not for nearby terrestrial objects. The issue is particularly problematic when trying to determine the position of an object directly overhead.

The traditional workaround required manually creating topocentric CIRS coordinates, which is non-intuitive and error-prone. See `test_straight_overhead()` in `test_intermediate_transformations.py` for the old approach.

## Implementation

### Key Features

1. **Time-Invariant ITRS**: The transformation treats ITRS coordinates as time-invariant, which is appropriate since ITRS is Earth-fixed. This avoids the problematic ITRS→ITRS self-transform that would inappropriately reference coordinates to the Solar System Barycenter (SSB) rather than the rotating Earth.

2. **Direct Geometric Transformation**: The transformation is purely geometric, consisting of:
   - Converting from geocentric to topocentric coordinates by subtracting the observer's position
   - Applying a rotation matrix to convert from ITRS axes to observed frame axes

3. **No Aberration Corrections**: Since we stay within ITRS, no aberration corrections are applied. This is correct for nearby objects that are moving with the Earth.

### Files Modified/Added

- **`astropy/coordinates/builtin_frames/itrs_observed_transforms.py`** (new file): Contains the transformation functions
  - `itrs_to_observed_mat()`: Computes the rotation matrix
  - `itrs_to_observed()`: ITRS → AltAz/HADec transformation
  - `observed_to_itrs()`: AltAz/HADec → ITRS transformation

- **`astropy/coordinates/builtin_frames/__init__.py`**: Added import for the new transformation module

- **`astropy/coordinates/tests/test_itrs_observed_transforms.py`** (new file): Comprehensive test suite

## Usage Examples

### Example 1: Overhead Object (Simplified)

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Observer location
home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
time = Time('J2010')

# Object 10 km directly above the observer in ITRS
obj_itrs_cart = home.get_itrs(time).cartesian
radial_unit = obj_itrs_cart / obj_itrs_cart.norm()
obj_itrs_cart = obj_itrs_cart + radial_unit * 10 * u.km

# Create ITRS coordinate
obj_itrs = ITRS(obj_itrs_cart, obstime=time)

# Transform directly to AltAz - no intermediate CIRS needed!
obj_altaz = obj_itrs.transform_to(AltAz(location=home, obstime=time))

# Result: altitude is exactly 90 degrees
print(f"Altitude: {obj_altaz.alt}")  # 90.0 deg
```

### Example 2: Satellite Tracking

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Ground station
station = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
time = Time('2020-01-01 12:00:00')

# Satellite position in ITRS (e.g., from TLE propagation)
sat_itrs = ITRS(x=4000*u.km, y=3000*u.km, z=4500*u.km, obstime=time)

# Direct transformation to AltAz
sat_altaz = sat_itrs.transform_to(AltAz(location=station, obstime=time))

print(f"Azimuth: {sat_altaz.az}")
print(f"Altitude: {sat_altaz.alt}")
print(f"Distance: {sat_altaz.distance}")
```

### Example 3: Round-Trip Verification

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

loc = EarthLocation(lat=45*u.deg, lon=10*u.deg, height=100*u.m)
time = Time('J2000')

# Original ITRS coordinate
itrs_original = ITRS(x=4000*u.km, y=3000*u.km, z=4500*u.km, obstime=time)

# Transform to AltAz and back
altaz = itrs_original.transform_to(AltAz(location=loc, obstime=time))
itrs_roundtrip = altaz.transform_to(ITRS(obstime=time))

# Verify round-trip accuracy (should be sub-millimeter)
assert np.allclose(itrs_original.cartesian.xyz, itrs_roundtrip.cartesian.xyz)
```

## Technical Details

### Coordinate System Conventions

- **ITRS**: Right-handed, Earth-fixed frame with origin at Earth's center
- **AltAz**: Left-handed (by convention), with altitude measured from horizon and azimuth measured East of North
- **HADec**: Left-handed (by convention), with hour angle negative to the East

### Transformation Matrices

The transformation matrices are constructed using geodetic coordinates of the observer's location:

For ITRS → AltAz:
```
mat = [-I_x] @ R_y(π/2 - lat) @ R_z(lon)
```
where `[-I_x]` flips the x-axis to make the frame left-handed.

For ITRS → HADec:
```
mat = [-I_y] @ R_z(lon)
```
where `[-I_y]` flips the y-axis to make the frame left-handed.

### obstime Handling

The transformation does not synchronize obstimes between input and output frames. ITRS coordinates are treated as time-invariant because they are tied to the Earth's surface. Attempting to synchronize obstimes would require an ITRS→ITRS transform that inappropriately moves the coordinates relative to the Earth.

## Testing

The implementation includes comprehensive tests in `test_itrs_observed_transforms.py`:

1. **Basic round-tripping**: Verify ITRS→AltAz→ITRS and ITRS→HADec→ITRS
2. **Overhead position tests**: Verify that overhead objects appear at altitude=90°
3. **Array handling**: Test with array inputs
4. **Consistency tests**: Verify consistency between different transformation paths
5. **Unit spherical tests**: Test with direction-only (no distance) coordinates

## Comparison with CIRS-based Approach

| Aspect | CIRS-based (old) | ITRS-based (new) |
|--------|-----------------|------------------|
| **Complexity** | High - requires manual topocentric CIRS construction | Low - direct transformation |
| **Aberration** | Applied (appropriate for stars) | Not applied (appropriate for nearby objects) |
| **Use case** | Distant celestial objects | Nearby terrestrial objects |
| **Code clarity** | Non-intuitive workarounds needed | Straightforward and clear |

## References

- Issue #13319: Problems with ITRS to AltAz transformations for satellites
- Related: `test_straight_overhead()` in test_intermediate_transformations.py
- IERS Technical Note 36: IAU 2006/2000A precession-nutation model
