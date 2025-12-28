# Direct ITRS to Observed Transformations

## Overview

This implementation provides direct transformations between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec) that stay entirely within the ITRS reference frame. This approach is designed specifically for observing nearby objects like satellites, aircraft, and terrestrial features.

## Motivation

Previously, transforming from ITRS to AltAz or HADec required going through ICRS or CIRS, which introduced complications with aberration corrections. These corrections are appropriate for distant astronomical objects but cause confusion and errors when observing nearby objects that are essentially fixed to the Earth's surface.

The key issue is the difference between:
- **Geocentric aberration**: Appropriate for distant objects, accounts for Earth's motion around the Sun
- **Topocentric aberration**: Appropriate for nearby objects, accounts for observer's motion relative to object

For satellites and other near-Earth objects, the transformation should be purely geometric without astronomical aberration corrections.

## Implementation Details

### File Structure

**New file**: `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`

This module contains:
1. `itrs_to_observed_mat(observed_frame)` - Creates the rotation matrix for ITRS to AltAz/HADec
2. `itrs_to_observed(itrs_coo, observed_frame)` - Transform ITRS to AltAz/HADec
3. `observed_to_itrs(observed_coo, itrs_frame)` - Transform AltAz/HADec to ITRS

### Key Design Decisions

#### 1. Time-Invariant ITRS Treatment

The transformation treats ITRS coordinates as **time-invariant** and tied to the Earth's surface. This means:

- When transforming from ITRS to AltAz/HADec, the `obstime` of the output frame is adopted without modifying the ITRS coordinates
- No ITRS->ITRS transform is performed for different obstimes
- This avoids the "gotcha" where ITRS->ITRS transforms reference coordinates to the SSB instead of keeping them Earth-fixed

**Rationale**: ITRS coordinates represent positions fixed to the Earth's crust (or moving relative to it, like satellites). Attempting to transform these to different obstimes by going through the SSB would displace them by millions of kilometers as the Earth orbits the Sun.

#### 2. Pure Rotation Matrices

The transformations use simple rotation matrices based on the observer's geodetic location:

**For AltAz**:
```
Matrix = [-X rotation] @ [Y rotation by (90° - latitude)] @ [Z rotation by longitude]
```

Where `-X rotation` flips the X-axis because AltAz is left-handed.

**For HADec**:
```
Matrix = [-Y rotation] @ [Z rotation by longitude]
```

Where `-Y rotation` flips the Y-axis because HADec is left-handed.

#### 3. Topocentric Conversion

The transformation:
1. Subtracts the observer's ITRS position to get topocentric coordinates
2. Applies the rotation matrix to convert to the observed frame
3. For the reverse, applies the inverse rotation and adds back the observer position

### Mathematical Formulation

#### ITRS to AltAz

```python
# Get topocentric ITRS vector
r_topo_itrs = r_geocentric_itrs - r_observer_itrs

# Rotate to AltAz frame
r_altaz = M_altaz @ r_topo_itrs
```

Where `M_altaz` is the product of:
1. Rotation by longitude about Z-axis (aligns with observer's meridian)
2. Rotation by (90° - latitude) about Y-axis (aligns Z with local vertical)
3. X-axis flip (makes frame left-handed: Az increases clockwise from North)

#### ITRS to HADec

```python
# Get topocentric ITRS vector
r_topo_itrs = r_geocentric_itrs - r_observer_itrs

# Rotate to HADec frame
r_hadec = M_hadec @ r_topo_itrs
```

Where `M_hadec` is the product of:
1. Rotation by longitude about Z-axis (aligns with observer's meridian)
2. Y-axis flip (makes frame left-handed: HA increases westward)

## Usage Examples

### Example 1: Satellite Tracking

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer location
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=100*u.m)
t = Time('2020-01-01T12:00:00')

# Satellite position from TLE propagation (in ITRS)
satellite_itrs = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km, obstime=t)

