# Fix for Double Single-Quote ('') Management in FITS Cards

## Problem Description

The management of single-quotes in FITS cards was incorrect when dealing with null strings (double single quotes `''`) at specific positions in long strings that required CONTINUE cards. This manifested when:

1. A string value ending with `''` had a specific length that caused the escaped quotes (`''''`) to be split incorrectly across CONTINUE card boundaries
2. The `_words_group` function would break the string in the middle of an escaped quote sequence

### Example Failing Cases

```python
from astropy.io import fits

# This would fail for certain lengths
for n in [64, 66, 67, 68, 69]:
    card1 = fits.Card('CONFIG', "x" * n + "''")
    card2 = fits.Card.fromstring(str(card1))
    # card1.value != card2.value  <-- BUG!
```

## Root Cause

When a string value like `"x" * 64 + "''"` (66 chars) is formatted:

1. The `''` is escaped to `''''` (4 quotes)
2. Total escaped string: 68 chars
3. `_words_group` splits this into chunks of max 67 chars
4. This splits `''''` into `'''` (chunk 0, 67 chars) and `'` (chunk 1, 1 char)
5. When formatted into CONTINUE cards:
   - Chunk 0 becomes: `'x...x'''&'`
   - Chunk 1 becomes: `'''`
6. When parsing:
   - `'x...x'''&'` is parsed as string `x...x''` (after unescaping and removing `&`)
   - `'''` is parsed as string `'` (interpreted as `''` escaped quote + closing quote)
   - Combined: `x...x'' + '` = `x...x'''` ✗ (one extra quote!)

## Solution

Added a new function `_fix_quote_breaks()` that adjusts chunk boundaries to ensure:
1. No chunk ends with an odd number of quotes (unless it's the last chunk)
2. The total string content is preserved

### Implementation Details

**File: `astropy/io/fits/card.py`**

1. Added function `_fix_quote_breaks(words)` before `_int_or_float()`:
   - Iterates through chunks from `_words_group`
   - Counts trailing quotes in each chunk
   - If a chunk ends with an odd number of quotes and there's a next chunk, moves one quote from the current chunk to the next chunk
   - This prevents breaking an escape sequence across chunk boundaries

2. Modified `_format_long_image()` method:
   - After calling `_words_group()`, now calls `_fix_quote_breaks()` to adjust chunks
   - This ensures proper quote escaping across CONTINUE card boundaries

### Code Changes

```python
def _fix_quote_breaks(words):
    """
    Ensure that string chunks don't break in the middle of escaped quote sequences.
    ...
    """
    if len(words) <= 1:
        return words

    fixed_words = []

    for i in range(len(words)):
        word = words[i]

        # Count trailing quotes in this chunk
        trailing_quotes = 0
        for j in range(len(word) - 1, -1, -1):
            if word[j] == "'":
                trailing_quotes += 1
            else:
                break

        # If this chunk ends with an odd number of quotes and there's a next chunk,
        # move one quote from current chunk to next chunk
        if trailing_quotes > 0 and trailing_quotes % 2 == 1 and i + 1 < len(words):
            word = word[:-1]
            words[i + 1] = "'" + words[i + 1]

        fixed_words.append(word)

    return fixed_words
```

## Test Cases

Added comprehensive test case `test_double_single_quote_in_long_string()` in `astropy/io/fits/tests/test_header.py`:

- Tests strings ending with `''` for lengths 60-69
- Tests strings with `''` in the middle for lengths 50-69
- Verifies that `Card.fromstring(str(card))` preserves the original value

## Verification

The fix was verified to handle all the failing cases correctly:
- Strings ending with `''` at various lengths
- Strings with `''` in the middle at various lengths
- Preserves exact string content through format/parse cycle

## Impact

- **Scope**: Only affects long string values that require CONTINUE cards and contain single quotes
- **Backward Compatibility**: Maintains backward compatibility as it only fixes incorrect behavior
- **Performance**: Minimal performance impact - adds one additional pass over chunks to adjust boundaries
