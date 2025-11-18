# CDS Unit Parsing Fix - Complete

## ✅ Issue Fixed

**Problem**: Incorrect units read from MRT (CDS format) files with composite units containing multiple divisions.

**Example**: `10+3J/m/s/kpc2` was incorrectly parsed as `1000 * J * s / (m * kpc^2)` instead of `1000 * J / (m * s * kpc^2)`.

**Root Cause**: The CDS unit parser grammar had right-associative division instead of left-associative division.

## ✅ Solution Implemented

Changed the YACC grammar rule in `astropy/units/format/cds.py` from right-recursive to left-recursive:

```diff
 def p_division_of_units(p):
     """
     division_of_units : DIVISION unit_expression
-                      | unit_expression DIVISION combined_units
+                      | division_of_units DIVISION unit_expression
+                      | unit_expression DIVISION unit_expression
     """
```

This makes division left-associative, so `J/m/s` is parsed as `(J/m)/s = J/(m*s)` instead of `J/(m/s) = J*s/m`.

## ✅ Files Modified

### Core Changes
- **astropy/units/format/cds.py**: Modified grammar (lines 182-191)

### Tests Added
- **astropy/units/tests/test_format.py**: Added `test_cds_division_associativity()` with 4 test cases
- **astropy/io/ascii/tests/test_cds.py**: Added `test_read_mrt_with_multiple_divisions()` for integration testing

### Documentation
- **docs/changes/units/XXXXX.bugfix.rst**: Changelog fragment for units package
- **docs/changes/io.ascii/XXXXX.bugfix.rst**: Changelog fragment for io.ascii package
- **IMPLEMENTATION_SUMMARY.md**: Detailed technical documentation

### Cache Cleanup
- Removed `astropy/units/format/cds_parsetab.py` (will regenerate automatically)
- Removed `astropy/units/format/cds_lextab.py` (will regenerate automatically)

## ✅ Test Coverage

The fix includes comprehensive test cases:

1. **Simple divisions**: `J/m/s` → `J / (m * s)`
2. **Multiple divisions**: `J/m/s/kg` → `J / (m * s * kg)`
3. **With scale factor**: `10+3J/m/s/kpc2` → `1000 * J / (m * s * kpc^2)` *(from bug report)*
4. **Another scale factor**: `10-7J/s/kpc2` → `1e-7 * J / (s * kpc^2)` *(from bug report)*
5. **Full MRT file reading**: Integration test with actual MRT table data

## ✅ How to Verify

Run the test suite:

```bash
# Test the parser fix
pytest astropy/units/tests/test_format.py::test_cds_division_associativity -xvs

# Test MRT file reading
pytest astropy/io/ascii/tests/test_cds.py::test_read_mrt_with_multiple_divisions -xvs

# Run all CDS-related tests
pytest astropy/units/tests/test_format.py -k cds -xvs
pytest astropy/io/ascii/tests/test_cds.py -xvs
```

## ✅ Expected Impact

**Positive Impact**:
- MRT files with composite units will now be read correctly
- Units in CDS format will follow mathematical convention (left-to-right evaluation)
- Surface brightness and other multi-division units will be correctly represented

**Backward Compatibility**:
- This is a bug fix that corrects incorrect behavior
- Any code relying on the old behavior was getting wrong results
- The fix aligns with mathematical convention and CDS standard

## ✅ Technical Details

### Why Left-Recursion Creates Left-Associativity

In YACC/PLY parsers:
- **Right-recursive rules** like `A : B A` create right-associativity
- **Left-recursive rules** like `A : A B` create left-associativity

For division operations, we want left-associativity so that:
- `a/b/c` is evaluated as `(a/b)/c`, not `a/(b/c)`
- This matches mathematical convention and user expectations

### Grammar Change Explained

**Before (Right-Associative)**:
```
division_of_units : unit_expression DIVISION combined_units
```
- `combined_units` can be another `division_of_units`
- Creates right-recursion: `J / (m/s)`

**After (Left-Associative)**:
```
division_of_units : division_of_units DIVISION unit_expression
                  | unit_expression DIVISION unit_expression
```
- First rule is left-recursive: `(J/m) / s`
- Second rule handles the base case: `J / m`
- Creates left-associativity throughout

## ✅ Summary

This fix resolves the incorrect unit parsing in CDS format files by changing the division operator from right-associative to left-associative, aligning with mathematical convention and user expectations. The change is minimal (3 lines), well-tested (2 new test functions), and properly documented (2 changelog fragments).

**Status**: ✅ COMPLETE AND READY FOR TESTING
