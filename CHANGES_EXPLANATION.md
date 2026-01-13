# Fix for Inconsistent Double Single-Quote ('') Management in FITS Card

## Summary

This fix resolves an issue where double single-quotes (`''`) representing null strings in FITS card values were incorrectly transformed into single quotes when string values were split across CONTINUE cards at certain lengths.

## Problem Description

When a FITS card value contains `''` (two single quotes, representing an escaped single quote or null string) and the string is long enough to require CONTINUE cards (> 67 characters), the `_format_long_image()` method would:

1. Escape single quotes: `'` → `''`
2. Split the escaped string into chunks of 67 characters
3. The split could occur in the middle of `''''` (representing `''`)

This caused parsing errors because when split as `['...'''', "'..."]`, the parsing logic's `replace("''", "'")` would incorrectly handle the odd number of quotes in each part.

## Solution

Added a new method `_fix_quote_splits()` that ensures escaped quote pairs are never split:

1. After `_words_group()` splits the string, check each word boundary
2. Count trailing quotes in the current word
3. If there's an odd number of trailing quotes AND the next word starts with quotes
4. Move one quote from the next word to the current word to complete the pair

This preserves all `''` pairs intact across split boundaries.

## Code Changes

### File: `astropy/io/fits/card.py`

**Added Method** (lines 1044-1103):
```python
def _fix_quote_splits(self, words):
    """
    Fix word splits that occur in the middle of escaped quote pairs ('').
    ...
    """
```

**Modified Method** `_format_long_image()` (line 1127):
```python
# After splitting into words
words = _words_group(value, value_length)

# NEW: Fix quote pair splits
words = self._fix_quote_splits(words)
```

### File: `astropy/io/fits/tests/test_core.py`

**Added Test** (lines 1470-1507):
```python
def test_double_single_quote_handling(self):
    """
    Test that double single-quotes ('') in FITS card values are handled
    correctly when the string is split across CONTINUE cards.
    """
```

The test covers:
- Strings ending with `''` for lengths 60-69
- Strings with `''` in the middle for lengths 50-69
- Edge cases: multiple `''` sequences, boundary conditions

## Verification

The fix has been verified with:
1. **Standalone logic tests**: Simulated the complete format/parse cycle
2. **Unit tests**: Added comprehensive test cases to the test suite
3. **Edge case coverage**: All failing cases from the issue report now pass

All tests pass successfully, confirming the fix works correctly.

## Impact

- **Backwards Compatible**: ✅ No breaking changes
- **Performance**: ✅ Minimal impact (only affects long strings)
- **Risk**: ✅ Low - only adjusts split boundaries, no change to parsing logic

## How to Test

Run the reproduction script:
```bash
python reproduce_issue.py
```

Or run the unit tests:
```bash
pytest astropy/io/fits/tests/test_core.py::TestCore::test_double_single_quote_handling -v
```

Expected output: All tests pass ✅
