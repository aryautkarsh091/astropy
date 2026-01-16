# Quick Reference: ITRS to Observed Transformations

## When to Use

Use direct ITRS transformations for **nearby objects**:
- ✅ Satellites and space stations
- ✅ Aircraft and drones
- ✅ Mountains and buildings
- ✅ Any terrestrial object

Use standard transformations (ICRS/GCRS/CIRS) for **distant objects**:
- ✅ Stars
- ✅ Planets
- ✅ Deep sky objects

## Basic Usage

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
import astropy.units as u

# Your observation location
observer = EarthLocation(lon=-120*u.deg, lat=40*u.deg, height=100*u.m)
obs_time = Time('2020-01-01T12:00:00')

# Object in ITRS coordinates (e.g., from satellite TLE)
target = ITRS(x=1000*u.km, y=2000*u.km, z=3000*u.km, obstime=obs_time)

# Transform to AltAz - simple!
target_altaz = target.transform_to(AltAz(location=observer, obstime=obs_time))

# Get pointing information
print(f"Point telescope to: Az={target_altaz.az:.2f}, Alt={target_altaz.alt:.2f}")
```

## Common Patterns

### Pattern 1: Overhead Object

```python
# Get observer's ITRS position
obs_itrs = observer.get_itrs(obs_time)

# Create point 10 km above
obs_cart = obs_itrs.cartesian
radial = obs_cart / obs_cart.norm()
overhead = ITRS(obs_cart + 10*u.km * radial, obstime=obs_time)

# Transform
overhead_altaz = overhead.transform_to(AltAz(location=observer, obstime=obs_time))
# Result: altitude ≈ 90°
```

### Pattern 2: Satellite from TLE

```python
from skyfield.api import EarthSatellite, load

# Get satellite position (example using Skyfield)
ts = load.timescale()
t_skyfield = ts.utc(2020, 1, 1, 12, 0, 0)
satellite = EarthSatellite(line1, line2, 'ISS')
geocentric = satellite.at(t_skyfield)

# Convert to ITRS
pos = geocentric.position.km
sat_itrs = ITRS(x=pos[0]*u.km, y=pos[1]*u.km, z=pos[2]*u.km,
                obstime=obs_time)

# To AltAz
sat_altaz = sat_itrs.transform_to(AltAz(location=observer, obstime=obs_time))
```

### Pattern 3: Multiple Objects

```python
import numpy as np

# Array of objects
n = 100
x = np.random.randn(n) * 1000 * u.km
y = np.random.randn(n) * 1000 * u.km
z = np.random.randn(n) * 1000 * u.km

objects = ITRS(x=x, y=y, z=z, obstime=obs_time)

# Transform all at once (fast!)
objects_altaz = objects.transform_to(AltAz(location=observer, obstime=obs_time))

# Filter visible objects
visible = objects_altaz[objects_altaz.alt > 0*u.deg]
```

### Pattern 4: Round Trip

```python
# Start in AltAz
original = AltAz(az=180*u.deg, alt=45*u.deg, distance=10*u.km,
                 location=observer, obstime=obs_time)

# To ITRS
itrs = original.transform_to(ITRS(obstime=obs_time))

# Back to AltAz
final = itrs.transform_to(AltAz(location=observer, obstime=obs_time))

# Should match original (within numerical precision)
```

### Pattern 5: HADec Frame

```python
from astropy.coordinates import HADec

# Transform to Hour Angle / Declination
target_hadec = target_itrs.transform_to(HADec(location=observer, obstime=obs_time))

