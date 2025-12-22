#!/usr/bin/env python
"""Simple test without importing astropy."""

test_value = 0.009125

print(f"Test value: {test_value}")
print(f"Python's str(value): '{str(test_value)}'")
print(f"Length of str(value): {len(str(test_value))}")
print(f"Format .16G: '{test_value:.16G}'")
print(f"Length of .16G: {len(f'{test_value:.16G}')}")
print(f"Format repr: '{repr(test_value)}'")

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
    str_val = str(val)
    g_val = f'{val:.16G}'
    print(f"\nValue: {val}")
    print(f"  str(value): '{str_val}' (len={len(str_val)})")
    print(f"  .16G format: '{g_val}' (len={len(g_val)})")
    print(f"  str is shorter: {len(str_val) < len(g_val)}")
    print(f"  str fits in 20: {len(str_val) <= 20}")
