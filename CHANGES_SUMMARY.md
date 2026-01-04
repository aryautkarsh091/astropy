# Summary of Changes: Header.fromstring and Card.fromstring Bytes Support

## Issue Description
The methods `Header.fromstring` and `Card.fromstring` in astropy.io.fits did not accept Python 3 bytes, even though the documentation mentioned "byte string". In Python 3, there is a clear distinction between `str` (unicode) and `bytes`, and the methods should accept both for compatibility with files opened in binary mode.

## Solution
Modified both methods to accept both `str` and `bytes` types by detecting bytes input and converting it to str using the existing `decode_ascii` utility function.

## Files Modified

### 1. astropy/io/fits/header.py
**Location:** Lines 329-353

**Changes:**
- Updated `Header.fromstring` docstring to specify `data : str or bytes` parameter type
- Added check to detect bytes input and decode to str using `decode_ascii`

**Code added:**
```python
# Accept bytes and decode to str if necessary
if isinstance(data, bytes):
    data = decode_ascii(data)
```

### 2. astropy/io/fits/card.py
**Location:** Lines 547-571

**Changes:**
- Updated `Card.fromstring` docstring to specify `image : str or bytes` parameter type
- Added import of `decode_ascii` to avoid circular import issues
- Added check to detect bytes input and decode to str using `decode_ascii`

**Code added:**
```python
# Import decode_ascii here to avoid circular import issues
from .util import decode_ascii

# Accept bytes and decode to str if necessary
if isinstance(image, bytes):
    image = decode_ascii(image)
```

### 3. astropy/io/fits/tests/test_header.py
**Location:** Lines 2332-2417

**Changes:**
- Added four new test methods to the `TestHeaderFunctions` class:
  1. `test_card_fromstring_accepts_bytes` - Tests Card.fromstring with various bytes inputs
  2. `test_header_fromstring_accepts_bytes` - Tests Header.fromstring with bytes input
  3. `test_card_fromstring_bytes_vs_str_equivalence` - Verifies bytes and str produce same result
  4. `test_header_fromstring_bytes_vs_str_equivalence` - Verifies bytes and str produce same result

## Behavior

### Before Changes
```python
# This would fail with TypeError or AttributeError
header_bytes = b'SIMPLE  = T'
header = Header.fromstring(header_bytes)  # ERROR!

card_bytes = b'SIMPLE  = T'
card = Card.fromstring(card_bytes)  # ERROR!
```

### After Changes
```python
# Now works correctly
header_bytes = b'SIMPLE  = T'
header = Header.fromstring(header_bytes)  # Works!

card_bytes = b'SIMPLE  = T'
card = Card.fromstring(card_bytes)  # Works!

# Also still works with str
header_str = 'SIMPLE  = T'
header = Header.fromstring(header_str)  # Works!

card_str = 'SIMPLE  = T'
card = Card.fromstring(card_str)  # Works!
```

## Compatibility

- **Python 2:** Not applicable (Astropy dropped Python 2 support)
- **Python 3:** Full support for both `bytes` and `str` types
- **Backward Compatibility:** 100% - existing code using `str` continues to work unchanged
- **Forward Compatibility:** Code can now handle both text and binary file operations

## Benefits

1. **Consistency with Header.fromfile:** The `Header.fromfile` method already accepts files opened in both text and binary modes. Now `fromstring` has the same flexibility.

2. **Better Binary File Support:** Users reading FITS headers from binary streams can now use `fromstring` directly without manual decoding.

3. **Documentation Accuracy:** The documentation mentioned "byte string" but only `str` worked. Now both work as expected.

4. **Non-ASCII Handling:** The `decode_ascii` function properly handles non-ASCII characters by replacing them with '?' and issuing a warning.

## Testing

All tests verify:
- Bytes input is correctly decoded to str
- Str input continues to work unchanged
- Results from bytes and str inputs are equivalent
- Various FITS value types work correctly (boolean, integer, float, string, commentary)
- Non-ASCII bytes are handled gracefully

## Related Issue
This addresses the issue described in the original problem statement where `Header.fromstring` and `Card.fromstring` did not accept Python 3 bytes despite the documentation suggesting they should.
