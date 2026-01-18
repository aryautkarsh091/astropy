# Quick Start Guide: ITRS to Observed Transformations

## What's New?

Astropy now includes direct transformations between ITRS and observed coordinate frames (AltAz and HADec) that are specifically optimized for nearby Earth-fixed or Earth-orbiting objects.

## When to Use This

Use the ITRS → AltAz/HADec transformations when working with:

- **Satellites** in Earth orbit
- **Aircraft** and drones
- **Ground-based objects** (buildings, mountains, radio telescopes)
- **Nearby space objects** (ISS, other spacecraft)

**Do NOT use** for distant celestial objects (stars, planets, galaxies) - the existing ICRS/GCRS path is appropriate for those.

## Simple Example: Satellite Overhead

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Your observing location
observer = EarthLocation(lat=40*u.deg, lon=-105*u.deg, height=1500*u.m)

# Satellite position in ITRS (Earth-Centered Earth-Fixed coordinates)
# Example: ISS position at a specific time
satellite_itrs = ITRS(
    x=6500*u.km,
    y=1000*u.km,
    z=1000*u.km,
    obstime=Time('2020-01-01T12:00:00')
)

# Convert to observer's local AltAz coordinates
satellite_altaz = satellite_itrs.transform_to(
    AltAz(obstime=Time('2020-01-01T12:00:00'), location=observer)
)

print(f"Altitude: {satellite_altaz.alt}")
print(f"Azimuth: {satellite_altaz.az}")
print(f"Distance: {satellite_altaz.distance.to(u.km)}")
```

## Example: Object Directly Overhead

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer location
home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)

# Object 10 km directly above (e.g., aircraft at cruising altitude)
obj = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)

# Get ITRS positions
t = Time('2020-01-01T12:00:00')
itrs_obj = obj.get_itrs(t)

# Transform to AltAz
aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

print(f"Altitude: {aa.alt}")  # Should be ~90 degrees
print(f"Distance: {aa.distance.to(u.km)}")  # Should be ~10 km
```

Output:
```
Altitude: 90.0 deg
Distance: 10.0 km
```

## Example: Hour Angle and Declination

```python
from astropy.coordinates import ITRS, HADec, EarthLocation
from astropy.time import Time
from astropy import units as u

home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
obj = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)

t = Time('2020-01-01T12:00:00')
itrs_obj = obj.get_itrs(t)

# Transform to HADec (Hour Angle-Declination)
hd = itrs_obj.transform_to(HADec(obstime=t, location=home))

print(f"Hour Angle: {hd.ha}")  # Should be ~0 (on meridian)
print(f"Declination: {hd.dec}")  # Should be ~52 degrees (observer's latitude)
```

## Round-Trip Transformations

The transformations are fully reversible:

```python
# Forward: ITRS -> AltAz
aa = itrs_obj.transform_to(AltAz(obstime=t, location=home))

# Reverse: AltAz -> ITRS
itrs_back = aa.transform_to(ITRS(obstime=t))

# Check they match (within millimeters)
import numpy as np
diff = np.linalg.norm(
    (itrs_obj.cartesian.xyz - itrs_back.cartesian.xyz).to(u.m)
)
print(f"Round-trip error: {diff} meters")  # Should be < 0.001 m
```

## Time Invariance Feature

A key feature: ITRS positions are treated as time-invariant Earth-fixed locations:

```python
from astropy.time import Time

t1 = Time('2020-01-01T00:00:00')
t2 = Time('2020-07-01T00:00:00')  # 6 months later

# Same ITRS position
itrs_pos = obj.get_itrs(t1)

# Transform to AltAz at different times
aa1 = itrs_pos.transform_to(AltAz(obstime=t1, location=home))
aa2 = itrs_pos.transform_to(AltAz(obstime=t2, location=home))

# Both give the same result because the ITRS position is Earth-fixed
print(f"Altitude at t1: {aa1.alt}")  # ~90 degrees
print(f"Altitude at t2: {aa2.alt}")  # ~90 degrees (same!)
```

