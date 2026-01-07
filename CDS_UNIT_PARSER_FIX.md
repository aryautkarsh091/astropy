# Fix for CDS Unit Parser Division Associativity Issue

## Problem Summary
The CDS unit parser incorrectly parsed composite units with multiple divisions due to right-associative grammar rules. This caused units like `10+3J/m/s/kpc2` to be parsed as `1000*J*s/(m*kpc²)` instead of the correct `1000*J/(m*s*kpc²)`.

## Root Cause
The YACC grammar rules in `astropy/units/format/cds.py` made division operations right-associative instead of left-associative.

## Solution
Modified the grammar rules for both `product_of_units` and `division_of_units` to be left-associative by:
1. Moving recursion to the left side of production rules
2. Ensuring division operates on `product_of_units` to allow proper grouping

## Files Changed

### Modified
- `astropy/units/format/cds.py` - Grammar rules for left-associative operations
- `astropy/units/tests/test_format.py` - Added regression tests

### Added
- `astropy/io/ascii/tests/test_cds_units_issue.py` - Comprehensive integration tests
- `docs/changes/units/cds_division_fix.bugfix.rst` - Changelog for units
- `docs/changes/io.ascii/cds_division_fix.bugfix.rst` - Changelog for io.ascii

### Deleted
- `astropy/units/format/cds_parsetab.py` - Auto-generated, will be recreated
- `astropy/units/format/cds_lextab.py` - Auto-generated, will be recreated

## Testing
Run the following to verify the fix:
```bash
# Unit tests
pytest astropy/units/tests/test_format.py::test_cds_grammar -v

# Integration tests
pytest astropy/io/ascii/tests/test_cds_units_issue.py -v

# All CDS tests
pytest astropy/units/tests/test_format.py -k cds -v
pytest astropy/io/ascii/tests/test_cds*.py -v
```

## Example
Before: `J/m/s` → `J*s/m` (wrong)
After:  `J/m/s` → `J/(m*s)` (correct)

## Impact
- **Fixed**: Multi-division composite units in CDS/MRT files
- **Preserved**: All existing functionality (backward compatible)
- **Standards**: Now compliant with mathematical left-to-right associativity
