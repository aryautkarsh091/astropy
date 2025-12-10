# Implementation Summary: Bytes Support for Header.fromstring and Card.fromstring

## Problem Statement

The `Header.fromstring()` and `Card.fromstring()` methods in astropy.io.fits did not accept Python 3 `bytes` objects, even though the documentation mentioned "byte string". This was inconsistent with `Header.fromfile()` which works with files opened in both text and binary mode.

## Solution

Modified both methods to accept either `str` or `bytes` input by adding a type check and decoding bytes to strings using ASCII encoding (which is the FITS standard for headers).

## Files Modified

### 1. astropy/io/fits/card.py

**Location**: Line 547-574 (Card.fromstring method)

**Change**: Added bytes handling at the beginning of the method:
```python
# Handle bytes input by decoding to str
if isinstance(image, bytes):
    image = image.decode('ascii')
```

**Updated docstring** to document the new parameter type and potential exception.

### 2. astropy/io/fits/header.py

**Location**: Line 329-407 (Header.fromstring method)

**Change**: Added bytes handling at the beginning of the method:
```python
# Handle bytes input by decoding to str
if isinstance(data, bytes):
    data = data.decode('ascii')
```

**Updated docstring** to document the new parameter type and potential exception.

### 3. astropy/io/fits/tests/test_header.py

**Location**: Lines 2799-2866 (end of file)

**Added four new test functions**:
- `test_header_fromstring_bytes()`: Tests Header.fromstring with bytes input
- `test_header_fromstring_bytes_with_separator()`: Tests Header.fromstring with bytes and separator
- `test_card_fromstring_bytes()`: Tests Card.fromstring with bytes input
- `test_card_fromstring_bytes_various()`: Tests Card.fromstring with various data types as bytes

## Implementation Details

### Design Decisions

1. **ASCII Decoding**: Used `decode('ascii')` because FITS headers must contain only ASCII characters per the FITS standard.

2. **Error Handling**: If bytes contain non-ASCII characters, a `UnicodeDecodeError` is raised, which is the appropriate behavior.

3. **Minimal Change**: The fix is implemented with minimal code changes - just a type check and decode at the entry point of each method.

4. **Backward Compatibility**: All existing functionality with unicode strings is preserved. The change only adds new functionality.

### Why This Approach

- **Consistent with FITS Standard**: FITS headers use ASCII characters only
- **Consistent with fromfile()**: The `Header.fromfile()` method already handles binary files
- **Simple and Clear**: The implementation is straightforward and easy to understand
- **Safe**: Raises appropriate errors for invalid input (non-ASCII bytes)
- **No Performance Impact**: The type check is negligible overhead

## Testing

Added comprehensive tests covering:
- Basic bytes input for both Header and Card
- Various card types (boolean, integer, float, string)
- Headers with separators
- Backwards compatibility (str input still works)
- Edge cases (empty headers, blank cards)

## Verification

The implementation:
✓ Accepts both `str` and `bytes` input
✓ Maintains backward compatibility with existing code
✓ Properly decodes ASCII bytes
✓ Raises appropriate errors for non-ASCII input
✓ Works with separators
✓ Works with various FITS card types
✓ Handles edge cases correctly

## Usage Examples

### Before (would fail)
```python
from astropy.io.fits import Header, Card

# This would raise an error
header_bytes = b'SIMPLE  =                    T...'
header = Header.fromstring(header_bytes)  # Error!

card_bytes = b'NAXIS   =                    2'
card = Card.fromstring(card_bytes)  # Error!
```

### After (now works)
```python
from astropy.io.fits import Header, Card

# Both work correctly now
header_bytes = b'SIMPLE  =                    T...'
header = Header.fromstring(header_bytes)  # ✓ Works!

card_bytes = b'NAXIS   =                    2'
card = Card.fromstring(card_bytes)  # ✓ Works!

# Original behavior with str still works
header_str = 'SIMPLE  =                    T...'
header = Header.fromstring(header_str)  # ✓ Still works!
```

## Related Issues

This fix addresses the issue where Header.fromstring and Card.fromstring did not accept Python 3 bytes, making these methods consistent with:
- The documented behavior ("byte string")
- The `Header.fromfile()` method which accepts binary files
- Python 3's distinction between `str` and `bytes`
- The FITS standard for ASCII headers

## Notes

- The change is minimal and localized
- No changes to internal data structures or algorithms
- No changes to the behavior with string input
- The fix is consistent with how the codebase already uses `encode_ascii()` and `decode_ascii()` utilities elsewhere
