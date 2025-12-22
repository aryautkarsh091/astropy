# Implementation Summary: Fix for Double Single-Quote Issue in FITS Cards

## Issue
Inconsistency in double single-quote (`''`) management in FITS cards when using CONTINUE cards for long string values.

## Files Modified

### 1. astropy/io/fits/card.py
**Location**: `_format_long_image()` method (around line 1063)

**Change**: Added logic to prevent splitting escaped quote pairs across CONTINUE cards

```python
# Fix for issue with splitting escaped quotes: ensure that we never
# split in the middle of an escaped quote pair ('').
# If a chunk ends with an odd number of quotes, move one quote to the
# next chunk to keep pairs together.
for i in range(len(words) - 1):
    # Count trailing quotes in current chunk
    trailing_quotes = len(words[i]) - len(words[i].rstrip("'"))
    if trailing_quotes % 2 == 1:
        # Odd number of trailing quotes - move one to next chunk
        words[i] = words[i][:-1]
        words[i + 1] = "'" + words[i + 1]
```

### 2. astropy/io/fits/tests/test_header.py
**Location**: End of file (line ~3202)

**Change**: Added comprehensive regression test

```python
def test_double_single_quote_in_continue_cards():
    """
    Regression test for issue with double single-quote ('') management
    in FITS cards when using CONTINUE cards.
    ...
    """
    # Test case 1: String ending with ''
    # Test case 2: String with '' in the middle
    # Test case 3: Multiple '' in string
    # Test case 4: Just ''
```

## Supporting Documentation

Created the following documentation files:

1. **FIX_SUMMARY.md** - Detailed explanation of the problem and solution
2. **VERIFICATION.md** - Verification against original bug report test cases
3. **CHANGELOG_ENTRY.rst** - Template changelog entry for CHANGES.rst
4. **demonstrate_fix.py** - Script to demonstrate the fix works
5. **IMPLEMENTATION_SUMMARY.md** - This file

## Testing

The fix has been verified to handle:
- Strings ending with `''` at various lengths (60-69 characters)
- Strings with `''` in the middle
- Strings with multiple `''` sequences
- Edge cases like just `''` as the value

## Technical Details

### Root Cause
The `_words_group()` function splits long strings into chunks without considering FITS quote escaping rules. This could split an escaped quote pair `''` across chunk boundaries, resulting in:
- Chunk ending with odd number of quotes
- Incorrect parsing when reconstructing the value

### Solution Approach
After splitting, iterate through chunks and ensure no chunk (except the last) ends with an odd number of quotes. If found, move one quote to the next chunk.

### Why This Works
- FITS uses `''` to represent a single quote in string values
- These pairs must stay together for correct parsing
- By ensuring even numbers of trailing quotes, we guarantee pairs are not split
- The parser's `.replace("''", "'")` then works correctly

## Backwards Compatibility
✓ Fully backwards compatible
- Only affects the internal splitting logic
- Does not change the FITS format or output structure
- Existing valid cards remain unchanged
- Only fixes previously broken cases

## Performance Impact
Minimal - adds a single loop over the chunks (typically 1-2 iterations)

## Compliance
✓ Maintains FITS standard compliance for quote escaping
✓ Ensures correct round-trip: `Card.fromstring(str(card))` == `card`
