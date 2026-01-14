# Fix for Double Single-Quote ('') Handling in FITS Card

## Problem Description

When FITS Card values contain double single-quotes (`''`) and are long enough to require CONTINUE cards, the quotes were being incorrectly handled during the roundtrip of Card creation and parsing via `fromstring()`.

### Symptoms

For certain string lengths (specifically n=65, 67, 68, 69 for values like `"x" * n + "''"`), the double single-quotes were being converted to single quotes:

```python
card1 = fits.Card('CONFIG', "x" * 65 + "''")
card2 = fits.Card.fromstring(str(card1))
# card1.value == "xxx...xxx''"  (67 chars)
# card2.value == "xxx...xxx'"   (66 chars) <- Lost one quote!
```

### Root Cause

The issue was caused by **double un-escaping** of single quotes:

1. When formatting long strings in `_format_long_image()`, single quotes are escaped: `'` → `''`
2. The escaped string is split into CONTINUE cards
3. When parsing in `_split()`, each card's value is un-escaped: `''` → `'` (line 862)
4. The values are joined and wrapped in quotes to create a `valuecomment` string (line 874)
5. This `valuecomment` is later parsed by `_parse_value()`, which un-escapes again: `''` → `'` (line 771)

The second un-escaping in step 5 was not accounted for in step 4, causing quotes to be lost.

## Solution

In the `_split()` method, after un-escaping and joining values from CONTINUE cards, **re-escape** the single quotes before wrapping them in quotes to construct the `valuecomment`:

```python
# Before (line 874):
valuecomment = f"'{''.join(values)}' / {' '.join(comments)}"

# After:
joined_value = ''.join(values).replace("'", "''")  # Re-escape!
valuecomment = f"'{joined_value}' / {' '.join(comments)}"
```

This ensures that when `_parse_value()` un-escapes the quotes, the result is correct.

## Changes Made

### 1. astropy/io/fits/card.py (lines 873-877)

```python
else:
    # CONTINUE card
    # Re-escape single quotes since they were un-escaped during parsing
    # and will be un-escaped again in _parse_value()
    joined_value = ''.join(values).replace("'", "''")
    valuecomment = f"'{joined_value}' / {' '.join(comments)}"
```

### 2. astropy/io/fits/tests/test_header.py (added test at line 629)

Added comprehensive regression test `test_double_single_quote_in_long_string()` that verifies:
- Double quotes at end of long strings (n=60-69)
- Double quotes in middle of long strings
- Multiple double quotes in various positions

## Testing

The fix has been verified to:
1. Correct all originally failing cases (n=65, 67, 68, 69)
2. Preserve correct behavior for passing cases
3. Handle double quotes at various positions in the string
4. Work with multiple double quote pairs in a single value

## Impact

This is a bug fix with no breaking changes. The fix only affects the handling of long string values (requiring CONTINUE cards) that contain single quotes. Normal string handling is unchanged.
