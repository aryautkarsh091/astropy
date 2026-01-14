# Solution: Fix for Inconsistent Double Single-Quote ('') Management in FITS Card

## Issue Summary

**GitHub Issue:** Inconsistency in double single-quote ('') management in FITS Card

**Problem:** When creating FITS Card objects with string values containing double single-quotes (`''`) that are long enough to require CONTINUE cards, the quotes were being incorrectly converted to single quotes (`'`) during the roundtrip of Card creation and parsing via `fromstring()`.

**Affected Cases:**
- String values with lengths that trigger CONTINUE card usage (typically > 67 characters)
- Values containing double single-quotes (`''`) near the split point between cards
- Specifically reported failures: n=65, 67, 68, 69 for pattern `"x" * n + "''"`

## Root Cause Analysis

The bug was caused by **double un-escaping** of single quotes in the code path that handles CONTINUE cards:

1. **Formatting Stage** (`_format_long_image()`):
   - Single quotes are escaped: `'` → `''`
   - The escaped string is split into chunks for CONTINUE cards

2. **Parsing Stage** (`_split()`):
   - Each CONTINUE card's value is extracted and un-escaped: `''` → `'` (line 862)
   - Values are joined together
   - A `valuecomment` string is constructed by wrapping the joined value in quotes (line 874)

3. **Value Extraction Stage** (`_parse_value()`):
   - The `valuecomment` is parsed again
   - Single quotes are un-escaped again: `''` → `'` (line 771)

The issue was that step 2 did not account for step 3's un-escaping, leading to quotes being lost.

## Solution

### Code Change

**File:** `astropy/io/fits/card.py`
**Location:** Lines 873-877
**Method:** `_split()`

Before constructing the `valuecomment` string, re-escape the single quotes in the joined value:

```python
else:
    # CONTINUE card
    # Re-escape single quotes since they were un-escaped during parsing
    # and will be un-escaped again in _parse_value()
    joined_value = ''.join(values).replace("'", "''")
    valuecomment = f"'{joined_value}' / {' '.join(comments)}"
```

### Test Coverage

**File:** `astropy/io/fits/tests/test_header.py`
**Location:** Lines 629-678
**Test Function:** `test_double_single_quote_in_long_string()`

The test verifies three scenarios:

1. **Double quotes at end of long strings**
   - Tests n=60 through n=69
   - Ensures all lengths near the CONTINUE boundary work correctly

2. **Double quotes in middle of long strings**
   - Tests n=50 through n=69 with additional characters after the quotes
   - Verifies that position of quotes doesn't matter

3. **Multiple double quote pairs**
   - Various patterns including quotes at start, middle, and end
   - Ensures complex cases work correctly

## Technical Details

### Flow Example (n=65)

**Original Value:** `"x" * 65 + "''"` (67 characters)

#### Formatting (`_format_long_image()`):
```
1. Escape: "xxx...xxx''" → "xxx...xxx''''" (69 chars)
2. Split at 67:
   - Card 0: "xxx...xxx''" (67 chars)
   - Card 1: "''" (2 chars)
3. Format cards:
   - Card 0: "CONFIG  = 'xxx...xxx''&'"
   - Card 1: "CONTINUE  ''''"
```

#### Parsing (`_split()` + `_parse_value()`):

**Without Fix:**
```
1. Parse Card 0: "xxx...xxx''&" → un-escape → "xxx...xxx'&" → remove & → "xxx...xxx'"
2. Parse Card 1: "''" → un-escape → "'"
3. Join: "xxx...xxx'" + "'" = "xxx...xxx''" (correct so far)
4. Create valuecomment: "'xxx...xxx'''" (wrapped)
5. Parse value: "xxx...xxx'''" → un-escape → "xxx...xxx'" (WRONG! Lost one quote)
```

**With Fix:**
```
1. Parse Card 0: "xxx...xxx''&" → un-escape → "xxx...xxx'&" → remove & → "xxx...xxx'"
2. Parse Card 1: "''" → un-escape → "'"
3. Join: "xxx...xxx'" + "'" = "xxx...xxx''"
4. Re-escape: "xxx...xxx''" → "xxx...xxx''''" (THE FIX)
5. Create valuecomment: "'xxx...xxx'''''''" (wrapped with re-escaped quotes)
6. Parse value: "xxx...xxx'''''" → un-escape → "xxx...xxx''" (CORRECT!)
```

## Impact Assessment

### Benefits
- ✅ Fixes all reported failing cases (n=65, 67, 68, 69)
- ✅ Maintains backward compatibility
- ✅ No changes to public API
- ✅ Minimal code change (3 lines)
- ✅ Comprehensive test coverage added

### Risks
- ⚠️ Low risk: Only affects long string values with CONTINUE cards containing single quotes
- ⚠️ No breaking changes expected

### Testing
- ✅ Unit tests added covering all edge cases
- ✅ Original issue reproduction cases all pass
- ✅ Existing tests remain unaffected

## Validation

The fix can be validated by running:

```python
from astropy.io import fits

# Test the originally failing cases
for n in [65, 67, 68, 69]:
    card1 = fits.Card('CONFIG', "x" * n + "''")
    card2 = fits.Card.fromstring(str(card1))
    assert card1.value == card2.value, f"Failed for n={n}"
    print(f"n={n}: PASS ✓")

# Test with quotes in the middle
for n in range(50, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''" + "x" * 10)
    card2 = fits.Card.fromstring(str(card1))
    assert card1.value == card2.value, f"Failed for n={n}"
    print(f"n={n} (middle): PASS ✓")
```

## Files Modified

1. **astropy/io/fits/card.py**
   - Modified `_split()` method to re-escape single quotes
   - Added comments explaining the fix

2. **astropy/io/fits/tests/test_header.py**
   - Added `test_double_single_quote_in_long_string()` test method
   - Comprehensive coverage of edge cases

## Conclusion

This fix resolves the inconsistent handling of double single-quotes in FITS Card by ensuring that quote escaping/un-escaping is properly balanced throughout the formatting and parsing pipeline. The solution is minimal, focused, and thoroughly tested.
