# Direct ITRS to Observed Transformations

## Overview

This document describes the new direct transformation approach for converting between ITRS (International Terrestrial Reference System) and observed coordinate frames (AltAz and HADec).

## Motivation

Previously, transformations from ITRS to observed frames (AltAz, HADec) would go through intermediate frames like CIRS or ICRS. This approach has several issues when dealing with nearby objects like satellites, aircraft, or terrestrial features:

1. **Geocentric vs Topocentric Aberration Confusion**: The intermediate transformations include aberration corrections that are appropriate for celestial objects but confusing for nearby Earth-fixed objects.

2. **ITRS Time Variance Issue**: The standard ITRS->ITRS transform at different times references ITRS coordinates to the Solar System Barycenter (SSB), causing nearby objects to be "lost in the wake of Earth's orbit" - potentially millions of kilometers from their intended position.

3. **Non-intuitive Workarounds**: Users had to use complex workarounds involving topocentric CIRS frames to get correct results for overhead objects.

## The New Approach

The new direct transformation:

1. **Stays entirely within ITRS**: Treats ITRS positions as time-invariant and fixed to the Earth.

2. **Simple geometric transformations**: Uses rotation matrices to convert between ITRS and topocentric observed coordinates.

3. **No time-dependent corrections**: Since we're staying within an Earth-fixed frame, we don't apply aberration or other time-dependent corrections that would be appropriate for distant objects.

## Usage

### Basic Example - Satellite Tracking

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Observer location
observatory = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100*u.m)

# ITRS position of a satellite (e.g., from TLE propagation)
# This stays fixed to the Earth's rotating frame
satellite_itrs = ITRS(x=4000*u.km, y=5000*u.km, z=3000*u.km,
                      obstime=Time('2020-01-01T12:00:00'))

# Transform to AltAz for telescope pointing
altaz_frame = AltAz(location=observatory, obstime=Time('2020-01-01T12:00:00'))
satellite_altaz = satellite_itrs.transform_to(altaz_frame)

print(f"Altitude: {satellite_altaz.alt}")
print(f"Azimuth: {satellite_altaz.az}")
```

### Overhead Object Example

The classic test case for coordinate transformations is an object directly overhead:

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Observer location
home = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.m)
time = Time('J2010')

# Object 10 km directly overhead
home_itrs = home.get_itrs(time)
overhead_itrs = ITRS(home_itrs.cartesian + [0, 0, 10]*u.km, obstime=time)

# Transform to AltAz
aa = overhead_itrs.transform_to(AltAz(location=home, obstime=time))

# Should be at altitude 90 degrees (within numerical precision)
print(aa.alt)  # Should be very close to 90 degrees
```

## Technical Details

### Transformation Matrices

#### ITRS to AltAz

The transformation consists of:

1. **Longitude rotation**: Rotate by observer's longitude about the z-axis
2. **Latitude rotation**: Rotate by (90° - latitude) about the y-axis
3. **Handedness correction**: Flip the x-axis (AltAz is left-handed)

The combined matrix is:
```
M = minus_x @ R_y(90° - lat) @ R_z(lon)
```

where `minus_x` is a diagonal matrix with diagonal elements [-1, 1, 1].

#### ITRS to HADec

The transformation for HADec is simpler:

1. **Longitude rotation**: Rotate by observer's longitude about the z-axis
2. **Handedness correction**: Flip the y-axis (HADec is left-handed)

The combined matrix is:
```
M = minus_y @ R_z(lon)
```

where `minus_y` is a diagonal matrix with diagonal elements [1, -1, 1].

### Topocentric vs Geocentric

The transformation includes a crucial step of converting from geocentric ITRS coordinates to topocentric coordinates:

```python
topocentric_itrs = geocentric_itrs - observer_location_itrs
```

This subtraction gives the position vector from the observer to the target, which is what we need for computing altitude and azimuth.

### Time Invariance

A key feature of this approach is that **ITRS coordinates are treated as time-invariant**. When transforming from ITRS to an observed frame, the `obstime` of the output frame is adopted from the target frame, not synchronized with the input ITRS frame's obstime.

This is intentional because:
- ITRS positions should stay fixed to the Earth's surface
- Performing an ITRS->ITRS transformation at different times incorrectly references the position to the SSB
- For nearby objects, we want their position relative to the observer, not relative to the solar system barycenter

## Comparison with Previous Approach

### Old Approach (via CIRS)

```python
# Complex workaround for overhead object
cirs_geo = obj.get_itrs(t).transform_to(CIRS(obstime=t))
obsrepr = home.get_itrs(t).transform_to(CIRS(obstime=t)).cartesian
cirs_repr = cirs_geo.cartesian - obsrepr
topocentric_cirs_frame = CIRS(obstime=t, location=home)
cirs_topo = topocentric_cirs_frame.realize_frame(cirs_repr)
aa = cirs_topo.transform_to(AltAz(obstime=t, location=home))
```

### New Approach (direct)

```python
# Much simpler!
itrs_obj = obj.get_itrs(t)
aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))
```

## Limitations and Caveats

1. **No refraction correction**: The current implementation does not include atmospheric refraction. This can be added if needed.

2. **Nearby objects only**: This approach is designed for objects that are fixed relative to Earth (satellites in Earth orbit, aircraft, buildings, etc.). For distant celestial objects, use the standard ICRS -> CIRS -> AltAz path.

3. **No aberration**: Since we're staying within ITRS, we don't apply stellar aberration corrections. This is correct for Earth-fixed objects but would be wrong for distant stars.

## Testing

The implementation includes comprehensive tests in:
- `astropy/coordinates/tests/test_itrs_observed_transforms.py`

Key test cases include:
- Overhead position (altitude = 90°)
- Meridian position (hour angle = 0)
- Round-trip transformations (ITRS -> AltAz -> ITRS)
- Distance preservation
- Time invariance

## References

- Issue #13319: Discussion of apparent inaccuracy in ITRS to AltAz transforms for satellites
- `test_intermediate_transformations.py::test_straight_overhead()`: Original test demonstrating the workaround
