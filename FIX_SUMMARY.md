# Fix for Double Single-Quote Handling in FITS Cards

## Issue

There was an inconsistency in how double single-quotes (`''`) were handled in FITS card values when the values were long enough to require CONTINUE cards. The double quotes (which represent a single quote character in FITS format) were sometimes incorrectly converted to single quotes (`'`).

### Example

```python
from astropy.io import fits

# Create a card with a value ending in ''
card1 = fits.Card('CONFIG', "x" * 65 + "''")

# Convert to string (card image) and parse back
card2 = fits.Card.fromstring(str(card1))

# These should be equal, but weren't
print(card1.value == card2.value)  # Was False, should be True
```

The issue occurred specifically when:
1. The value length triggered the use of CONTINUE cards (formatted value > 70 chars)
2. The string contained double single-quotes (`''`)
3. The escaped quote pairs were split across CONTINUE card boundaries

## Root Cause

In the `_split()` method of the `Card` class (astropy/io/fits/card.py), when processing CONTINUE cards, each chunk was being unescaped individually with `.replace("''", "'")` at line 862.

When a chunk boundary split an escaped quote pair (e.g., `''''` representing `''`), the individual unescaping produced incorrect results:

1. **Formatting**: Value `"x" * 66 + "''"` (68 chars total)
   - Escaped: `"x" * 66 + "''''"` (70 chars)
   - Split at 67-char boundary:
     - Chunk 0: `"x" * 66 + "'"` (67 chars)
     - Chunk 1: `"'''"` (3 chars)

2. **Original parsing (buggy)**:
   - Chunk 0 unescaped: `"x" * 66 + "'"` (no `''` pairs, stays as 1 quote)
   - Chunk 1 unescaped: `"'''"` → `"''"` (one `''` pair becomes `'`, leaving 2 quotes)
   - Joined: `"x" * 66 + "'" + "''"` = `"x" * 66 + "'''"` (3 quotes) ❌
   - Expected: `"x" * 66 + "''"` (2 quotes) ✓

## Solution

The fix is to **not unescape individual chunks**. Instead:

1. Keep the escaped quotes in each chunk (remove the `.replace("''", "'")` call)
2. Remove only the continuation marker `&`
3. Join the still-escaped chunks
4. Let `_parse_value()` unescape the complete joined string

### Code Changes

**File**: `astropy/io/fits/card.py`

**Location**: `_split()` method, lines 855-882

**Changes**:
- Line 862: Removed `.replace("''", "'")`
- Added comments explaining why unescaping is deferred
- Line 880-881: Join escaped values and wrap in quotes

### Modified parsing flow:

1. **Formatting**: Value `"x" * 66 + "''"` (68 chars total)
   - Escaped: `"x" * 66 + "''''"` (70 chars)
   - Split at 67-char boundary:
     - Chunk 0: `"x" * 66 + "'"` (67 chars)
     - Chunk 1: `"'''"` (3 chars)

2. **Fixed parsing**:
   - Chunk 0 (no unescaping): `"x" * 66 + "'"`
   - Chunk 1 (no unescaping): `"'''"`
   - Joined (still escaped): `"x" * 66 + "'" + "'''"` = `"x" * 66 + "''''"`
   - Wrapped: `'` + `"x" * 66 + "''''"` + `'`
   - Parsed by `_parse_value()`: Unescapes `''''` → `''` ✓
   - Final: `"x" * 66 + "''"` (2 quotes) ✓

## Testing

### Added Test

A comprehensive test was added to `astropy/io/fits/tests/test_header.py`:

**Function**: `test_double_single_quote_in_continue_cards()`

This test covers:
1. Double quotes at the end of strings (n=60..69)
2. Double quotes in the middle of strings (n=50..69)
3. Multiple occurrences of double quotes at various positions

### Running the Test

```bash
pytest astropy/io/fits/tests/test_header.py::TestHeaderFunctions::test_double_single_quote_in_continue_cards -v
```

### Verification Script

A standalone verification script is provided: `verify_fix.py`

```bash
python verify_fix.py
```

## Compatibility

This fix maintains backward compatibility:
- The `_split()` method still returns the same format (keyword, valuecomment)
- `_parse_value()` still performs the unescaping as before
- Existing tests should continue to pass
- Only the internal processing order changed (unescape after join instead of before)

## Files Modified

1. **astropy/io/fits/card.py**
   - Modified `_split()` method to defer unescaping of CONTINUE card chunks

2. **astropy/io/fits/tests/test_header.py**
   - Added `test_double_single_quote_in_continue_cards()` test method

## References

- Issue: Inconsistency in double single-quote ('') management in FITS Card
- Affected versions: All versions prior to this fix
- Fix date: 2025
