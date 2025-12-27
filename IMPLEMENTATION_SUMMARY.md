# Implementation Summary: Fix for CDS Unit Parsing with Multiple Divisions

## Issue
When reading MRT (CDS format) files with `astropy.table`, composite units with multiple divisions were incorrectly parsed due to right-associative grammar rules.

**Example**: `10+3J/m/s/kpc2` was parsed as `1000 J * s / (m * kpc²)` instead of the correct `1000 J / (m * s * kpc²)`.

## Solution
Modified the CDS parser grammar to handle multiple divisions correctly by introducing a `denominator` context that treats all terms after the first division as being multiplied together in the denominator.

## Files Modified

### 1. astropy/units/format/cds.py
**Core grammar fix:**
- Changed `p_division_of_units` to use `denominator` instead of `combined_units`
- Added new `p_denominator` function with three grammar rules:
  - `denominator : unit_expression` (base case)
  - `denominator : unit_expression DIVISION denominator` (subsequent divisions multiply)
  - `denominator : unit_expression PRODUCT denominator` (products in denominator)

**Key insight**: After the first `/`, subsequent `/` operators multiply terms into the denominator rather than dividing them.

### 2. astropy/units/tests/test_format.py
**Added test cases** to the existing `test_cds_grammar` parametrized test:
- `J/m/s/kpc2` → `u.J / u.m / u.s / u.Unit("kpc")**2`
- `J/s/kpc2` → `u.J / u.s / u.Unit("kpc")**2`
- `erg/cm/s/AA` → `u.erg / u.cm / u.s / u.AA`

### 3. astropy/io/ascii/tests/test_cds.py
**Added integration test** `test_multiple_division_cds_units()`:
- Tests reading a complete MRT file with problematic units
- Verifies `10+3J/m/s/kpc2` parses to `1000 J / (m s kpc2)`
- Verifies `10-7J/s/kpc2` parses to `1e-7 J / (s kpc2)`
- Checks data values are read correctly

### 4. Deleted Parser Tables
Removed generated parser tables to force regeneration with new grammar:
- `astropy/units/format/cds_lextab.py`
- `astropy/units/format/cds_parsetab.py`

## Technical Details

### Grammar Change
**Before (wrong):**
```python
division_of_units : unit_expression DIVISION combined_units
```
This created right-associative grouping: `J/(m/(s/kpc2))`

**After (correct):**
```python
division_of_units : unit_expression DIVISION denominator

denominator : unit_expression
            | unit_expression DIVISION denominator
            | unit_expression PRODUCT denominator
```
This creates proper left-to-right evaluation: `J/(m*s*kpc2)`

### Parsing Example: `J/m/s/kpc2`
1. Match `unit_expression DIVISION denominator` → `J / denominator(m/s/kpc2)`
2. `denominator(m/s/kpc2)` matches `unit_expression DIVISION denominator`
   - With `p[2] == "/"`, execute `p[0] = p[1] * p[3]`
   - Result: `m * denominator(s/kpc2)`
3. `denominator(s/kpc2)` matches `unit_expression DIVISION denominator`
   - With `p[2] == "/"`, execute `p[0] = p[1] * p[3]`
   - Result: `s * denominator(kpc2)`
4. `denominator(kpc2)` matches `unit_expression` → `kpc2`
5. Backtrack: `s * kpc2`, then `m * (s * kpc2)`, then `J / (m * s * kpc2)` ✅

## Verification

### Correctness
- ✅ Matches mathematical convention (left-to-right evaluation)
- ✅ Matches CDS standard specification
- ✅ Matches physical interpretation ("per" notation)
- ✅ Matches user expectations

### Testing
Run tests with:
```bash
# Unit tests
pytest astropy/units/tests/test_format.py::test_cds_grammar -v

# Integration tests
pytest astropy/io/ascii/tests/test_cds.py::test_multiple_division_cds_units -v

# All CDS-related tests
pytest astropy/units/tests/test_format.py -k cds -v
pytest astropy/io/ascii/tests/test_cds.py -v
```

## Impact
- **Bug Fix**: Corrects objectively wrong behavior
- **Backward Compatibility**: May affect code that was working around this bug
- **Standards Compliance**: Now correctly implements CDS standard

## Example Usage After Fix
```python
from astropy.table import Table

# Read MRT file with multiple divisions in units
dat = Table.read('file.mrt', format='ascii.cds')

# Before: SBCONT would have unit '1e+3 J s / (kpc2 m)' ❌
# After:  SBCONT has correct unit '1e+3 J / (kpc2 m s)' ✅
```

## Summary
This fix ensures that CDS unit strings with multiple divisions like `J/m/s/kpc2` are correctly interpreted as `J/(m*s*kpc2)` rather than the incorrect `J*s/(m*kpc2)`. The fix is implemented through a grammar modification that introduces a "denominator context" where subsequent divisions accumulate terms in the denominator.
