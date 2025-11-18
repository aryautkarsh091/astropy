# Quick Start Guide: ITRS to Observed Transformations

## What's New?

Direct transformations between ITRS (International Terrestrial Reference System) and observed coordinates (AltAz/HADec) for tracking satellites and nearby objects.

## When to Use This?

✅ **Use ITRS→Observed for:**
- Satellites (LEO, MEO, GEO)
- Aircraft
- Space debris
- Balloons, drones
- Terrestrial features (mountains, buildings)
- Any object with Earth-fixed coordinates

❌ **Don't use for:**
- Stars → Use ICRS→Observed instead
- Planets → Use ICRS→Observed instead
- Distant celestial objects → Use ICRS→Observed instead

## Quick Examples

### Track a Satellite

```python
from astropy.coordinates import EarthLocation, ITRS, AltAz
from astropy.time import Time
from astropy import units as u

# Observer location
observer = EarthLocation(lon=-122.4*u.deg, lat=37.8*u.deg, height=100*u.m)

# Observation time
obstime = Time('2024-01-15T12:00:00')

# Satellite position in ITRS (from tracking data)
satellite = ITRS(x=5000*u.km, y=3000*u.km, z=4000*u.km, obstime=obstime)

# Transform to telescope pointing
altaz = satellite.transform_to(AltAz(obstime=obstime, location=observer))

print(f"Point telescope to:")
print(f"  Azimuth:  {altaz.az:.2f}")
print(f"  Altitude: {altaz.alt:.2f}")
print(f"  Distance: {altaz.distance:.1f}")
```

### Object Directly Overhead

```python
import numpy as np
from astropy.coordinates import CartesianRepresentation

# Get observer's ITRS position
obs_itrs = observer.get_itrs(obstime)

# Create point 500 km straight up
radial = obs_itrs.cartesian.xyz / np.linalg.norm(obs_itrs.cartesian.xyz.value)
overhead_pos = CartesianRepresentation(
    obs_itrs.cartesian.xyz + radial * 500 * u.km
)
overhead = ITRS(overhead_pos, obstime=obstime)

# Transform to AltAz
altaz = overhead.transform_to(AltAz(obstime=obstime, location=observer))
print(f"Altitude: {altaz.alt:.2f}")  # Will be ~90 degrees
```

### Reverse Transform (Telescope Pointing to ITRS)

```python
# Where is my telescope pointing in ITRS?
pointing = AltAz(az=180*u.deg, alt=45*u.deg, distance=1000*u.km,
                 obstime=obstime, location=observer)

# Transform to ITRS
itrs = pointing.transform_to(ITRS(obstime=obstime))
print(f"ITRS position: x={itrs.x:.1f}, y={itrs.y:.1f}, z={itrs.z:.1f}")
```

### Using HADec Instead of AltAz

```python
from astropy.coordinates import HADec

# Transform to Hour Angle-Declination
hadec = satellite.transform_to(HADec(obstime=obstime, location=observer))
print(f"Hour Angle: {hadec.ha:.2f}")
print(f"Declination: {hadec.dec:.2f}")
```

## Key Differences from ICRS Transforms

| Aspect | ITRS→Observed (New) | ICRS→Observed (Existing) |
|--------|-------------------|------------------------|
| **Aberration** | No correction | Applied |
| **Light-time** | No correction | Applied |
| **Use case** | Nearby objects | Distant objects |
| **Reference** | Earth-fixed | Celestial |
| **Time treatment** | Invariant | Time-dependent |

## Important Notes

1. **Time Invariance**: ITRS positions are treated as fixed to the Earth. No time-dependent corrections are applied.

2. **No Refraction**: These transformations do not include atmospheric refraction. Set `pressure=0` in AltAz/HADec frames (which is the default).

3. **WGS84 Geodetic**: Observer locations use the WGS84 ellipsoid.

4. **Direct Transform**: These are single-step transformations, not going through intermediate frames like CIRS.

## Troubleshooting

### Q: My satellite appears in the wrong location!

**A:** Make sure your satellite position is in ITRS coordinates, not GCRS or ICRS. Many satellite tracking libraries provide TEME or GCRS coordinates which need conversion.

### Q: Should I use AltAz or HADec?

**A:**
- **AltAz**: Better for telescope pointing (azimuth/altitude)
- **HADec**: Better for equatorial mounts (hour angle/declination)

### Q: Why are my results different from ICRS→AltAz?

**A:** ICRS→AltAz includes stellar aberration (~20 arcseconds) appropriate for stars but incorrect for satellites. Use ITRS→AltAz for nearby objects.

### Q: Can I use this for the Moon?

**A:** The Moon is a special case. If you have lunar ITRS coordinates, yes. But typically you'd use GCRS/ICRS coordinates for the Moon, which should use the ICRS→Observed path.

## More Examples

See the complete example file:
```
astropy/examples/coordinates/itrs_satellite_observation.py
```

## Documentation

Full technical documentation:
```
ITRS_OBSERVED_TRANSFORMS_SUMMARY.md
```

## Testing

Run tests to verify functionality:
```bash
pytest astropy/coordinates/tests/test_itrs_observed_transformations.py -v
```

## Support

For questions or issues:
1. Check the example file
2. Review the documentation
3. Open an issue on the astropy GitHub repository

---

**Implementation Date:** 2024-11-18
**Author:** Stitch SWE
**Astropy Version:** 6.0+ (estimated)
