# Quick Start Guide: ITRS to Observed Transformations

## What's New?

Astropy now supports direct transformations between ITRS and observed frames (AltAz, HADec). This is especially useful for observing satellites, mountains, buildings, and other nearby objects where the traditional ICRS-based approach can be confusing due to aberration effects.

## When to Use This

Use the ITRS-based transformations when:
- ✅ Tracking satellites (LEO, MEO, GEO)
- ✅ Observing terrestrial objects (mountains, buildings, towers)
- ✅ Following aircraft or drones
- ✅ Any Earth-fixed or nearby object

Continue using ICRS-based transformations for:
- ⭐ Stars and distant celestial objects
- 🌙 Solar system bodies (when you need aberration corrections)
- 🔭 Traditional astronomical observations

## Basic Usage

### Example 1: Satellite Tracking

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer location
observer = EarthLocation(lat=35*u.deg, lon=-110*u.deg, height=2000*u.m)
time = Time('2024-01-15T12:00:00')

# Satellite position in ITRS (from TLE or orbit propagation)
satellite = ITRS(
    x=4000*u.km,
    y=5000*u.km,
    z=3000*u.km,
    obstime=time
)

# Transform to observer's AltAz frame
sat_altaz = satellite.transform_to(AltAz(obstime=time, location=observer))

print(f"Altitude: {sat_altaz.alt:.2f}")
print(f"Azimuth: {sat_altaz.az:.2f}")
print(f"Distance: {sat_altaz.distance:.2f}")
```

### Example 2: Mountain Peak Observation

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer in valley
valley = EarthLocation(lat=35.5*u.deg, lon=-106.5*u.deg, height=2000*u.m)
time = Time('2024-06-15T18:00:00')

# Mountain peak nearby
peak = EarthLocation(lat=35.52*u.deg, lon=-106.5*u.deg, height=4000*u.m)
peak_itrs = peak.get_itrs(time)

# Transform to observer's frame
peak_altaz = peak_itrs.transform_to(AltAz(obstime=time, location=valley))

print(f"Peak altitude: {peak_altaz.alt:.2f}")
print(f"Peak azimuth: {peak_altaz.az:.2f}")
print(f"Distance to peak: {peak_altaz.distance:.2f}")
```

### Example 3: Overhead Object

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer
observer = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
time = Time.now()

# Object directly overhead at 10 km altitude
obj = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)
obj_itrs = obj.get_itrs(time)

# Transform to AltAz
obj_altaz = obj_itrs.transform_to(AltAz(obstime=time, location=observer))

print(f"Altitude: {obj_altaz.alt:.6f}")  # Should be exactly 90 degrees!
print(f"Distance: {obj_altaz.distance:.2f}")  # Should be ~10 km
```

## Advanced Usage

### HADec Frame

```python
from astropy.coordinates import ITRS, HADec, EarthLocation
from astropy.time import Time
from astropy import units as u

observer = EarthLocation(lat=45*u.deg, lon=0*u.deg, height=0*u.m)
time = Time('2024-01-01T00:00:00')

# Some ITRS coordinate
itrs_obj = ITRS(x=..., y=..., z=..., obstime=time)

# Transform to HADec (Hour Angle-Declination)
hadec = itrs_obj.transform_to(HADec(obstime=time, location=observer))

print(f"Hour Angle: {hadec.ha}")
print(f"Declination: {hadec.dec}")
```

### Roundtrip Transformations

```python
# Transform from ITRS to AltAz and back
original_itrs = ITRS(x=5000*u.km, y=3000*u.km, z=2000*u.km, obstime=time)

# Forward transform
altaz = original_itrs.transform_to(AltAz(obstime=time, location=observer))

# Reverse transform
back_to_itrs = altaz.transform_to(ITRS(obstime=time))

# Should match original within numerical precision
print(original_itrs.separation_3d(back_to_itrs))  # Very small!
```

## Key Differences from ICRS Path

### ITRS Path (New - for nearby objects)
- Stays within ITRS frame
- No aberration corrections
- Treats ITRS position as Earth-fixed
- Simple rotation matrices
- Fast and direct

### ICRS Path (Existing - for distant objects)
- Goes through ICRS/CIRS frames
- Includes stellar aberration
- Accounts for Earth's motion around SSB
- Full astrometric corrections
- Appropriate for stars

## Common Pitfalls to Avoid

### ❌ Don't forget to set location

```python
# This will raise an error!
altaz = itrs_obj.transform_to(AltAz(obstime=time))  # Missing location!

