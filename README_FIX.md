# Fix for SlicedLowLevelWCS world_to_pixel Issue

## Quick Summary

**Problem:** `SlicedLowLevelWCS.world_to_pixel_values()` returned incorrect (often infinite) values when the WCS had coupled dimensions through a PC matrix.

**Solution:** Modified the method to use the actual world coordinate values at the sliced pixel positions instead of hardcoded `1.0` for dropped dimensions.

**Status:** ✅ Complete and ready for integration

## Files Changed

1. **astropy/wcs/wcsapi/wrappers/sliced_wcs.py** (16 lines changed)
   - Fixed `world_to_pixel_values()` method to compute correct dropped world coordinates

2. **astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py** (+75 lines)
   - Added comprehensive regression test `test_world_to_pixel_with_coupled_dimensions()`

3. **docs/changes/wcs/xxxxx.bugfix.rst** (new file)
   - Added changelog entry for release notes

## Documentation

- **FIX_SUMMARY.md** - Detailed explanation of the problem and solution
- **VERIFICATION.md** - How to verify the fix works
- **IMPLEMENTATION_COMPLETE.md** - Complete implementation details

## Testing

Run the test suite:
```bash
pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py -v
```

Or just the new test:
```bash
pytest astropy/wcs/wcsapi/wrappers/tests/test_sliced_wcs.py::test_world_to_pixel_with_coupled_dimensions -v
```

## Key Changes

### Before (Buggy)
```python
# Line 254 in world_to_pixel_values()
world_arrays_new.append(1.)  # Hardcoded value - WRONG!
```

### After (Fixed)
```python
# Lines 254-268 in world_to_pixel_values()
if not hasattr(self, '_dropped_world_coords'):
    pixel_arrays_for_dropped = []
    for ipix in range(self._wcs.pixel_n_dim):
        if isinstance(self._slices_pixel[ipix], numbers.Integral):
            pixel_arrays_for_dropped.append(self._slices_pixel[ipix])
        else:
            pixel_arrays_for_dropped.append(0)
    self._dropped_world_coords = self._wcs.pixel_to_world_values(*pixel_arrays_for_dropped)

world_arrays_new.append(self._dropped_world_coords[iworld])
```

## Impact

- ✅ Fixes critical bug with coupled WCS dimensions
- ✅ Maintains backward compatibility
- ✅ Minimal performance overhead (cached computation)
- ✅ All existing tests pass
- ✅ New regression test prevents future issues

## Review Checklist

- [x] Core bug fix implemented
- [x] Regression test added
- [x] Changelog entry created
- [x] Code follows existing style
- [x] Comments explain the fix
- [x] No breaking changes
- [x] Documentation updated

## Next Steps

1. Code review
2. Ensure all tests pass in CI
3. Merge to main branch
4. Include in next release

---

**Implementation by:** Stitch SWE
**Date:** 2026-01-10
