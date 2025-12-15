"""Test script to directly test the _format_float function."""
import sys
sys.path.insert(0, './astropy/io/fits')

# Import just the _format_float function
import numpy as np

def _format_float(value):
    """Format a floating number to make sure it gets the decimal point."""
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

def _format_float_improved(value):
    """Improved version that tries str() first."""
    # First try the simple string representation
    value_str = str(value)

    # Check if it's a valid representation and fits in 20 characters
    if len(value_str) <= 20:
        # Ensure it has a decimal point or exponent (FITS requirement)
        if "." in value_str or "e" in value_str.lower():
            # Normalize 'e' to 'E'
            if "e" in value_str:
                value_str = value_str.replace("e", "E")
                # Normalize exponent format
                if "E" in value_str:
                    significand, exponent = value_str.split("E")
                    if exponent[0] in ("+", "-"):
                        sign = exponent[0]
                        exponent = exponent[1:]
                    else:
                        sign = ""
                    value_str = f"{significand}E{sign}{int(exponent):02d}"
            return value_str
        elif value_str.replace("-", "").replace("+", "").isdigit():
            # It's an integer representation, add .0
            value_str += ".0"
            if len(value_str) <= 20:
                return value_str

    # Fall back to the original format with high precision
    value_str = f"{value:.16G}"
    if "." not in value_str and "E" not in value_str:
        value_str += ".0"
    elif "E" in value_str:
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


# Test case from the issue
print("Testing the float representation issue:")
print("=" * 80)

test_values = [
    0.009125,
    0.5,
    0.1,
    0.25,
    1.5,
    123.456,
    0.0001,
    1e-10,
    1.23456789012345678901234567890,  # Very long
    float('inf'),
    -float('inf'),
]

print(f"{'Value':<25} {'str()':<15} {'Current':<25} {'Improved':<25}")
print("-" * 90)
for val in test_values:
    try:
        str_repr = str(val)
        current = _format_float(val)
        improved = _format_float_improved(val)
        print(f"{val:<25} {str_repr:<15} {current:<25} {improved:<25}")
    except Exception as e:
        print(f"{val:<25} ERROR: {e}")

print()
print("Key observation for 0.009125:")
print("=" * 80)
val = 0.009125
print(f"str(val): '{str(val)}' (length: {len(str(val))})")
print(f"Current _format_float: '{_format_float(val)}' (length: {len(_format_float(val))})")
print(f"Improved _format_float: '{_format_float_improved(val)}' (length: {len(_format_float_improved(val))})")
print()
print("The improved version saves:", len(_format_float(val)) - len(_format_float_improved(val)), "characters")