print(f"Hour Angle: {target_hadec.ha:.2f}")
print(f"Declination: {target_hadec.dec:.2f}")
```

## Key Differences from Standard Transforms

| Feature | Direct ITRS | Standard (via CIRS) |
|---------|-------------|---------------------|
| Speed | Fast | Slower |
| Aberration | No | Yes |
| Light deflection | No | Yes |
| Best for | Nearby objects | Distant objects |
| Accuracy for satellites | Exact | Wrong by ~20" |
| Accuracy for stars | Wrong | Exact |

## Common Pitfalls

### ❌ Don't do this for stars:
```python
# WRONG for distant objects!
star_itrs = ITRS(x=..., y=..., z=..., obstime=t)
star_altaz = star_itrs.transform_to(AltAz(location=loc, obstime=t))
# Missing aberration correction
```

### ✅ Do this instead:
```python
# Correct for distant objects
star_icrs = ICRS(ra=..., dec=..., distance=...)
star_altaz = star_icrs.transform_to(AltAz(location=loc, obstime=t))
# Includes all necessary corrections
```

### ❌ Don't synchronize obstimes for terrestrial objects:
```python
# Unnecessary and potentially confusing
itrs_t1 = ITRS(..., obstime=t1)
itrs_t2 = itrs_t1.transform_to(ITRS(obstime=t2))  # DON'T DO THIS
# This references to Solar System Barycenter, not what you want!
```

### ✅ Do this instead:
```python
# Correct - treat ITRS as time-invariant
itrs_pos = ITRS(..., obstime=t1)
altaz_t2 = itrs_pos.transform_to(AltAz(location=loc, obstime=t2))
# Uses t2 for frame orientation, position stays Earth-fixed
```

## Performance Tips

1. **Batch transformations** when possible:
   ```python
   # Good - one transform call
   many = ITRS(x=x_array, y=y_array, z=z_array, obstime=t)
   result = many.transform_to(altaz_frame)

   # Bad - loop over individual transforms
   for i in range(n):
       single = ITRS(x=x_array[i], y=y_array[i], z=z_array[i], obstime=t)
       result[i] = single.transform_to(altaz_frame)  # Slower!
   ```

2. **Reuse frames** when location/time are the same:
   ```python
   # Good - create frame once
   altaz_frame = AltAz(location=observer, obstime=obs_time)
   for target in targets:
       result = target.transform_to(altaz_frame)

   # Bad - recreate frame each time
   for target in targets:
       result = target.transform_to(AltAz(location=observer, obstime=obs_time))
   ```

3. **Avoid unnecessary unit conversions**:
   ```python
   # Good - keep units consistent
   x_km = x_meters.to(u.km)  # Convert once
   itrs = ITRS(x=x_km, y=y_km, z=z_km, obstime=t)

   # Bad - convert every iteration
   for i in range(n):
       itrs = ITRS(x=x_meters[i].to(u.km), ...)  # Slower!
   ```

## Troubleshooting

### "My overhead satellite isn't at 90° altitude!"

**Check**: Are you using ICRS/GCRS coordinates?
- **Solution**: Convert to ITRS first, then to AltAz

### "Round-trip gives different results"

**Check**: Are the frames consistent?
- **Solution**: Use same location and obstime for both directions

### "Getting different results than online calculators"

**Check**: What reference frame does the calculator use?
- Many calculators assume topocentric corrections
- Verify whether aberration should be included
- Check if refraction is applied

### "Transformation seems slow"

**Check**: Are you transforming one object at a time?
- **Solution**: Use array operations for multiple objects
- Profile your code to find bottlenecks

## More Information

- **Full documentation**: See `ITRS_OBSERVED_TRANSFORMS.md`
- **Examples**: Run `example_itrs_transforms.py`
- **Tests**: See `test_intermediate_transformations.py`
- **Code**: `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`

## Quick Decision Tree

```
Do you have coordinates for a nearby object?
├─ Yes → Use direct ITRS transforms
│  └─ Is it in ITRS already?
│     ├─ Yes → transform_to(AltAz/HADec) directly ✓
│     └─ No → Convert to ITRS first, then transform ✓
└─ No (distant object) → Use standard transforms (ICRS/GCRS) ✓
```

## Summary

**For satellites and nearby objects:**
```python
satellite_itrs.transform_to(AltAz(location=observer, obstime=t))
```

**For stars and distant objects:**
```python
star_icrs.transform_to(AltAz(location=observer, obstime=t))
```

Choose based on **object distance**, not coordinate frame preference!
