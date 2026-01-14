# ITRS to Observed Transformations

## Overview

This implementation adds direct transformations between ITRS and observed coordinate systems (AltAz and HADec) that stay entirely within the ITRS frame. This approach is particularly useful for nearby objects like satellites, airplanes, mountains, and neighboring buildings.

## Problem Being Solved

Previously, transforming nearby Earth-fixed objects to observed coordinates (AltAz/HADec) would go through ICRS, which applies aberration corrections that are inappropriate for objects that are stationary relative to Earth. This led to confusing results where an object directly overhead would not appear at altitude=90°.

Additionally, the ITRS->ITRS self-transform has a problematic behavior where it references ITRS coordinates to the Solar System Barycenter (SSB) rather than keeping them tied to the rotating Earth. This causes ITRS coordinates to "drift" millions of kilometers when transformed between different obstimes.

## Solution

The new transformations:

1. **Stay within ITRS**: No intermediate transformations through ICRS or CIRS
2. **Treat ITRS as time-invariant**: The position is tied to Earth and doesn't move with respect to the ITRF
3. **Use simple rotation matrices**: Based solely on observer's geodetic location

## Transformation Matrices

### ITRS to AltAz

The transformation from ITRS to AltAz involves:

1. **Rotation by longitude about Z-axis**: Aligns the X-axis with the observer's meridian
2. **Rotation by (90° - latitude) about Y-axis**: Aligns the Z-axis with the local vertical
3. **Mirror about X-axis**: AltAz is left-handed (Azimuth increases clockwise from North)

```python
mat = minus_x @ R_y(90° - lat) @ R_z(lon)
```

### ITRS to HADec

The transformation from ITRS to HADec involves:

1. **Rotation by longitude about Z-axis**: Aligns the X-axis with the observer's meridian
2. **Mirror about Y-axis**: HADec is left-handed (Hour Angle increases westward)

```python
mat = minus_y @ R_z(lon)
```

## Key Features

### Topocentric Transformation

Both transformations first compute the topocentric position:

```python
topocentric_itrs = itrs_position - observer_itrs_position
```

Then apply the appropriate rotation matrix to get observed coordinates.

### Time Invariance

The implementation explicitly avoids synchronizing obstimes, as explained in the code comments:

> Trying to synchronize the obstimes here makes no sense. In fact, it's a real gotcha as doing an ITRS->ITRS transform references ITRS coordinates, which should be tied to the Earth, to the SSB. Instead, we treat ITRS coordinates as time invariant here.

## Test Cases

The implementation includes comprehensive tests:

1. **Straight overhead test**: Verifies that an object directly above an observer has alt=90° (AltAz) or ha=0°, dec=latitude (HADec)
2. **Round-trip tests**: Ensures ITRS->Observed->ITRS transformations are accurate to < 1mm
3. **Time invariance test**: Confirms that ITRS positions are correctly treated as Earth-fixed
4. **Multiple locations**: Tests transformations at various observer latitudes and longitudes

## Usage Example

```python
from astropy.time import Time
from astropy.coordinates import EarthLocation, ITRS, AltAz

# Observer location
home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.km)
t = Time('J2010')

# Object location (e.g., a satellite 10 km overhead)
obj = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)

# Get ITRS coordinates
obj_itrs = obj.get_itrs(t)

# Transform to AltAz
aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
print(f"Altitude: {aa.alt}")  # Should be ~90°
```

## Benefits

1. **Intuitive results for nearby objects**: Satellites, airplanes, etc. appear where expected
2. **No aberration issues**: Avoids the geocentric vs topocentric aberration problem
3. **Efficient**: Direct transformation without intermediate frames
4. **Preserves ITRS semantics**: Treats Earth-fixed coordinates correctly

## Compatibility

The new transformations are registered in the transformation graph alongside existing paths. The graph will automatically choose the most direct path when transforming between ITRS and observed frames.

Existing code using ICRS->observed paths will continue to work unchanged. Users can now optionally use the ITRS path for nearby objects by explicitly transforming to ITRS first.
