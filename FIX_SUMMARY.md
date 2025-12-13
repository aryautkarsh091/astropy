# Fix for Double Single-Quote ('') Management in FITS Cards

## Issue Description

The management of single-quotes in FITS cards was inconsistent when dealing with null strings (double single quotes `''`). When a string ending with `''` was long enough to require CONTINUE cards, the `''` could be incorrectly transformed into a single quote `'` after round-tripping through `Card.fromstring(str(card))`.

The issue occurred at specific string lengths where the escaped quote sequence `''` would be split across CONTINUE card boundaries.

## Root Cause

When formatting long strings for CONTINUE cards, the code:
1. Escapes single quotes: `'` → `''`
2. Splits the escaped string into chunks using `_words_group()`
3. Formats each chunk as a separate card

The problem was that `_words_group()` could split the string in the middle of an escaped quote pair (`''`), resulting in chunks with an odd number of trailing quotes. This caused the FITS quote escaping to be ambiguous and led to incorrect parsing when reading the cards back.

For example:
- Original: `"x"*64 + "''"`  (64 x's + 2 single quotes)
- After escaping: `"x"*64 + "''''"` (64 x's + 4 single quotes)
- Split at position 67: `["x"*64 + "'''", "'"]` (67 chars, then 1 char)
- The first chunk has 3 trailing quotes (odd!), which breaks the escaping

## Solution

Added a new function `_fix_quote_breaks()` that adjusts word boundaries to ensure each chunk ends with an even number of quotes. This prevents splitting in the middle of escaped quote pairs.

The function:
1. Counts trailing quotes at the end of each chunk
2. If a chunk has an odd number of trailing quotes, moves one quote to the next chunk
3. This ensures `''` pairs are never split across boundaries

## Changes Made

### 1. astropy/io/fits/card.py

#### Added new function `_fix_quote_breaks()` (line 1319):
```python
def _fix_quote_breaks(words):
    """
    Fix word boundaries to prevent splitting FITS escaped quotes ('').

    When a string is split into chunks for CONTINUE cards, we must ensure
    that we don't split in the middle of an escaped quote pair ('').
    This function adjusts the word boundaries to move characters between
    adjacent words so that each word ends with an even number of quotes.
    """
    # Implementation that checks trailing quotes and adjusts boundaries
```

#### Modified `_format_long_image()` method (line 1062-1063):
```python
words = _words_group(value, value_length)
# Adjust word boundaries to avoid splitting escaped quotes ('')
words = _fix_quote_breaks(words)
```

### 2. astropy/io/fits/tests/test_header.py

#### Added comprehensive test `test_continue_card_with_double_single_quotes()` (line 629):
```python
def test_continue_card_with_double_single_quotes(self):
    """
    Regression test for inconsistent handling of double single-quotes ('')
    in CONTINUE cards when the string splits at specific positions.
    """
    # Tests strings ending with '' at various lengths (60-69)
    # Tests strings with '' in the middle followed by more characters
    # Tests multiple pairs of quotes
    # Tests empty string
```

## Test Results

All integration tests pass, including:
- Strings ending with `''` at lengths 60-69 (previously failed at 64, 66, 67, 68)
- Strings with `''` in the middle at lengths 50-69
- Multiple pairs of quotes
- Empty strings

## Verification

The fix was verified with:
1. Syntax checking of modified files
2. Standalone tests of the `_fix_quote_breaks()` function
3. Integration tests simulating the full Card formatting and parsing cycle
4. All tests pass successfully

## Impact

This fix ensures that FITS cards with double single-quotes are handled consistently regardless of string length. The fix is backward compatible and only affects the internal splitting logic for CONTINUE cards.
