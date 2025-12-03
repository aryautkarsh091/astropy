# Changelog Entry for Direct ITRS to Observed Transformations

## coordinates

### New Features

- Added direct transformation paths between ITRS and observed frames (AltAz and HADec) that correctly handle nearby Earth-based objects. The new transformations treat ITRS positions as time-invariant and Earth-fixed, avoiding the geocentric versus topocentric aberration issues that occurred when transforming through CIRS or other intermediate frames. This makes it much simpler and more accurate to track satellites, aircraft, and other nearby objects. [#13319]

### Documentation

- Updated `docs/coordinates/common_errors.rst` to explain the new direct ITRS<->observed transformation approach for nearby objects, including when to use it versus traditional transformation paths through CIRS/ICRS.

### Testing

- Added comprehensive test suite in `test_itrs_observed_transforms.py` covering round-trip accuracy, distance preservation, time-invariance behavior, and comparison with existing approaches.

---

## For the CHANGES.rst file

Add this entry under the appropriate version section:

```rst
coordinates
^^^^^^^^^^^

- Added direct ITRS to AltAz/HADec transformations that correctly handle
  nearby Earth-based objects (satellites, aircraft, etc.) without the
  geocentric/topocentric aberration issues of the previous CIRS-based
  approach. [#13319]
```