# Correct:
altaz = itrs_obj.transform_to(AltAz(obstime=time, location=observer))
```

### ❌ Don't use ITRS path for distant objects

```python
# For stars, use ICRS path (existing behavior):
star = SkyCoord(ra=..., dec=..., distance=100*u.pc)
star_altaz = star.transform_to(AltAz(obstime=time, location=observer))
# This automatically uses ICRS path, which is correct for stars
```

### ✅ Do use ITRS path for nearby objects

```python
# For satellites, buildings, etc., use ITRS:
satellite_itrs = ITRS(x=..., y=..., z=...)
sat_altaz = satellite_itrs.transform_to(AltAz(obstime=time, location=observer))
# This uses the new ITRS path, which is correct for nearby objects
```

## Time Handling

The ITRS path treats ITRS coordinates as time-invariant (fixed to Earth):

```python
time1 = Time('2024-01-01T00:00:00')
time2 = Time('2024-01-01T06:00:00')  # 6 hours later

# ITRS position is the same
obj_itrs = ITRS(x=..., y=..., z=..., obstime=time1)

# Transform to AltAz at two different times
aa1 = obj_itrs.transform_to(AltAz(obstime=time1, location=observer))
aa2 = obj_itrs.transform_to(AltAz(obstime=time2, location=observer))

# The AltAz coordinates will be different due to Earth rotation,
# but they both reference the same ITRS position
# (the object hasn't moved in space, but Earth has rotated)
```

## Performance

The ITRS path is faster than the ICRS path because:
- Direct transformation (no intermediate frames)
- Simple rotation matrices
- No aberration calculations
- No velocity corrections

For tracking multiple objects or real-time updates, this can make a significant difference.

## Getting Help

If you encounter issues:
1. Check that location is set in your observed frame
2. Verify you're using ITRS for nearby objects (not ICRS)
3. Ensure coordinates are in the correct frame
4. Check the astropy documentation
5. Ask on the astropy mailing list or GitHub

## Additional Examples

### Satellite Pass Prediction

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time, TimeDelta
from astropy import units as u
import numpy as np

observer = EarthLocation(lat=35*u.deg, lon=-110*u.deg, height=2000*u.m)

# Satellite orbit (simplified - in practice, use TLE)
times = Time('2024-01-15T12:00:00') + TimeDelta(np.arange(0, 600, 10), format='sec')

for t in times:
    # Get satellite ITRS position (from orbit propagator)
    sat_itrs = ITRS(x=..., y=..., z=..., obstime=t)

    # Transform to AltAz
    sat_altaz = sat_itrs.transform_to(AltAz(obstime=t, location=observer))

    # Check if visible (above horizon)
    if sat_altaz.alt > 10*u.deg:
        print(f"Time: {t.iso}, Alt: {sat_altaz.alt:.1f}, Az: {sat_altaz.az:.1f}")
```

### Aircraft Tracking

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Ground station
station = EarthLocation(lat=40*u.deg, lon=-75*u.deg, height=100*u.m)
time = Time.now()

# Aircraft at known position (from ADS-B)
aircraft_lat = 40.5*u.deg
aircraft_lon = -75.5*u.deg
aircraft_alt = 10000*u.m

aircraft_loc = EarthLocation(lat=aircraft_lat, lon=aircraft_lon, height=aircraft_alt)
aircraft_itrs = aircraft_loc.get_itrs(time)

# Transform to station's view
aircraft_altaz = aircraft_itrs.transform_to(AltAz(obstime=time, location=station))

print(f"Aircraft bearing: {aircraft_altaz.az:.1f}")
print(f"Aircraft elevation: {aircraft_altaz.alt:.1f}")
print(f"Distance: {aircraft_altaz.distance.to(u.km):.1f}")
```

## Summary

The new ITRS-based transformations make it much easier and more intuitive to work with nearby objects. Just remember:

- 🛰️ Nearby objects → Use ITRS
- ⭐ Distant objects → Use ICRS (existing behavior)
- 📍 Always set the location attribute
- ⏰ ITRS positions are Earth-fixed (time-invariant)

Happy observing!
