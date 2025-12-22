#!/usr/bin/env python
"""Test the fix for float formatting issue."""

# Test the _format_float function directly
import sys
sys.path.insert(0, '/app/.stitch-workspace/astropy')

from astropy.io.fits.card import _format_float

# Test the problematic value
test_value = 0.009125
result = _format_float(test_value)

print(f"Test value: {test_value}")
print(f"_format_float result: '{result}'")
print(f"Length: {len(result)}")
print(f"Expected: '0.009125' (length 8)")
print(f"Match: {result == '0.009125'}")

# Test other values to ensure we didn't break anything
test_cases = [
    (0.009125, '0.009125'),  # The problematic value
    (0.1, '0.1'),
    (1.0, '1.0'),
    (1.23456789012345, '1.23456789012345'),
    (1e-07, '1E-07'),
    (1234567890.0, '1234567890.0'),
    (-467374636747637647347374734737437.0, None),  # Large value, just check it works
    (1.2345377437887837487e88, None),  # Very large, just check it works
]

print("\n\nTesting various float values:")
print("-" * 80)
all_passed = True
for val, expected in test_cases:
    result = _format_float(val)
    if expected is not None:
        passed = result == expected
        status = "✓ PASS" if passed else "✗ FAIL"
        all_passed = all_passed and passed
    else:
        passed = len(result) <= 20
        status = "✓ PASS" if passed else "✗ FAIL"
        all_passed = all_passed and passed
        expected = f"<= 20 chars (got {len(result)})"

    print(f"{status} Value: {val}")
    print(f"     Expected: {expected}")
    print(f"     Got: '{result}' (len={len(result)})")

print("\n" + "=" * 80)
if all_passed:
    print("All tests PASSED!")
else:
    print("Some tests FAILED!")
    sys.exit(1)
