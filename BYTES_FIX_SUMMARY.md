# Fix for Header.fromstring and Card.fromstring to Accept Python 3 Bytes

## Problem Statement

According to the issue description, `Header.fromstring` was documented to accept "byte strings" but in Python 3, this term is ambiguous:
- On Python 2, `str` type could contain raw binary data (true byte strings)
- On Python 3, `str` is unicode text, and `bytes` is the binary data type

The methods only accepted Python 3's `str` (unicode) type, not the `bytes` type, which caused problems when reading FITS files in binary mode.

## Solution

Modified both `Header.fromstring` and `Card.fromstring` to accept both `str` and `bytes` types by:

1. Adding a type check at the beginning of each method
2. Converting `bytes` to `str` using the existing `decode_ascii` utility function
3. Updating docstrings to reflect the new capability

## Changes Made

### 1. Header.fromstring (astropy/io/fits/header.py)

**Location:** Lines 329-362

**Changes:**
- Updated docstring parameter from `data : str` to `data : str or bytes`
- Added bytes-to-string conversion before processing:
  ```python
  # Convert bytes to string if necessary
  if isinstance(data, bytes):
      data = decode_ascii(data)
  ```

### 2. Card.fromstring (astropy/io/fits/card.py)

**Location:** Lines 547-569

**Changes:**
- Updated docstring to include parameter description: `image : str or bytes`
- Added bytes-to-string conversion before processing:
  ```python
  # Convert bytes to string if necessary
  if isinstance(image, bytes):
      from .util import decode_ascii
      image = decode_ascii(image)
  ```

## Technical Details

### Why decode_ascii?

The `decode_ascii` utility function (from `astropy.io.fits.util`) is used because:
1. It properly handles ASCII decoding with error handling
2. It issues appropriate warnings for non-ASCII characters
3. It's consistent with how the rest of the codebase handles binary data
4. It replaces invalid characters with '?' instead of failing

### Backward Compatibility

The fix is fully backward compatible:
- Existing code passing `str` continues to work unchanged
- New code can now pass `bytes` objects
- No API changes or deprecations needed

## Testing

### Manual Verification (test_bytes_minimal.py)

A minimal test was created to verify:
1. The decode_ascii logic works correctly
2. The conversion logic handles both bytes and str
3. The code changes are in place
4. Documentation is updated

Results: ✓ All checks passed

### Integration Tests (test_bytes_integration.py)

Comprehensive tests covering:
- `Header.fromstring` with bytes
- `Header.fromstring` with bytes and separator
- `Card.fromstring` with bytes for various value types:
  - Integer values
  - String values
  - Boolean values
  - Float values
- Integration with `Header.fromfile` for binary mode files

These tests can be integrated into the astropy test suite in:
- `astropy/io/fits/tests/test_header.py`
- `astropy/io/fits/tests/test_core.py`

## Use Cases

This fix enables the following workflows:

### 1. Reading FITS files in binary mode
```python
with open('file.fits', 'rb') as f:
    header_bytes = f.read(2880)  # Read one FITS block
    header = Header.fromstring(header_bytes)
```

### 2. Working with binary data streams
```python
from io import BytesIO
binary_stream = BytesIO(fits_header_bytes)
header_data = binary_stream.read(2880)
header = Header.fromstring(header_data)
```

### 3. Network or API responses
```python
# When receiving FITS data over network as bytes
response_bytes = requests.get(url).content
header = Header.fromstring(response_bytes[:2880])
```

## Related Methods

The counterpart method `Header.fromfile` already handles both text and binary mode files correctly, as mentioned in the issue description. This fix brings `Header.fromstring` and `Card.fromstring` to the same level of compatibility.

## Verification

To verify the fix is working:

```bash
# Run the minimal test
python test_bytes_minimal.py

# Run the integration tests (requires astropy to be built)
python test_bytes_integration.py
```

Expected output: All tests should pass with ✓ marks.

## Files Modified

1. `/app/.stitch-workspace/astropy/astropy/io/fits/header.py`
   - Modified `Header.fromstring` method (lines ~329-362)

2. `/app/.stitch-workspace/astropy/astropy/io/fits/card.py`
   - Modified `Card.fromstring` method (lines ~547-569)

## Files Created (for testing/verification)

1. `test_bytes_minimal.py` - Minimal verification test
2. `test_bytes_integration.py` - Comprehensive integration tests
3. `BYTES_FIX_SUMMARY.md` - This document

## Next Steps

1. Run the full astropy test suite to ensure no regressions
2. Integrate the tests from `test_bytes_integration.py` into the official test suite
3. Consider adding similar support to other methods that might have the same issue
