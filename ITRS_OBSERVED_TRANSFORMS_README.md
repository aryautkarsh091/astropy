# Direct ITRS to Observed Frame Transformations

## Summary

This implementation adds direct transformation functions between ITRS and observed coordinate frames (AltAz and HADec) that stay entirely within the ITRS, avoiding the geocentric vs topocentric aberration issues that arise when transforming through inertial frames like ICRS/GCRS.

## Motivation

Users observing nearby objects (satellites, aircraft, mountains, buildings) have experienced recurring issues with apparent inaccuracies in ITRS to AltAz transformations. The problem stems from:

1. **Geocentric vs Topocentric Aberration**: The previous approach transformed through inertial frames (ICRS/GCRS), which apply aberration corrections appropriate for distant astronomical objects but problematic for nearby terrestrial objects.

2. **ITRS Time Variance Issue**: Attempting to synchronize obstimes during ITRS->ITRS transforms causes the ITRS coordinates (which should be tied to Earth) to drift away due to Earth's orbital motion around the SSB.

## Solution

The new approach:

1. **Stays Within ITRS**: Performs direct rotational transforms between ITRS and observed frames without going through inertial frames.

2. **Treats ITRS as Time-Invariant**: ITRS positions remain tied to the rotating Earth, so changing the output frame's obstime doesn't cause spurious position drift.

3. **Simple Rotation Matrices**: Uses straightforward rotation matrices to convert between geocentric ITRS and topocentric observed coordinates.

## Implementation

### New Files

- `astropy/coordinates/builtin_frames/itrs_observed_transforms.py`: Contains the new transformation functions and helper functions.

### Modified Files

- `astropy/coordinates/builtin_frames/__init__.py`: Imports the new transformation module.
- `astropy/coordinates/tests/test_intermediate_transformations.py`: Adds comprehensive tests for the new transformations.

### Key Functions

1. **`itrs_to_observed_mat(observed_frame)`**: Creates rotation matrix from ITRS to observed frame (AltAz or HADec).

2. **`itrs_to_observed(itrs_coo, observed_frame)`**: Transforms ITRS coordinates to observed coordinates.

3. **`observed_to_itrs(observed_coo, itrs_frame)`**: Transforms observed coordinates back to ITRS.

## Usage Examples

### Example 1: Satellite Directly Overhead

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

# Observer location and time
observer = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
obstime = Time('2010-01-01T00:00:00')

# Satellite 10 km above observer
satellite = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)
satellite_itrs = satellite.get_itrs(obstime)

# Transform to AltAz
satellite_altaz = satellite_itrs.transform_to(AltAz(obstime=obstime, location=observer))

print(f"Altitude: {satellite_altaz.alt}")  # Should be ~90 degrees
print(f"Distance: {satellite_altaz.distance.to(u.km)}")  # Should be ~10 km
```

### Example 2: Round-Trip Transformation

```python
from astropy.coordinates import ITRS, AltAz, EarthLocation
from astropy.time import Time
from astropy import units as u

observer = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.m)
obstime = Time('2010-01-01T00:00:00')

# Create AltAz coordinate
altaz = AltAz(az=45*u.deg, alt=30*u.deg, distance=100*u.km,
              obstime=obstime, location=observer)

# Convert to ITRS and back
itrs = altaz.transform_to(ITRS(obstime=obstime))
altaz_back = itrs.transform_to(AltAz(obstime=obstime, location=observer))

# Round-trip accuracy is excellent (sub-mm, sub-arcsec)
```

## Testing

### New Tests Added

1. **`test_itrs_to_altaz_straight_overhead()`**: Verifies object directly overhead appears at Alt=90°.

2. **`test_itrs_to_hadec_straight_overhead()`**: Verifies object overhead has HA=0 and Dec=latitude.

3. **`test_itrs_observed_roundtrip()`**: Tests round-trip accuracy for various positions.

4. **`test_itrs_to_altaz_nodrift()`**: Ensures ITRS positions don't drift with changing obstime.

5. **`test_itrs_altaz_continuity()`**: Verifies smooth behavior across a range of positions.

### Running Tests

```bash
# Run the new tests
python -m pytest astropy/coordinates/tests/test_intermediate_transformations.py::test_itrs_to_altaz_straight_overhead -v
python -m pytest astropy/coordinates/tests/test_intermediate_transformations.py::test_itrs_to_hadec_straight_overhead -v
python -m pytest astropy/coordinates/tests/test_intermediate_transformations.py::test_itrs_observed_roundtrip -v
python -m pytest astropy/coordinates/tests/test_intermediate_transformations.py::test_itrs_to_altaz_nodrift -v
python -m pytest astropy/coordinates/tests/test_intermediate_transformations.py::test_itrs_altaz_continuity -v
```

## Technical Details

### Coordinate Frame Definitions

**AltAz Frame:**
- Origin: Observer's location
- x-axis: Points North (but flipped to create left-handed system)
- y-axis: Points East
- z-axis: Points to zenith (Up)
- Azimuth: Measured East of North (0° = North, 90° = East)
- Altitude: Angle above horizon

**HADec Frame:**
- Origin: Observer's location
- x-axis: Points to meridian
- y-axis: Points West (left-handed system)
- z-axis: Points to celestial pole
- Hour Angle: Measured from meridian (negative = East, positive = West)
- Declination: Angle above celestial equator

### Rotation Matrix Construction

For **ITRS → AltAz**:
```
mat = minus_x @ rotation_matrix(π/2 - latitude, 'y') @ rotation_matrix(longitude, 'z')
```
where `minus_x` flips the x-axis to create a left-handed system.

For **ITRS → HADec**:
```
mat = minus_y @ rotation_matrix(longitude, 'z')
```
where `minus_y` flips the y-axis to create a left-handed system.

### Time-Invariance

The key insight is that ITRS coordinates should remain tied to the rotating Earth:

- When transforming ITRS → Observed, we don't modify the ITRS coordinates based on time differences
- The output frame's `obstime` is simply adopted without time-based corrections
- This prevents the problematic ITRS→ITRS transformation that references coordinates to the SSB

## Benefits

1. **Accuracy**: Correct handling of topocentric aberration for nearby objects
2. **Simplicity**: Direct transformation without intermediate frames
3. **Intuitive**: ITRS positions stay fixed to Earth's surface
4. **Performance**: Fewer transformation steps
5. **No Drift**: ITRS positions don't spuriously move with time changes

## Compatibility

- The new transformations coexist with existing ICRS<->AltAz transformations
- Existing code using ICRS→AltAz continues to work unchanged
- Transform graph automatically selects the most direct path
- No breaking changes to the API

## References

- Related issue: #13319
- Test case: `test_straight_overhead()` in `test_intermediate_transformations.py`

## Future Enhancements

Potential additions (not implemented in this PR):

1. **Refraction Corrections**: Could be added to the observed frames if needed
2. **Velocity Transformations**: Could extend to handle proper motions and radial velocities
3. **Other Observed Frames**: Similar approach could be applied to other local coordinate systems
