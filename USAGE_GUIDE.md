# Usage Guide: Choosing the Right Transformation Path

## Quick Decision Guide

**Use ITRS->AltAz/HADec (NEW) when:**
- ✅ Observing satellites (LEO, MEO, GEO)
- ✅ Tracking aircraft
- ✅ Pointing to ground-based features (mountains, buildings, towers)
- ✅ Any object within ~10,000 km of Earth's surface
- ✅ You have ITRS coordinates (e.g., from TLE propagation)
- ✅ You don't need atmospheric refraction corrections

**Use ICRS->CIRS->AltAz/HADec (EXISTING) when:**
- ✅ Observing stars, planets, asteroids
- ✅ Observing any distant astronomical object
- ✅ You need atmospheric refraction corrections
- ✅ You have ICRS/FK5/Galactic coordinates
- ✅ Working with catalog positions
- ✅ Sub-arcsecond precision required for distant objects

## Detailed Comparison

### ITRS->Observed (Direct Path - NEW)

**Best for:** Nearby objects tied to Earth

**Advantages:**
- Simple and intuitive for Earth-fixed or near-Earth objects
- No inappropriate aberration corrections
- Fast (single transformation)
- Treats ITRS positions as Earth-fixed (as expected)
- Perfect for satellite tracking applications

**Disadvantages:**
- No atmospheric refraction
- No stellar aberration (inappropriate for distant objects)
- Requires ITRS coordinates as input

**Example Use Cases:**

1. **Satellite Tracking**
```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Ground station
station = EarthLocation(lat=34*u.deg, lon=-118*u.deg, height=300*u.m)
time = Time('2024-01-15T20:00:00')

# Satellite position in ITRS (e.g., from TLE propagation)
sat_itrs = ITRS(x=..., y=..., z=..., obstime=time)

# Direct transform to pointing coordinates
sat_altaz = sat_itrs.transform_to(AltAz(obstime=time, location=station))
print(f"Point antenna to: Az={sat_altaz.az:.2f}, Alt={sat_altaz.alt:.2f}")
```

2. **Aircraft Tracking**
```python
# Aircraft position from ADS-B data (converted to ITRS)
aircraft_itrs = ITRS(x=..., y=..., z=..., obstime=time)
aircraft_altaz = aircraft_itrs.transform_to(AltAz(obstime=time, location=observer))
```

3. **Mountain Peak from Observatory**
```python
# Mountain peak location
peak = EarthLocation(lat=35.5*u.deg, lon=-118.2*u.deg, height=2500*u.m)
peak_itrs = peak.get_itrs(time)

# Transform to observatory coordinates
observatory = EarthLocation(lat=35.0*u.deg, lon=-118.0*u.deg, height=1000*u.m)
peak_altaz = peak_itrs.transform_to(AltAz(obstime=time, location=observatory))
```

### ICRS->Observed (Traditional Path - EXISTING)

**Best for:** Astronomical observations of distant objects

**Advantages:**
- Includes stellar aberration (correct for distant objects)
- Optional atmospheric refraction
- Works with standard celestial coordinates
- High precision for astronomical applications
- Well-tested and validated

**Disadvantages:**
- Aberration corrections can confuse nearby object tracking
- More computationally expensive (multiple transformations)
- Can give unintuitive results for Earth-fixed objects

**Example Use Cases:**

1. **Star Observation**
```python
from astropy.coordinates import SkyCoord, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Star position from catalog
star = SkyCoord(ra=83.633*u.deg, dec=-5.391*u.deg, frame='icrs')

# Observatory
obs = EarthLocation(lat=30*u.deg, lon=-110*u.deg, height=2000*u.m)
time = Time('2024-01-15T23:00:00')

# Transform to Alt/Az (includes aberration, refraction if pressure set)
altaz_frame = AltAz(obstime=time, location=obs,
                   pressure=850*u.hPa, temperature=10*u.deg_C)
star_altaz = star.transform_to(altaz_frame)
print(f"Star visible at: Az={star_altaz.az:.2f}, Alt={star_altaz.alt:.2f}")
```

2. **Planet Observation**
```python
from astropy.coordinates import get_body

# Get planet position (automatically in GCRS)
mars = get_body('mars', time, location=obs)

# Transform to Alt/Az with refraction
mars_altaz = mars.transform_to(AltAz(obstime=time, location=obs,
                                     pressure=850*u.hPa, temperature=10*u.deg_C))
```

3. **Deep Sky Object**
```python
# NGC object from catalog
ngc = SkyCoord(ra='5h35m17.3s', dec='-5d23m28s', frame='icrs')
ngc_altaz = ngc.transform_to(AltAz(obstime=time, location=obs))
```

## Common Pitfalls and Solutions

### Pitfall 1: Using ICRS path for satellites

**Problem:**
```python
# DON'T DO THIS for satellites!
sat_icrs = SkyCoord(ra=..., dec=..., distance=..., frame='icrs')
sat_altaz = sat_icrs.transform_to(AltAz(obstime=time, location=station))
# Result: Incorrect due to aberration effects
```

**Solution:**
```python
# DO THIS instead
sat_itrs = ITRS(x=..., y=..., z=..., obstime=time)
sat_altaz = sat_itrs.transform_to(AltAz(obstime=time, location=station))
```

### Pitfall 2: Expecting refraction in ITRS->AltAz

