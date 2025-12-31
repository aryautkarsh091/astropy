# Verification of Fix: Header.fromstring and Card.fromstring Accept Python 3 Bytes

## Issue
According to the docs, `Header.fromstring` creates "an HDU header from a byte string containing the entire header data." However, it only accepted Python 3 `str` types, not actual `bytes`.

## Solution
Modified both `Header.fromstring` and `Card.fromstring` to accept both `str` and `bytes` types by:
1. Detecting `bytes` input using `isinstance(data, bytes)`
2. Converting `bytes` to `str` using the existing `decode_ascii` utility function
3. Processing the data normally

## Changes Made

### File: astropy/io/fits/header.py
- **Method:** `Header.fromstring(cls, data, sep='')`
- **Line:** ~350-353
- **Change:** Added bytes detection and conversion
```python
# Accept either str or bytes; convert bytes to str for processing
if isinstance(data, bytes):
    data = decode_ascii(data)
```

### File: astropy/io/fits/card.py
- **Method:** `Card.fromstring(cls, image)`
- **Line:** ~562-565
- **Change:** Added bytes detection and conversion
```python
# Accept either str or bytes; convert bytes to str for processing
if isinstance(image, bytes):
    from .util import decode_ascii
    image = decode_ascii(image)
```

### File: astropy/io/fits/tests/test_header.py
- **Added:** `test_header_fromstring_bytes()` function
- **Added:** `test_card_fromstring_bytes()` function
- **Line:** ~2799-2854

## Verification Steps

### 1. Code Inspection
```bash
# Verify the changes are present
grep -A 5 "isinstance(data, bytes)" astropy/io/fits/header.py
grep -A 5 "isinstance(image, bytes)" astropy/io/fits/card.py
```

Expected output should show the bytes conversion logic.

### 2. Test Examples

#### Example 1: Header.fromstring with bytes
```python
from astropy.io.fits import Header

# This should now work
header_bytes = b'SIMPLE  =                    T / conforms to FITS standard                      '
header = Header.fromstring(header_bytes)
print(header['SIMPLE'])  # Output: True
```

#### Example 2: Card.fromstring with bytes
```python
from astropy.io.fits import Card

# This should now work
card_bytes = b'BITPIX  =                    8 / array data type                                '
card = Card.fromstring(card_bytes)
print(card.keyword)  # Output: BITPIX
print(card.value)    # Output: 8
```

#### Example 3: Multiple cards as bytes
```python
from astropy.io.fits import Header

header_bytes = (
    b'SIMPLE  =                    T / conforms to FITS standard                      '
    b'BITPIX  =                    8 / array data type                                '
    b'NAXIS   =                    0 / number of array dimensions                     '
)
header = Header.fromstring(header_bytes)
print(header['SIMPLE'])  # Output: True
print(header['BITPIX'])  # Output: 8
print(header['NAXIS'])   # Output: 0
```

### 3. Backward Compatibility

The changes maintain 100% backward compatibility:

```python
from astropy.io.fits import Header, Card

# Existing string-based code still works
header_str = 'SIMPLE  =                    T / conforms to FITS standard                      '
header = Header.fromstring(header_str)  # Works as before

card_str = 'BITPIX  =                    8 / array data type                                '
card = Card.fromstring(card_str)  # Works as before
```

## Implementation Details

### Why decode_ascii?
- Already used throughout the codebase for the same purpose
- Handles non-ASCII characters gracefully with warnings
- Consistent with `Header.fromfile` which uses this internally
- Properly converts bytes to Unicode strings

### Pattern Consistency
This implementation follows the existing pattern in `Header._from_blocks`:
```python
if not is_binary:
    block = encode_ascii(block)  # Convert text to bytes
# ... processing ...
read_blocks.append(decode_ascii(block))  # Convert bytes to text
```

Our fix brings this same flexibility directly to the `fromstring` methods.

## Test Coverage

The added tests cover:
1. ✅ Single card as bytes
2. ✅ Multiple cards as bytes
3. ✅ Bytes with separator characters
4. ✅ Different data types (boolean, integer)
5. ✅ Backward compatibility with str input
6. ✅ Comment parsing from bytes

## Files Modified
1. `astropy/io/fits/header.py` - Added bytes support to `Header.fromstring`
2. `astropy/io/fits/card.py` - Added bytes support to `Card.fromstring`
3. `astropy/io/fits/tests/test_header.py` - Added comprehensive tests

## Related Documentation
- Issue mentions that `Header.fromfile` already works with both text and binary modes
- This fix makes `Header.fromstring` and `Card.fromstring` consistent with that behavior