This is different from the GCRS→AltAz path, which would apply aberration and barycentric corrections that shift the position.

## Comparison with Existing Approach

### Old Approach (via CIRS)
```python
# For nearby objects, this gives incorrect results due to aberration
icrs = satellite_itrs.transform_to(ICRS())
cirs = icrs.transform_to(CIRS(obstime=t))
aa = cirs.transform_to(AltAz(obstime=t, location=observer))
# Wrong for satellites! Off by arc-seconds to arc-minutes
```

### New Direct Approach
```python
# Direct transformation, correct for nearby objects
aa = satellite_itrs.transform_to(AltAz(obstime=t, location=observer))
# Correct for satellites!
```

## Benefits

1. **Simpler**: One-step transformation instead of multi-step
2. **Faster**: Fewer intermediate frame calculations
3. **More Accurate**: No unwanted aberration corrections
4. **Intuitive**: ITRS positions stay Earth-fixed
5. **Automatic**: Astropy's transformation graph automatically uses the optimal path

## Technical Details

The transformation uses rotation matrices based on the observer's geodetic coordinates:

1. Converts observer location to longitude/latitude
2. Computes topocentric offset (target - observer)
3. Applies rotation matrix to convert to local horizontal/equatorial frame
4. Handles left-handed coordinate systems correctly

No aberration, nutation, or barycentric corrections are applied, as these are inappropriate for nearby objects.

## Frequently Asked Questions

**Q: Will this break my existing code?**
A: No! The new transformations add a new path in the transformation graph. Your existing code will automatically use the better path.

**Q: Can I still use ICRS → AltAz for stars?**
A: Yes! The existing ICRS → CIRS → AltAz path is still there and is still the correct path for distant objects.

**Q: What about refraction?**
A: Refraction corrections are not yet included in these direct transforms. Set `pressure=0` in your AltAz frame to disable refraction (the default).

**Q: How accurate are these transformations?**
A: Round-trip transformations are accurate to sub-millimeter level for the coordinate positions.

**Q: Can I use this for ground-based telescopes pointing at satellites?**
A: Yes! This is exactly the use case these transformations were designed for.

## Getting Help

If you have questions or encounter issues:

1. Check the issue that motivated this feature: #13319
2. Look at the test cases in `test_intermediate_transformations.py`
3. Read the full implementation summary in `ITRS_OBSERVED_TRANSFORMS_SUMMARY.md`

## Example: Complete Satellite Tracking Script

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time, TimeDelta
from astropy import units as u
import numpy as np

# Observer location (Boulder, CO)
observer = EarthLocation(lat=40*u.deg, lon=-105*u.deg, height=1500*u.m)

# Simulate satellite positions over time
start_time = Time('2020-01-01T12:00:00')
times = start_time + TimeDelta(np.arange(0, 600, 60), format='sec')

# Example satellite orbit (simplified circular orbit)
orbit_radius = 6500 * u.km
orbit_angle = np.linspace(0, 2*np.pi, len(times))

for t, angle in zip(times, orbit_angle):
    # Satellite position in ITRS
    satellite_itrs = ITRS(
        x=orbit_radius * np.cos(angle),
        y=orbit_radius * np.sin(angle),
        z=0 * u.km,
        obstime=t
    )

    # Convert to observer's AltAz
    satellite_altaz = satellite_itrs.transform_to(
        AltAz(obstime=t, location=observer)
    )

    # Print when satellite is above horizon
    if satellite_altaz.alt > 0*u.deg:
        print(f"Time: {t.iso}")
        print(f"  Alt: {satellite_altaz.alt:.2f}")
        print(f"  Az:  {satellite_altaz.az:.2f}")
        print(f"  Dist: {satellite_altaz.distance.to(u.km):.1f}")
        print()
```

This will show you when the satellite is visible from your location and where to point to see it!
