# Quick Start: ITRS to Observed Transformations

## When to Use This

✅ **USE** ITRS→AltAz/HADec for:
- Satellites (LEO, MEO, GEO)
- Aircraft
- Drones, balloons
- Terrestrial objects
- Any Earth-fixed coordinate

❌ **DON'T USE** for:
- Stars, planets, galaxies
- Astronomical observations
- Objects requiring aberration corrections

For astronomical objects, use: `ICRS → AltAz/HADec`

## Basic Usage

### Satellite Tracking

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Your observation location
observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=100*u.m)
t = Time('2020-01-01T12:00:00')

# Satellite position from TLE (in ITRS)
satellite = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km, obstime=t)

# Convert to your local sky coordinates
altaz = satellite.transform_to(AltAz(location=observer, obstime=t))

print(f"Azimuth: {altaz.az}")      # Where to point (compass direction)
print(f"Altitude: {altaz.alt}")    # How high to look (elevation angle)
print(f"Distance: {altaz.distance}") # How far away
```

### Aircraft Tracking

```python
from astropy.coordinates import ITRS, HADec, EarthLocation
from astropy.time import Time
from astropy import units as u

# Radar location
radar = EarthLocation(lat=35*u.deg, lon=-120*u.deg, height=50*u.m)
t = Time('2021-06-15T18:30:00')

# Aircraft position
aircraft = ITRS(x=2500*u.km, y=-4000*u.km, z=3500*u.km, obstime=t)

# Convert to Hour Angle / Declination
hadec = aircraft.transform_to(HADec(location=radar, obstime=t))

print(f"Hour Angle: {hadec.ha}")
print(f"Declination: {hadec.dec}")
```

## Key Differences from ICRS Path

| Aspect | ITRS→AltAz (New) | ICRS→AltAz (Old) |
|--------|------------------|------------------|
| Use case | Satellites, nearby objects | Stars, planets |
| Aberration | No (geometric) | Yes (stellar) |
| Steps | 1 direct transform | 2-3 transforms |
| Time handling | ITRS time-invariant | Proper time evolution |
| Best for | Earth-fixed tracking | Astronomy |

## Common Patterns

### Check if Object is Visible

```python
altaz = satellite.transform_to(AltAz(location=observer, obstime=t))

if altaz.alt.deg > 0:
    print(f"Satellite is visible at {altaz.alt.deg:.1f}° altitude")
else:
    print("Satellite is below horizon")
```

### Multiple Satellites

```python
import numpy as np

# Array of satellite positions
n_sats = 10
x = np.linspace(5000, 7000, n_sats) * u.km
y = np.linspace(3000, 4000, n_sats) * u.km
z = np.linspace(4000, 5000, n_sats) * u.km

satellites = ITRS(x=x, y=y, z=z, obstime=t)
altaz_all = satellites.transform_to(AltAz(location=observer, obstime=t))

# Now altaz_all.az, altaz_all.alt are arrays
visible = altaz_all.alt > 0*u.deg
print(f"{visible.sum()} satellites visible")
```

### Round-Trip Transformation

```python
# ITRS → AltAz → ITRS should recover original position
satellite_itrs = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km, obstime=t)
satellite_altaz = satellite_itrs.transform_to(AltAz(location=observer, obstime=t))
satellite_back = satellite_altaz.transform_to(ITRS(obstime=t))

# Check they match
diff = np.sqrt(np.sum((satellite_itrs.cartesian.xyz -
                       satellite_back.cartesian.xyz)**2))
print(f"Round-trip error: {diff.to(u.m)}")  # Should be < 1 μm
```

## Time Handling

⚠️ **Important**: ITRS coordinates are treated as **time-invariant** (tied to Earth's surface).

```python
# Same ITRS position, different observation times
sat = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km, obstime=t1)

# Transform at t1
altaz_t1 = sat.transform_to(AltAz(location=observer, obstime=t1))

# Transform at t2 (different time, but uses same ITRS position)
altaz_t2 = sat.transform_to(AltAz(location=observer, obstime=t2))

# Positions will be identical (ITRS treated as Earth-fixed)
```

If your satellite is *moving* relative to Earth, you need to:
1. Propagate the orbit to get ITRS position at each time
2. Then transform each position separately

## Tips & Tricks

### Converting TLE to ITRS

```python
# Pseudo-code (requires sgp4 library)
from sgp4.api import Satellite, jday

# Load TLE
sat = Satellite.from_tle(line1, line2)

# Propagate
jd, fr = jday(year, month, day, hour, minute, second)
e, r, v = sat.sgp4(jd, fr)

if e == 0:  # Success
    # r is position in TEME (similar to ITRS but needs conversion)
    # Convert TEME → ITRS using astropy
    from astropy.coordinates import TEME, ITRS
    teme = TEME(x=r[0]*u.km, y=r[1]*u.km, z=r[2]*u.km, obstime=t)
    itrs = teme.transform_to(ITRS(obstime=t))

    # Now use ITRS → AltAz
    altaz = itrs.transform_to(AltAz(location=observer, obstime=t))
```

### Getting Observer Location

```python
# From GPS coordinates
observer = EarthLocation(lat=40.7*u.deg, lon=-74.0*u.deg, height=10*u.m)

# Or from named location
from astropy.coordinates import EarthLocation
observer = EarthLocation.of_site('greenwich')

# Or from address (requires internet)
observer = EarthLocation.of_address('New York, NY')
```

### Zenith Angle

```python
altaz = satellite.transform_to(AltAz(location=observer, obstime=t))

# Zenith angle = 90° - altitude
zenith = 90*u.deg - altaz.alt

# Or use the convenience property
zenith = altaz.zen
```

## Troubleshooting

### "Object not at zenith when expected"

If using the old ICRS path, objects directly overhead might not show Alt=90° due to aberration. Solution: Use ITRS→AltAz instead.

### "Positions shift unexpectedly with time"

ITRS positions are Earth-fixed. If your satellite is orbiting, you need to propagate its orbit to get new ITRS positions at each time, then transform each separately.

### "Distance seems wrong"

Check that your ITRS coordinates are geocentric (from Earth's center). If you have topocentric coordinates, they need to be converted first.

## Additional Resources

- Full documentation: `ITRS_OBSERVED_TRANSFORMS.md`
- Implementation details: `IMPLEMENTATION_SUMMARY.md`
- Example comparisons: `examples/itrs_vs_icrs_satellite.py`
- Tests: `astropy/coordinates/tests/test_itrs_observed_transforms.py`

## Questions?

- For satellite tracking: Use ITRS → AltAz/HADec
- For astronomy: Use ICRS → AltAz/HADec
- When in doubt: If your object is within ~50,000 km of Earth, use ITRS

Happy tracking! 🛰️
