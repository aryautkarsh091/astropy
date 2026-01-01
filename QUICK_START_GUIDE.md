# Quick Start Guide: ITRS to Observed Transformations

## 🚀 TL;DR

For nearby objects (satellites, aircraft, buildings), use the direct ITRS transformation:

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Your observation
t = Time('2020-01-01T12:00:00')
observer = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=100*u.m)

# Object location (e.g., satellite)
obj_loc = EarthLocation(lon=10.1*u.deg, lat=45.5*u.deg, height=400*u.km)

# Transform (just 2 lines!)
obj_itrs = obj_loc.get_itrs(t)
obj_altaz = obj_itrs.transform_to(AltAz(obstime=t, location=observer))

print(f"Az: {obj_altaz.az}, Alt: {obj_altaz.alt}")
```

## 📋 When to Use

### ✅ Use Direct ITRS Path For:
- 🛰️ Satellites (LEO, MEO, GEO)
- ✈️ Aircraft
- 🏔️ Mountains, buildings, towers
- 🎈 Balloons, rockets
- 📡 Ground-to-ground line-of-sight

### ❌ Use Standard ICRS Path For:
- ⭐ Stars and galaxies
- 🪐 Planets and asteroids
- ☀️ Sun
- 🌙 Moon (borderline - either works)

## 🎯 Common Scenarios

### Satellite Tracking
```python
satellite_itrs = satellite_loc.get_itrs(time)
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=time, location=ground_station))
```

### Object Overhead
```python
# Object 10 km above observer
observer = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
object_loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=10*u.km)

obj_itrs = object_loc.get_itrs(time)
obj_altaz = obj_itrs.transform_to(AltAz(obstime=time, location=observer))

# Will give Alt ≈ 90°, as expected!
```

### HADec Coordinates
```python
from astropy.coordinates import HADec

obj_itrs = object_loc.get_itrs(time)
obj_hadec = obj_itrs.transform_to(HADec(obstime=time, location=observer))

print(f"HA: {obj_hadec.ha}, Dec: {obj_hadec.dec}")
```

## 🔄 Round-Trip Transformations

```python
# ITRS → AltAz → ITRS (preserves position)
altaz = itrs_coord.transform_to(AltAz(obstime=t, location=loc))
back_to_itrs = altaz.transform_to(ITRS(obstime=t))
# back_to_itrs ≈ itrs_coord (within mm)

# ITRS → HADec → ITRS (preserves position)
hadec = itrs_coord.transform_to(HADec(obstime=t, location=loc))
back_to_itrs = hadec.transform_to(ITRS(obstime=t))
# back_to_itrs ≈ itrs_coord (within mm)
```

## ⚙️ Arrays and Broadcasting

```python
import numpy as np

# Multiple objects
lons = np.array([10, 11, 12]) * u.deg
lats = np.array([45, 46, 47]) * u.deg
heights = np.array([400, 500, 600]) * u.km

# Process all at once
for lon, lat, height in zip(lons, lats, heights):
    obj_itrs = EarthLocation(lon, lat, height=height).get_itrs(t)
    obj_altaz = obj_itrs.transform_to(AltAz(obstime=t, location=observer))
    # ... process obj_altaz
```

## 🎓 Key Concepts

### Time Invariance
ITRS coordinates are **time-invariant** (tied to Earth's surface):
```python
# Same location at different times
loc = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=100*u.m)
itrs_2010 = loc.get_itrs(Time('2010-01-01'))
itrs_2020 = loc.get_itrs(Time('2020-01-01'))
# itrs_2010 ≈ itrs_2020 (position fixed to Earth)
```

### No Aberration
Direct path = no stellar aberration (correct for nearby objects):
```python
# For a satellite, you want topocentric position
# NOT geocentric position corrected for Earth's motion around Sun
satellite_itrs = satellite_loc.get_itrs(t)  # topocentric
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=t, location=observer))
```

## 🆚 Comparison

### Old Way (Complex)
```python
cirs_geo = obj.get_itrs(t).transform_to(CIRS(obstime=t))
obsrepr = home.get_itrs(t).transform_to(CIRS(obstime=t)).cartesian
cirs_repr = cirs_geo.cartesian - obsrepr
topocentric_cirs_frame = CIRS(obstime=t, location=home)
cirs_topo = topocentric_cirs_frame.realize_frame(cirs_repr)
aa = cirs_topo.transform_to(AltAz(obstime=t, location=home))
```

### New Way (Simple)
```python
obj_itrs = obj.get_itrs(t)
aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))
```

## 🐛 Troubleshooting

### "Object not overhead when it should be"
✅ **Solution**: Use direct ITRS path (that's what this is for!)

### "Results differ from ICRS path"
✅ **Expected**: For nearby objects, ITRS path is correct

### "Need refraction correction"
✅ **Add pressure parameter**:
```python
AltAz(obstime=t, location=loc, pressure=1013*u.hPa, temperature=15*u.deg_C)
```
(Refraction handled by existing mechanisms)

### "Time seems to be ignored"
✅ **By design**: ITRS is time-invariant; obstime of output frame is adopted

## 📚 Learn More

- `ITRS_OBSERVED_TRANSFORMS_README.md` - Full documentation
- `IMPLEMENTATION_SUMMARY.md` - Technical details
- `test_itrs_observed_transforms.py` - Example usage in tests

## ✨ Pro Tips

1. **Start with ITRS**: For nearby objects, go straight to ITRS, skip ICRS
2. **Check distance**: If object < 1000 km away, use direct path
3. **Round-trip test**: Verify transformations with `transform_to()` both ways
4. **Arrays work**: Process multiple objects efficiently
5. **Location required**: Always provide observer's `location` parameter

---

**Remember**: For nearby Earth-related objects → ITRS → AltAz/HADec (direct)
            For distant astronomical objects → ICRS → GCRS → CIRS → AltAz/HADec

Happy observing! 🔭
