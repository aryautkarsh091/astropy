# Direct ITRS to Observed Frame Transformations

## Overview

This implementation provides direct transformations between ITRS (International Terrestrial Reference System) and observed frames (AltAz and HADec) that stay entirely within the ITRS frame. These transformations are particularly useful for observing nearby terrestrial objects such as satellites, aircraft, mountains, and neighboring buildings.

## Motivation

The traditional approach of transforming from ITRS through ICRS/GCRS/CIRS to observed frames can be confusing and counterintuitive for nearby objects. The key issue is the treatment of aberration:

- For distant celestial objects (stars, galaxies), aberration corrections are important and should be applied
- For nearby terrestrial objects (satellites, buildings), these corrections can lead to unexpected results
- The traditional path references ITRS coordinates to the Solar System Barycenter (SSB), which causes positions to drift by millions of kilometers as the obstimes change

## Implementation Approach

The new transformations:

1. **Treat ITRS coordinates as time-invariant**: Since ITRS is an Earth-fixed frame, positions don't change with time (unlike positions relative to the SSB)

2. **Use direct rotation matrices**: The transformation is simply a rotation based on:
   - Observer's geodetic longitude and latitude
   - The target observed frame (AltAz or HADec)

3. **No aberration corrections**: These are omitted because they're not appropriate for nearby, Earth-fixed objects

## Key Features

### Time Invariance

The `obstime` of the output frame is simply adopted without attempting to transform the ITRS position between times. This prevents the issue where ITRS->ITRS transforms at different obstimes would leave positions lost in Earth's orbital wake.

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

loc = EarthLocation(lat=40*u.deg, lon=-70*u.deg)
t1 = Time('2020-01-01')
t2 = Time('2020-06-01')

# ITRS position at time t1
itrs1 = ITRS([1000, 2000, 3000]*u.km, obstime=t1)

# Transform to AltAz at time t2
altaz2 = itrs1.transform_to(AltAz(location=loc, obstime=t2))

# The transformation treats the ITRS position as time-invariant
# altaz2 will have obstime=t2, but the position is based on the ITRS coordinates
```

### Geocentric Input

The transformations expect **geocentric** ITRS coordinates as input, not topocentric. The transformation automatically handles the conversion to topocentric coordinates by subtracting the observer's location:

```python
# Correct: Use geocentric ITRS position
satellite_itrs = ITRS(geocentric_position, obstime=t)
altaz = satellite_itrs.transform_to(AltAz(location=observer, obstime=t))

# The transformation internally computes:
# topocentric_position = geocentric_position - observer_position
```

### Unit Spherical Representation

The transformations properly handle UnitSphericalRepresentation (directions without distances):

```python
from astropy.coordinates import UnitSphericalRepresentation

# Direction-only coordinate
itrs_dir = ITRS(UnitSphericalRepresentation(10*u.deg, 20*u.deg), obstime=t)
altaz_dir = itrs_dir.transform_to(AltAz(location=observer, obstime=t))
```

## Usage Examples

### Satellite Observation

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation, CartesianRepresentation
from astropy.time import Time
from astropy import units as u

# Observer location
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=0*u.m)
obs_time = Time('2020-01-01T00:00:00')

# Satellite position in ITRS (geocentric)
satellite_xyz = [6800, 0, 0] * u.km  # Example LEO satellite
satellite_itrs = ITRS(CartesianRepresentation(satellite_xyz), obstime=obs_time)

# Transform to AltAz
satellite_altaz = satellite_itrs.transform_to(AltAz(location=observer, obstime=obs_time))

print(f"Altitude: {satellite_altaz.alt}")
print(f"Azimuth: {satellite_altaz.az}")
print(f"Distance: {satellite_altaz.distance}")
```

### Mountain/Building Observation

```python
# Define a mountain or building location
mountain = EarthLocation(lat=40.1*u.deg, lon=-74.1*u.deg, height=2*u.km)

# Get its ITRS coordinates
mountain_itrs = mountain.get_itrs(obs_time)

# Transform to AltAz from observer's perspective
mountain_altaz = mountain_itrs.transform_to(AltAz(location=observer, obstime=obs_time))
```

## Transformation Details

### ITRS to AltAz

The transformation matrix for ITRS to AltAz is:

```
M_AltAz = [-I_x] @ R_y(90° - lat) @ R_z(lon)
```

Where:
- `lon`, `lat` are the observer's geodetic longitude and latitude
- `[-I_x]` is a reflection about the x-axis (AltAz is left-handed)
- `R_y` and `R_z` are rotation matrices

### ITRS to HADec

The transformation matrix for ITRS to HADec is:

```
M_HADec = [-I_y] @ R_z(lon)
```

Where:
- `[-I_y]` is a reflection about the y-axis (HADec is left-handed)

## Comparison with Traditional Approach

### Traditional ITRS→CIRS→AltAz

The traditional approach:
1. References ITRS to CIRS (involves Earth orientation parameters)
2. Applies aberration corrections
3. Transforms to AltAz

This is appropriate for:
- Distant celestial objects
- When precise aberration corrections are needed
- Scientific observations requiring high accuracy

### New Direct ITRS→AltAz

The new approach:
1. Stays entirely in ITRS
2. Performs simple rotation to observed frame
3. No aberration corrections

This is appropriate for:
- Nearby terrestrial objects (satellites, buildings, mountains)
- When time-invariant Earth-fixed positions are desired
- Simpler, more intuitive transformations

## API Reference

### Functions

#### `itrs_to_observed_mat(observed_frame)`

Create the rotation matrix for ITRS to Observed frame transformation.

**Parameters:**
- `observed_frame` : AltAz or HADec frame

**Returns:**
- `mat` : ndarray - Rotation matrix

#### `itrs_to_observed(itrs_coo, observed_frame)`

Transform ITRS coordinates to Observed coordinates.

**Parameters:**
- `itrs_coo` : ITRS coordinate
- `observed_frame` : AltAz or HADec frame

**Returns:**
- Observed coordinate (AltAz or HADec)

#### `observed_to_itrs(observed_coo, itrs_frame)`

Transform Observed coordinates to ITRS coordinates.

**Parameters:**
- `observed_coo` : AltAz or HADec coordinate
- `itrs_frame` : ITRS frame

**Returns:**
- ITRS coordinate

## Testing

Comprehensive tests are provided in `astropy/coordinates/tests/test_itrs_observed_transformations.py`:

- Round-trip transformations (ITRS→AltAz→ITRS)
- Straight overhead observations
- Time invariance verification
- Unit spherical representation handling
- Array coordinate support
- Different observer locations

## References

This implementation was motivated by recurring issues with satellite observations:
- Issue #13319: Apparent inaccuracy of ITRS to AltAz transform
- The `test_straight_overhead()` test case which demonstrated the nonintuitive solution

## Future Enhancements

Potential future improvements:
- Add refraction corrections (optional)
- Support for velocity transformations
- Additional documentation and examples
