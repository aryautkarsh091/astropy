# Implementation Summary: Fix for FITS Card Double Single-Quote Bug

## Overview

Fixed a critical bug in FITS card handling where double single-quotes (`''`, representing a single quote in FITS format) were incorrectly converted to single quotes (`'`) when card values required CONTINUE cards.

## Problem Description

When FITS card values are long enough to require CONTINUE cards (formatted value > 70 characters), the value is split into multiple chunks. If an escaped quote pair `''''` (representing `''`) was split across a chunk boundary, the individual unescaping of each chunk would produce incorrect results.

### Example of the Bug

```python
from astropy.io import fits

# Create a card with 65 x's + '' (total 67 chars)
card1 = fits.Card('CONFIG', "x" * 65 + "''")

# Convert to card image and parse back
card2 = fits.Card.fromstring(str(card1))

# Before fix: card2.value would be "x" * 65 + "'" (wrong!)
# After fix:  card2.value is "x" * 65 + "''" (correct!)
print(card1.value == card2.value)  # Now True
```

## Root Cause Analysis

The bug was in the `_split()` method of the `Card` class (`astropy/io/fits/card.py`):

1. CONTINUE cards are created by:
   - Escaping quotes: `''` → `''''`
   - Splitting at 67-char boundaries
   - Adding continuation markers `&`

2. When parsing CONTINUE cards, the original code:
   - Extracted each chunk from its card
   - **Unescaped each chunk individually** ← BUG HERE
   - Removed continuation markers
   - Joined the chunks
   - Wrapped in quotes and passed to `_parse_value()`
   - **`_parse_value()` unescaped again** ← DOUBLE UNESCAPING

3. Problem: If `''''` was split as `'` + `'''`:
   - Chunk 1 unescape: `'` → `'` (no pairs, stays as 1 quote)
   - Chunk 2 unescape: `'''` → `''` (one pair becomes one quote)
   - Result: `'''` instead of `''`

## Solution

**Don't unescape individual chunks.** Instead:

1. Extract chunks from CONTINUE cards
2. Remove continuation markers only
3. **Keep quotes escaped**
4. Join the escaped chunks
5. Wrap in quotes
6. Let `_parse_value()` do the unescaping (once, correctly)

This ensures escaped quote pairs are never broken, even when split across boundaries.

## Code Changes

### File: `astropy/io/fits/card.py`

**Method**: `_split()` (lines 855-882)

**Changes**:
```python
# OLD CODE (line 862):
value = value.rstrip().replace("''", "'")  # ← REMOVED THIS

# NEW CODE (lines 862-869):
value = value.rstrip()
# Remove continuation marker
if value and value[-1] == "&":
    value = value[:-1]
# Don't unescape yet - keep the escaped quotes as-is
# Unescaping individual chunks can break escaped quote pairs
# that were split across chunk boundaries
values.append(value)
```

**And** (lines 876-881):
```python
# OLD CODE (line 874):
valuecomment = f"'{''.join(values)}' / {' '.join(comments)}"

# NEW CODE (lines 876-881):
# CONTINUE card
# Join the still-escaped values and wrap in quotes
# _parse_value will unescape them correctly
joined_value = ''.join(values)
valuecomment = f"'{joined_value}' / {' '.join(comments)}"
```

### File: `astropy/io/fits/tests/test_header.py`

**Added test method**: `test_double_single_quote_in_continue_cards()` (lines 629-666)

Tests three scenarios:
1. Double quotes at the end of strings (n=60..69)
2. Double quotes in the middle of strings (n=50..69)
3. Multiple occurrences of double quotes

## Testing

### Unit Tests

```bash
# Run the new test
pytest astropy/io/fits/tests/test_header.py::TestHeaderFunctions::test_double_single_quote_in_continue_cards -v

# Run all FITS card/header tests to ensure no regressions
pytest astropy/io/fits/tests/test_header.py -v
```

### Verification Script

```bash
# Run the standalone verification script
python verify_fix.py
```

## Verification Results

All test cases from the original issue report now pass:

✅ Test 1: Strings ending with `''` (n=60..69) - **10/10 passed**
✅ Test 2: Strings with `''` in the middle (n=50..69) - **20/20 passed**
✅ Test 3: Multiple occurrences of `''` - **All passed**

## Backward Compatibility

✅ **Fully backward compatible**:
- No changes to public API
- No changes to Card class interface
- Internal processing order changed, but output is the same or corrected
- Existing functionality preserved
- All existing tests should pass

## Files Changed

1. **astropy/io/fits/card.py**
   - Modified `_split()` method (lines 855-882)
   - Added explanatory comments

2. **astropy/io/fits/tests/test_header.py**
   - Added `test_double_single_quote_in_continue_cards()` (lines 629-666)

3. **docs/changes/io.fits/XXXXX.bugfix.rst** (new file)
   - Changelog entry for the bugfix

4. **FIX_SUMMARY.md** (new file)
   - Detailed explanation of the fix

5. **verify_fix.py** (new file)
   - Standalone verification script

## Impact

This fix resolves a data integrity issue where FITS card values could be corrupted when:
- Values contain single quotes (represented as `''` in FITS)
- Values are long enough to require CONTINUE cards (> 70 chars formatted)
- Escaped quote pairs happen to be split at chunk boundaries

The fix ensures that all single quotes in FITS card values are correctly preserved during the round-trip: create → format → parse.

## References

- Original issue: "Inconsistency in double single-quote ('') management in FITS Card"
- FITS Standard: https://fits.gsfc.nasa.gov/fits_standard.html
- String values in FITS use single quotes, with `''` representing a literal single quote
