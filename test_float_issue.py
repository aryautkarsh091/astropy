#!/usr/bin/env python
"""Test script to reproduce the float formatting issue."""

from astropy.io import fits

# Test the issue described
test_value = 0.009125
test_keyword = 'ESO IFM CL RADIUS'
test_comment = '[m] radius arround actuator to avoid'

print(f"Test value: {test_value}")
print(f"Python's str(value): {str(test_value)}")
print(f"Length of str(value): {len(str(test_value))}")

# Create a Card with the value
try:
    c = fits.Card(f'HIERARCH {test_keyword}', test_value, test_comment)
    print(f"\nCreated Card:")
    print(f"repr(c): {repr(c)}")
    print(f"str(c): {str(c)}")
    print(f"Card length: {len(str(c))}")
except Exception as e:
    print(f"Error creating card: {e}")

# Test with simpler keyword
try:
    c2 = fits.Card('TESTKEY', test_value, test_comment)
    print(f"\nSimpler Card:")
    print(f"repr(c2): {repr(c2)}")
    print(f"str(c2): {str(c2)}")
    print(f"Card length: {len(str(c2))}")
except Exception as e:
    print(f"Error creating card: {e}")

# Test other values
test_values = [
    0.009125,      # The problematic value
    0.1,           # Simple value
    1.23456789012345,  # Longer value
    1.0,           # Simple integer-like value
    0.0000001,     # Small value
    1234567890.0,  # Large value
]

print("\n\nTesting various float values:")
print("-" * 80)
for val in test_values:
    print(f"\nValue: {val}")
    print(f"  str(value): '{str(val)}' (len={len(str(val))})")
    print(f"  .16G format: '{val:.16G}' (len={len(f'{val:.16G}')})")
    try:
        c = fits.Card('TEST', val, 'A comment that is somewhat long')
        # Extract just the value part from the card string
        card_str = str(c)
        # Parse the value from the card (between = and /)
        if '/' in card_str:
            value_part = card_str.split('=')[1].split('/')[0].strip()
        else:
            value_part = card_str.split('=')[1].strip()
        print(f"  Card value: '{value_part}' (len={len(value_part)})")
    except Exception as e:
        print(f"  Error: {e}")
