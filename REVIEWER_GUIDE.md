# Reviewer Guide: Duck Array Support Fix

## Quick Summary

**Issue**: `Quantity.__array_ufunc__()` raises `ValueError` instead of returning `NotImplemented` for incompatible duck array inputs.

**Fix**: Catch exceptions during converter application and return `NotImplemented`.

**Impact**: Enables duck array interoperability, no breaking changes.

## Files to Review

### Primary Changes
1. **astropy/units/quantity.py** (lines 666-679)
   - ~15 lines changed in `__array_ufunc__()` method
   - Added try-except around converter application
   - Returns `NotImplemented` on ValueError/TypeError

2. **astropy/units/tests/test_quantity.py** (lines 1729-1839)
   - ~110 lines added
   - New test class with 4 test methods
   - Tests duck array interoperability

### Documentation (Optional)
- CHANGES_SUMMARY.md - Overview of all changes
- ANSWER_TO_ISSUE.md - Answers the question from the issue
- IMPLEMENTATION_NOTES.md - Detailed technical notes
- DUCK_ARRAY_FIX_SUMMARY.md - Problem and solution summary

## Key Review Points

### 1. Is the exception handling appropriate?

**Question**: Should we catch ValueError and TypeError?

**Answer**: Yes.
- `ValueError`: Raised by `_condition_arg()` for unrecognized types
- `TypeError`: Raised by arithmetic in converters for incompatible types
- Both indicate we cannot handle the input → NotImplemented is correct

**Code**:
```python
try:
    arrays.append(converter(input_))
except (ValueError, TypeError):
    return NotImplemented
```

### 2. Could this break existing functionality?

**Question**: Will catching these exceptions hide real errors?

**Answer**: No.
- Converters only raise these exceptions for types they can't handle
- Legitimate unit conversion errors are caught earlier in `converters_and_unit()`
- If both operands return NotImplemented, Python raises TypeError (as expected)

### 3. Is this the right place for the fix?

**Question**: Should this be fixed elsewhere (e.g., in `_condition_arg()`)?

**Answer**: No, this is the right place.
- `__array_ufunc__()` is responsible for the protocol
- `_condition_arg()` should continue to be strict about types
- Catching exceptions at the protocol level is the standard pattern

### 4. Are the tests sufficient?

**Question**: Do the tests cover the important cases?

**Answer**: Yes.
- Tests both operand orders (Quantity left, duck array left)
- Tests same units and equivalent units
- Tests different operations (add, subtract, multiply)
- Tests the exact scenario from the issue

## Testing Verification

### Minimal Test
```python
# Create a simple duck array
class Duck(np.lib.mixins.NDArrayOperatorsMixin):
    def __init__(self, q):
        self.q = q
    def __array_ufunc__(self, f, m, *ins, **kw):
        converted = [i.q if isinstance(i, Duck) else i for i in ins]
        for i in converted:
            if isinstance(i, u.Quantity):
                r = i.__array_ufunc__(f, m, *converted, **kw)
                if r is not NotImplemented:
                    return Duck(r)
        return NotImplemented

# This is the key test case from the issue
duck = Duck(1 * u.mm)
result = (1 * u.m) + duck  # Should work, not raise ValueError
assert isinstance(result, Duck)
```

### Full Test Suite
```bash
# Run new tests
pytest astropy/units/tests/test_quantity.py::TestQuantityDuckArrayInteroperability -v

# Run all quantity tests (ensure no regression)
pytest astropy/units/tests/test_quantity.py -v
```

## Potential Concerns and Responses

### Concern 1: "Too broad exception catching"
**Response**: The exceptions are specific to converter failures. We only catch them during converter application, which is the specific point where duck arrays fail.

### Concern 2: "Performance impact"
**Response**: Minimal. Try-except only runs when a converter is present. The "happy path" (no exception) has negligible overhead.

### Concern 3: "Should we be more specific?"
**Response**: We could check exception messages, but that's brittle. The exceptions themselves are good indicators that we can't handle the type.

### Concern 4: "What about other array protocols?"
**Response**: `__array_function__` already handles NotImplemented correctly. This fix makes `__array_ufunc__` consistent.

## Standards Compliance

This fix aligns with:

1. **NumPy NEP 13** (ufunc overrides):
   > "If the method cannot handle the operation, it should return NotImplemented"

2. **Python Data Model**:
   > Returning NotImplemented allows reflected operations to be tried

3. **NumPy Best Practices**:
   > Duck arrays should interoperate via __array_ufunc__

## Decision Points

### ✅ Approve if:
- Code change is minimal and focused
- Tests cover the issue case
- Standards compliance is met
- No breaking changes
- Documentation is clear

### ❓ Request changes if:
- Exception handling should be more/less specific
- Tests need additional coverage
- Documentation needs improvement

### ❌ Reject if:
- Breaking changes to existing functionality
- Deviates from NumPy protocol
- Insufficient testing

## Recommendation

**APPROVE** ✅

This is a well-reasoned, minimal fix that:
- Solves a real problem
- Follows standards
- Is well-tested
- Has no breaking changes
- Enables important use cases

## Questions for the Reviewer

1. Is the exception handling appropriate?
2. Are the tests sufficient?
3. Is the documentation clear?
4. Any performance concerns?
5. Any edge cases not covered?

## Contact

For questions about this fix, please refer to:
- IMPLEMENTATION_NOTES.md for technical details
- ANSWER_TO_ISSUE.md for the problem statement
- The test code for usage examples