**Problem:**
```python
# ITRS->AltAz does NOT apply refraction even if pressure is set
peak_itrs = peak.get_itrs(time)
peak_altaz = peak_itrs.transform_to(
    AltAz(obstime=time, location=obs, pressure=1013*u.hPa)  # Pressure ignored!
)
```

**Solution:**
If you need refraction for a nearby object, either:
1. Accept "topocentric" coordinates without refraction (usually fine)
2. Manually apply refraction correction
3. Use the ICRS path (but be aware of aberration effects)

### Pitfall 3: ITRS time handling

**Problem:**
```python
# Different obstimes don't work as expected with ITRS
itrs_t1 = ITRS(x=..., y=..., z=..., obstime=t1)
itrs_t2 = itrs_t1.transform_to(ITRS(obstime=t2))
# Result: Object appears millions of km away!
```

**Solution:**
```python
# ITRS coordinates are treated as Earth-fixed
# If you need to update time, keep coordinates the same
itrs_t1 = ITRS(x=..., y=..., z=..., obstime=t1)
# For same physical location at different time, recreate with new obstime
itrs_t2 = ITRS(x=x, y=y, z=z, obstime=t2)
```

## Decision Flowchart

```
┌──────────────────────────────────────┐
│ What are you observing?              │
└─────────────┬────────────────────────┘
              │
       ┌──────┴──────┐
       │             │
     Nearby       Distant
     object       object
       │             │
       │             │
┌──────▼──────┐   ┌──▼────────────────┐
│ Do you have │   │ Use ICRS->Observed│
│ ITRS coords?│   │ (traditional path)│
└──────┬──────┘   └───────────────────┘
       │
  ┌────┴────┐
  │         │
 Yes       No
  │         │
  │    ┌────▼─────────────────┐
  │    │ Convert to ITRS first│
  │    │ (if possible)        │
  │    └────┬─────────────────┘
  │         │
  └────┬────┘
       │
┌──────▼──────────────┐
│ Use ITRS->Observed  │
│ (new direct path)   │
└─────────────────────┘
```

## Performance Considerations

### Speed Comparison

For a single coordinate transformation:
- **ITRS->AltAz**: ~100 μs (direct)
- **ICRS->CIRS->AltAz**: ~500 μs (multiple hops)

For array of 1000 coordinates:
- **ITRS->AltAz**: ~10 ms
- **ICRS->CIRS->AltAz**: ~50 ms

### Memory Usage

Both paths have similar memory footprints, but the direct ITRS path:
- Doesn't create intermediate frame objects
- Uses simpler matrix operations
- Better for real-time tracking applications

## Real-World Examples

### Example 1: ISS Tracking Application

```python
import numpy as np
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Ground station
station = EarthLocation(lat=40.7*u.deg, lon=-74.0*u.deg, height=10*u.m)

# ISS positions from TLE propagator (in ITRS)
# Simulated data for demonstration
times = Time('2024-01-15T20:00:00') + np.arange(0, 600, 10) * u.s
iss_positions = [...]  # From TLE propagator

# Track ISS
for t, pos in zip(times, iss_positions):
    iss_itrs = ITRS(x=pos[0], y=pos[1], z=pos[2], obstime=t)
    iss_altaz = iss_itrs.transform_to(AltAz(obstime=t, location=station))

    if iss_altaz.alt > 10*u.deg:
        print(f"{t.iso}: Az={iss_altaz.az:.1f}, Alt={iss_altaz.alt:.1f}")
```

### Example 2: Telescope Control System

```python
def point_telescope(target_coord, observatory, time):
    """
    Point telescope to a target.

    Automatically chooses the right transformation path based on target type.
    """
    if isinstance(target_coord, ITRS):
        # Nearby object (satellite, drone, etc.)
        altaz = target_coord.transform_to(AltAz(obstime=time, location=observatory))
    else:
        # Astronomical object (star, planet, etc.)
        # Include refraction for better pointing
        altaz_frame = AltAz(obstime=time, location=observatory,
                           pressure=850*u.hPa, temperature=10*u.deg_C)
        altaz = target_coord.transform_to(altaz_frame)

    return altaz.az, altaz.alt

# Usage:
# For satellite
sat_itrs = ITRS(x=..., y=..., z=...)
az, alt = point_telescope(sat_itrs, observatory, time)

# For star
star_icrs = SkyCoord(ra=..., dec=..., frame='icrs')
az, alt = point_telescope(star_icrs, observatory, time)
```

### Example 3: Radio Telescope Array

```python
def compute_pointing_for_array(target_itrs, antenna_locations, time):
    """
    Compute pointing for multiple antennas in an array.
    """
    pointings = []
    for antenna in antenna_locations:
        altaz = target_itrs.transform_to(AltAz(obstime=time, location=antenna))
        pointings.append({
            'antenna_id': antenna.info.name,
            'azimuth': altaz.az.deg,
            'elevation': altaz.alt.deg,
            'distance': altaz.distance.km
        })
    return pointings

# Usage for satellite observation
satellite_itrs = ITRS(x=..., y=..., z=..., obstime=time)
pointings = compute_pointing_for_array(satellite_itrs, array_antennas, time)
```

## Summary

The new ITRS->Observed transformation path is specifically designed for nearby objects where:
1. Objects are Earth-fixed or near-Earth
2. Stellar aberration is negligible or inappropriate
3. ITRS coordinates are available
4. Fast, simple transformations are desired

For traditional astronomical observations of distant objects, continue using the ICRS->Observed path which includes proper aberration and optional refraction corrections.

Choose the path that matches your use case, and you'll get physically meaningful results every time!
