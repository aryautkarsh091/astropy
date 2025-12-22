#!/usr/bin/env python
"""Test script to verify lowercase QDP command handling"""
import sys
import os

# Add the astropy directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from astropy.io.ascii.qdp import _line_type

# Test lowercase commands
test_cases = [
    ("READ SERR 1 2", "command", "Uppercase READ SERR"),
    ("read serr 1 2", "command", "Lowercase read serr"),
    ("Read Serr 1 2", "command", "Mixed case Read Serr"),
    ("READ TERR 1", "command", "Uppercase READ TERR"),
    ("read terr 1", "command", "Lowercase read terr"),
    ("ReAd TeRr 1", "command", "Mixed case ReAd TeRr"),
]

print("Testing QDP command line parsing:")
print("=" * 60)

for line, expected, description in test_cases:
    try:
        result = _line_type(line)
        status = "✓ PASS" if result == expected else f"✗ FAIL (got: {result})"
        print(f"{status}: {description}")
        print(f"  Input: '{line}'")
        print(f"  Expected: {expected}, Got: {result}")
    except ValueError as e:
        print(f"✗ FAIL: {description}")
        print(f"  Input: '{line}'")
        print(f"  Error: {e}")
    print()
