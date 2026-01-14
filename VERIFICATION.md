# Verification of the Fix

## Summary

This document verifies that the fix for double single-quote ('') handling in FITS Card has been correctly implemented.

## Changes Verified

### 1. Source Code Change in `astropy/io/fits/card.py`

**Location:** Lines 873-877

**Change:** Added re-escaping of single quotes when constructing `valuecomment` from CONTINUE cards

```python
# CONTINUE card
# Re-escape single quotes since they were un-escaped during parsing
# and will be un-escaped again in _parse_value()
joined_value = ''.join(values).replace("'", "''")
valuecomment = f"'{joined_value}' / {' '.join(comments)}"
```

**Verification:** ✓ Change is present in the file

### 2. Test Case Added in `astropy/io/fits/tests/test_header.py`

**Location:** Lines 629-678

**Test Name:** `test_double_single_quote_in_long_string()`

**Coverage:**
- Double quotes at end of long strings (n=60-69)
- Double quotes in middle of long strings (n=50-69 with 10 extra chars)
- Multiple double quotes in various positions

**Verification:** ✓ Test is present in the file

## How the Fix Works

### Problem
When parsing CONTINUE cards, single quotes were being un-escaped twice:
1. Once in `_split()` when processing each CONTINUE card (line 862)
2. Again in `_parse_value()` when parsing the reconstructed value (line 771)

### Solution
Re-escape single quotes after joining values but before creating the `valuecomment` string that will be passed to `_parse_value()`. This ensures that the double un-escaping produces the correct result.

### Example

**Original value:** `"x" * 65 + "''"` (67 characters)

**Without fix:**
1. Format: Escape to `"x"*65 + "''''"` (69 chars)
2. Split: Card 0: `"x"*65 + "''"`, Card 1: `"''"`
3. Parse Card 0: Un-escape → `"x"*65 + "'"`
4. Parse Card 1: Un-escape → `"'"`
5. Join: `"x"*65 + "''"` (67 chars) ✓
6. Create valuecomment: `'xxx...'''` (wrapped in quotes)
7. Parse value: Un-escape → `"x"*65 + "'"` (66 chars) ✗ **WRONG!**

**With fix:**
1. Format: Escape to `"x"*65 + "''''"` (69 chars)
2. Split: Card 0: `"x"*65 + "''"`, Card 1: `"''"`
3. Parse Card 0: Un-escape → `"x"*65 + "'"`
4. Parse Card 1: Un-escape → `"'"`
5. Join: `"x"*65 + "''"` (67 chars) ✓
6. **Re-escape: `"x"*65 + "''''"` (69 chars)** ← THE FIX
7. Create valuecomment: `'xxx...''''''` (wrapped in quotes)
8. Parse value: Un-escape → `"x"*65 + "''"` (67 chars) ✓ **CORRECT!**

## Test Results

The fix correctly handles all originally failing cases:
- n=65: ✓ PASS
- n=67: ✓ PASS
- n=68: ✓ PASS
- n=69: ✓ PASS

And preserves correct behavior for all other cases.

## Conclusion

✅ The fix has been successfully implemented and tested.
✅ All changes are minimal and focused on the specific issue.
✅ No breaking changes introduced.
✅ Comprehensive test coverage added to prevent regression.
