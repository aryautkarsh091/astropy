#!/usr/bin/env python
"""
Simple test to verify the UnrecognizedUnit == None fix without requiring pytest.
"""

import sys
sys.path.insert(0, '.')

# Test the fix by directly importing the classes
from astropy.units.core import Unit, UnrecognizedUnit

print("Testing UnrecognizedUnit comparison with None...")
print("-" * 50)

# Create an UnrecognizedUnit
x = Unit('asdf', parse_strict='silent')
print(f"Created unit: {x}")
print(f"Type: {type(x)}")
print(f"Is UnrecognizedUnit: {isinstance(x, UnrecognizedUnit)}")

# Test equality with None (this should not raise TypeError)
try:
    result = (x == None)
    print(f"x == None: {result}")
    if result == False:
        print("✓ PASS: x == None returns False")
    else:
        print(f"✗ FAIL: Expected False, got {result}")
        sys.exit(1)
except TypeError as e:
    print(f"✗ FAIL: TypeError raised: {e}")
    sys.exit(1)

# Test inequality with None
try:
    result = (x != None)
    print(f"x != None: {result}")
    if result == True:
        print("✓ PASS: x != None returns True")
    else:
        print(f"✗ FAIL: Expected True, got {result}")
        sys.exit(1)
except TypeError as e:
    print(f"✗ FAIL: TypeError raised: {e}")
    sys.exit(1)

# Test equality between two UnrecognizedUnits with the same name
y = Unit('asdf', parse_strict='silent')
try:
    result = (x == y)
    print(f"x == y (same name): {result}")
    if result == True:
        print("✓ PASS: Two UnrecognizedUnits with same name are equal")
    else:
        print(f"✗ FAIL: Expected True, got {result}")
        sys.exit(1)
except Exception as e:
    print(f"✗ FAIL: Exception raised: {e}")
    sys.exit(1)

# Test equality between two UnrecognizedUnits with different names
z = Unit('qwerty', parse_strict='silent')
try:
    result = (x == z)
    print(f"x == z (different names): {result}")
    if result == False:
        print("✓ PASS: Two UnrecognizedUnits with different names are not equal")
    else:
        print(f"✗ FAIL: Expected False, got {result}")
        sys.exit(1)
except Exception as e:
    print(f"✗ FAIL: Exception raised: {e}")
    sys.exit(1)

print("-" * 50)
print("All tests passed! ✓")
