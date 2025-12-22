#!/usr/bin/env python
"""Test the _format_float function directly by copying it."""

def _format_float(value):
    """Format a floating number to make sure it gets the decimal point."""
    # First, try using Python's str() representation which is often more compact
    # and avoids unnecessary precision expansion from floating-point representation
    value_str = str(value)

    # Normalize exponent format: lowercase 'e' to uppercase 'E'
    if "e" in value_str:
        value_str = value_str.replace("e", "E")

    # Ensure the string has a decimal point or exponent for FITS compliance
    # But don't add .0 for special values like 'nan', 'inf', '-inf'
    if "." not in value_str and "E" not in value_str:
        # Check if it's a special float value (nan, inf, -inf)
        value_str_upper = value_str.upper()
        if value_str_upper not in ('NAN', 'INF', '-INF'):
            value_str += ".0"

    # If str() produces a valid result that fits in 20 characters, use it
    if len(value_str) <= 20:
        # Verify that the string representation round-trips correctly
        # This ensures we're not losing precision
        try:
            if float(value_str) == value or (
                # Handle NaN and inf specially since NaN != NaN
                (isinstance(value, float) and
                 ((value != value and float(value_str) != float(value_str)) or  # both NaN
                  (value == float('inf') and float(value_str) == float('inf')) or
                  (value == float('-inf') and float(value_str) == float('-inf'))))
            ):
                return value_str
        except (ValueError, OverflowError):
            pass  # Fall through to .16G formatting

    # Fall back to the original .16G formatting for values that need more precision
    # or don't fit in 20 characters with str()
    value_str = f"{value:.16G}"
    if "." not in value_str and "E" not in value_str:
        value_str += ".0"
    elif "E" in value_str:
        # On some Windows builds of Python (and possibly other platforms?) the
        # exponent is zero-padded out to, it seems, three digits.  Normalize
        # the format to pad only to two digits.
        significand, exponent = value_str.split("E")
        if exponent[0] in ("+", "-"):
            sign = exponent[0]
            exponent = exponent[1:]
        else:
            sign = ""
        value_str = f"{significand}E{sign}{int(exponent):02d}"

    # Limit the value string to at most 20 characters.
    str_len = len(value_str)

    if str_len > 20:
        idx = value_str.find("E")

        if idx < 0:
            value_str = value_str[:20]
        else:
            value_str = value_str[: 20 - (str_len - idx)] + value_str[idx:]

    return value_str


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
    (float('inf'), 'inf'),
    (float('-inf'), '-inf'),
    (float('nan'), 'nan'),
]

print("\n\nTesting various float values:")
print("-" * 80)
all_passed = True
for val, expected in test_cases:
    result = _format_float(val)
    if expected is not None:
        # For NaN, we need special comparison
        if expected == 'nan':
            passed = result == 'nan'
        else:
            passed = result == expected
        status = "✓ PASS" if passed else "✗ FAIL"
        all_passed = all_passed and passed
    else:
        passed = len(result) <= 20
        status = "✓ PASS" if passed else "✗ FAIL"
        all_passed = all_passed and passed
        expected = f"<= 20 chars"

    print(f"{status} Value: {val}")
    print(f"     Expected: {expected}")
    print(f"     Got: '{result}' (len={len(result)})")

print("\n" + "=" * 80)
if all_passed:
    print("All tests PASSED!")
    import sys
    sys.exit(0)
else:
    print("Some tests FAILED!")
    import sys
    sys.exit(1)