# Convert to observer's local coordinates
satellite_altaz = satellite_itrs.transform_to(AltAz(location=observer, obstime=t))

print(f"Azimuth: {satellite_altaz.az}")
print(f"Altitude: {satellite_altaz.alt}")
print(f"Distance: {satellite_altaz.distance}")
```

### Example 2: Object Directly Overhead

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation, CartesianRepresentation
from astropy.time import Time
from astropy import units as u

t = Time('J2010')
home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.km)

# Object 10 km directly above observer
obj_itrs_cart = home.get_itrs(t).cartesian + CartesianRepresentation(0, 0, 10) * u.km
itrs_coo = ITRS(obj_itrs_cart, obstime=t)

# Transform to AltAz
aa = itrs_coo.transform_to(AltAz(obstime=t, location=home))

# Will be exactly 90 degrees
print(f"Altitude: {aa.alt}")  # 90.0 deg
```

### Example 3: Aircraft Tracking

```python
from astropy.coordinates import ITRS, HADec, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer location
radar = EarthLocation(lat=35*u.deg, lon=-120*u.deg, height=50*u.m)
t = Time('2021-06-15T18:30:00')

# Aircraft position in ITRS
aircraft_itrs = ITRS(x=2500*u.km, y=-4000*u.km, z=3500*u.km, obstime=t)

# Convert to Hour Angle / Declination
aircraft_hadec = aircraft_itrs.transform_to(HADec(location=radar, obstime=t))

print(f"Hour Angle: {aircraft_hadec.ha}")
print(f"Declination: {aircraft_hadec.dec}")
```

## Comparison with ICRS Path

### For Distant Objects (Stars, Galaxies)
**Use**: ICRS -> CIRS -> AltAz/HADec
- Includes stellar aberration
- Includes light-time corrections
- Includes atmospheric refraction (if pressure ≠ 0)

### For Nearby Objects (Satellites, Aircraft)
**Use**: ITRS -> AltAz/HADec (this implementation)
- No stellar aberration
- Pure geometric transformation
- Simpler and more intuitive
- Avoids the "straight overhead" problem

## Testing

Comprehensive tests are provided in `test_itrs_observed_transforms.py`:

1. **Basic round-tripping**: ITRS -> AltAz -> ITRS should recover original coordinates
2. **Straight overhead**: Object directly above observer should have Alt=90°
3. **Time invariance**: ITRS coordinates don't move with different obstimes
4. **Array broadcasting**: Works with multiple coordinates
5. **Unit spherical**: Works without distance information
6. **Satellite tracking**: Realistic use case validation

## Advantages

1. **Intuitive**: Direct geometric transformation matches physical intuition
2. **Accurate for nearby objects**: No inappropriate aberration corrections
3. **Simpler**: Fewer transformation steps, less room for error
4. **Consistent**: Time-invariant treatment of Earth-fixed coordinates
5. **Efficient**: Direct transformation without intermediate frames

## Limitations

1. **No refraction**: This implementation doesn't include atmospheric refraction
   - Can be added later if needed
   - Users can set `pressure=0` (default) to get geometric coordinates
2. **No aberration**: Not appropriate for distant astronomical objects
   - For those, continue using the ICRS path
3. **Earth-fixed assumption**: Assumes positions are tied to Earth's surface
   - This is the intended use case for satellites and terrestrial objects

## Future Enhancements

Possible additions if needed:
1. Atmospheric refraction support
2. Velocity transformations (proper motion in observed frames)
3. Documentation examples in the user guide
4. Integration with satellite tracking libraries

## Related Issues

- Original issue: #13319 (and related recurring issues)
- Test reference: `test_straight_overhead()` in `test_intermediate_transformations.py`

## References

- WGS84 ellipsoid: Used for geodetic coordinate conversion
- ITRS definition: IERS Technical Note 36
- Transformation conventions: Following existing Astropy patterns
