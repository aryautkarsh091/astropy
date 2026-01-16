# Testing Guide for Duck Type Array Compatibility Fix

## Running the Test Suite

### Run the Specific Test

To run just the new test we added:

```bash
pytest astropy/units/tests/test_quantity.py::test_duck_type_array_ufunc -v
```

### Run All Quantity Tests

To ensure our changes don't break existing functionality:

```bash
pytest astropy/units/tests/test_quantity.py -v
```

### Run All Units Tests

For comprehensive validation:

```bash
pytest astropy/units/tests/ -v
```

## Manual Testing

You can also test manually using the provided test script:

```bash
python test_duck_type_fix.py
```

## Expected Behavior

### Test Cases

The test covers four scenarios:

1. **DuckArray + Quantity (same units)**
   - Input: `DuckArray(1 * u.mm) + (1 * u.mm)`
   - Expected: `DuckArray` with value `2 mm`
   - Why: DuckArray's `__add__` handles this

2. **Quantity + DuckArray (same units)**
   - Input: `(1 * u.mm) + DuckArray(1 * u.mm)`
   - Expected: `DuckArray` with value `2 mm`
   - Why: Quantity's `__array_ufunc__` can handle this directly

3. **Quantity + DuckArray (different units)** ⭐ **Critical**
   - Input: `(1 * u.m) + DuckArray(1 * u.mm)`
   - Expected: `DuckArray` with value `1.001 m`
   - Why: Quantity's `__array_ufunc__` returns `NotImplemented`, allowing `DuckArray.__radd__` to handle it
   - This was **BROKEN** before the fix

4. **DuckArray + Quantity (different units)**
   - Input: `DuckArray(1 * u.mm) + (1 * u.m)`
   - Expected: `DuckArray` with value `1001 mm`
   - Why: DuckArray's `__add__` handles this

## Verification Checklist

After running tests, verify:

- [ ] All four test cases pass
- [ ] No existing tests are broken
- [ ] No performance regression in quantity operations
- [ ] Documentation is clear about the change

## Edge Cases to Consider

While not covered in the basic test, consider these edge cases:

1. **Incompatible units**: Operations like `(1 * u.m) + DuckArray(1 * u.second)` should still raise an appropriate error
2. **Other ufuncs**: The fix applies to all ufuncs (subtract, multiply, etc.)
3. **Broadcasting**: Operations with arrays of different shapes
4. **Multiple duck types**: Operations involving multiple different duck-typed objects

## Regression Testing

To ensure this fix doesn't introduce regressions:

```bash
# Run the full test suite
pytest astropy/units/tests/

# Pay special attention to:
# - test_quantity.py (basic quantity operations)
# - test_quantity_helpers.py (ufunc helpers)
# - test_quantity_array_methods.py (array methods)
```

## Performance Testing

The fix adds a try-except block, but it should only be triggered when:
1. A converter is needed
2. The converter fails on an input

Normal Quantity operations should see no performance impact. To verify:

```python
import timeit
import astropy.units as u

# Benchmark normal operations (should be unchanged)
setup = "import astropy.units as u"
test = "(1 * u.m) + (1 * u.mm)"
time = timeit.timeit(test, setup=setup, number=100000)
print(f"Time for normal operations: {time:.4f}s")
```

## Integration Testing

If you maintain a library that depends on Astropy, test:

1. Import your duck-typed array class
2. Perform operations with Quantity objects
3. Verify operations work in both directions
4. Check that unit conversions are handled correctly

Example:

```python
from your_library import YourDuckArray
import astropy.units as u

# Test operations in both directions
result1 = YourDuckArray(1 * u.mm) + (1 * u.m)
result2 = (1 * u.m) + YourDuckArray(1 * u.mm)

# Both should work and return YourDuckArray instances
assert isinstance(result1, YourDuckArray)
assert isinstance(result2, YourDuckArray)
```
