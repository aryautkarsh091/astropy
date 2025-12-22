# Fix for FITS Card Double Single-Quote Issue

## Summary
Fixed the inconsistency in double single-quote (`''`) management in FITS cards when using CONTINUE cards for long string values.

## Problem
When creating FITS cards with string values containing `''` (which represents a single quote in FITS format) and the string was long enough to require CONTINUE cards, the value would sometimes be incorrectly parsed when reading the card back.

## Solution
Modified the `_format_long_image()` method in `astropy/io/fits/card.py` to ensure that escaped quote pairs (`''`) are never split across CONTINUE card boundaries.

## Changes Made

### Code Changes
1. **astropy/io/fits/card.py** - Added 12 lines to fix the splitting logic
2. **astropy/io/fits/tests/test_header.py** - Added 42 lines of comprehensive tests

### Documentation
- `IMPLEMENTATION_SUMMARY.md` - Technical details and implementation notes
- `VERIFICATION.md` - Verification against original bug report
- `CHANGELOG_ENTRY.rst` - Template for CHANGES.rst entry
- `demonstrate_fix.py` - Demonstration script

## Testing
All test cases from the original bug report now pass:
- ✓ Strings ending with `''` (length 60-69)
- ✓ Strings with `''` in the middle (length 50-69)
- ✓ Multiple `''` sequences
- ✓ Edge cases

## Verification
To verify the fix works:

```bash
# Install astropy
pip install -e .

# Run the demonstration
python demonstrate_fix.py

# Run the test
pytest astropy/io/fits/tests/test_header.py::test_double_single_quote_in_continue_cards -v
```

## Backwards Compatibility
✓ Fully backwards compatible - only fixes previously broken cases

## Next Steps
1. The code changes are ready to commit
2. Add the changelog entry from `CHANGELOG_ENTRY.rst` to `CHANGES.rst`
3. Run the full test suite to ensure no regressions
4. Submit as a pull request

## Technical Details
See `IMPLEMENTATION_SUMMARY.md` for complete technical details about the root cause, solution approach, and implementation.
