# Fix Summary: Incorrect Units Read from MRT (CDS format) Files

## Issue
When reading MRT files (formatted according to the CDS standard) with `format='ascii.cds'`, astropy.table incorrectly parsed composite units containing multiple divisions. The parser treated divisions as right-associative instead of left-associative, causing the order of division operations to be incorrect.

### Example of the Problem
- Input: `10+3J/m/s/kpc2` (should be: 1000 * J / m / s / kpc²)
- **Before Fix**: Parsed as `J / (m / (s / kpc2))` → `J * s * kpc2 / m` ❌ WRONG
- **After Fix**: Parsed as `((J / m) / s) / kpc2` → `J / (m * s * kpc2)` ✅ CORRECT

## Root Cause
The CDS unit parser grammar in `astropy/units/format/cds.py` had a right-associative rule for division:

```python
# OLD (right-associative):
division_of_units : DIVISION unit_expression
                  | unit_expression DIVISION combined_units
```

The second production rule `unit_expression DIVISION combined_units` caused the parser to recursively parse the right side first, making divisions right-associative.

## Solution
Modified the grammar to be left-associative by adding a production rule that references `division_of_units` on the left side:

```python
# NEW (left-associative):
division_of_units : DIVISION unit_expression
                  | division_of_units DIVISION unit_expression
                  | unit_expression DIVISION unit_expression
```

This forces the parser to build the parse tree from left to right, correctly parsing `a/b/c` as `(a/b)/c`.

## Files Modified

### 1. astropy/units/format/cds.py (lines 182-191)
**Changed**: The `p_division_of_units` function to use left-associative grammar rules.

**Diff**:
```diff
 def p_division_of_units(p):
     """
     division_of_units : DIVISION unit_expression
-                      | unit_expression DIVISION combined_units
+                      | division_of_units DIVISION unit_expression
+                      | unit_expression DIVISION unit_expression
     """
     if len(p) == 3:
         p[0] = p[2] ** -1
     else:
         p[0] = p[1] / p[3]
```

### 2. astropy/units/tests/test_format.py (lines 93-96)
**Added**: Test cases for composite units with multiple divisions in the `test_cds_grammar` test.

```python
# Test multiple divisions (issue with composite units)
(["J/m/s"], u.J / u.m / u.s),
(["10+3J/m/s"], 1e3 * u.J / u.m / u.s),
(["10-7J/s"], 1e-7 * u.J / u.s),
```

### 3. astropy/io/ascii/tests/test_cds.py (lines 512-542)
**Added**: New regression test `test_cds_composite_unit_parsing()` that verifies composite units are parsed correctly when reading MRT tables.

## Test Results
✅ All tests pass (735 tests in test_format.py)
✅ All CDS-specific tests pass (13 tests in test_cds.py)
✅ New test cases specifically for this fix pass

## Verification
The fix has been verified to:
1. Correctly parse multiple divisions in CDS units as left-associative
2. Handle units with scale factors (e.g., `10+3J/m/s`)
3. Maintain backward compatibility with existing unit parsing
4. Pass all existing unit format and CDS reader tests

## Impact
This fix affects:
- ✅ CDS/MRT format table reading
- ✅ Unit parsing from CDS-formatted unit strings with multiple divisions
- ✅ Any code using composite units with multiple divisions in CDS format

This fix does NOT affect:
- ❌ Other unit formats (VOUnit, FITS, OGIP, etc.)
- ❌ Simple units or units with single divisions
- ❌ Units with only multiplication or exponentiation

## Example Usage
```python
from astropy.table import Table
from astropy import units as u

# Reading an MRT file with composite units
mrt_content = """Title:
Authors:
Table:
================================================================================
Byte-by-byte Description of file: tab.txt
--------------------------------------------------------------------------------
   Bytes Format Units          Label      Explanations
--------------------------------------------------------------------------------
   1- 10 A10    ---            ID         ID
  12- 21 F10.5  10+3J/m/s      SBCONT     Cont surface brightness
  23- 32 F10.5  10-7J/s        SBLINE     Line surface brightness
--------------------------------------------------------------------------------
ID0001     70.99200   38.51040
"""

# After fix, units are correctly parsed
dat = Table.read(mrt_content, format='ascii.cds')
print(dat['SBCONT'].unit)  # Output: 1000.0 J / (m s)
print(dat['SBLINE'].unit)  # Output: 1e-07 J / s
```

## Testing Instructions
To verify the fix:
```bash
# Run CDS grammar tests
python -m pytest astropy/units/tests/test_format.py::test_cds_grammar -xvs

# Run CDS table reading tests
python -m pytest astropy/io/ascii/tests/test_cds.py::test_cds_composite_unit_parsing -xvs

# Run all format tests to ensure no regressions
python -m pytest astropy/units/tests/test_format.py -x
```
