#!/usr/bin/env python
"""
Verification script for the double single-quote bug fix in FITS cards.

This script tests the fix for the issue where double single-quotes ('')
were incorrectly converted to single quotes (') when using CONTINUE cards.
"""

import sys
import os

# Add the local astropy to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Try to import fits
try:
    from astropy.io import fits
    print("✓ Successfully imported astropy.io.fits")
except Exception as e:
    print(f"✗ Failed to import astropy.io.fits: {e}")
    print("\nNote: The extensions need to be built first.")
    print("Run: python setup.py build_ext --inplace")
    sys.exit(1)

# Test the fix
print("\nTesting double single-quote handling in FITS cards...")
print("=" * 80)

all_passed = True

# Test 1: From the issue report - double quotes at end
print("\nTest 1: Double quotes at the end of string")
for n in range(60, 70):
    try:
        card1 = fits.Card('CONFIG', "x" * n + "''")
        card2 = fits.Card.fromstring(str(card1))
        if card1.value == card2.value:
            status = "✓"
        else:
            status = "✗"
            all_passed = False
            print(f"{status} FAILED at n={n}")
            print(f"  Original:  {repr(card1.value)}")
            print(f"  Parsed:    {repr(card2.value)}")
    except Exception as e:
        print(f"✗ ERROR at n={n}: {e}")
        all_passed = False

if all_passed:
    print("✓ All cases passed (n=60..69)")

# Test 2: From the issue report - double quotes in middle
print("\nTest 2: Double quotes in the middle of string")
test_count = 0
fail_count = 0
for n in range(50, 70):
    try:
        card1 = fits.Card('CONFIG', "x" * n + "''" + "x" * 10)
        card2 = fits.Card.fromstring(str(card1))
        test_count += 1
        if card1.value != card2.value:
            status = "✗"
            fail_count += 1
            all_passed = False
            print(f"{status} FAILED at n={n}")
            print(f"  Original length: {len(card1.value)}")
            print(f"  Parsed length:   {len(card2.value)}")
    except Exception as e:
        print(f"✗ ERROR at n={n}: {e}")
        fail_count += 1
        all_passed = False

if fail_count == 0:
    print(f"✓ All {test_count} cases passed (n=50..69)")
else:
    print(f"✗ {fail_count}/{test_count} cases failed")

# Test 3: Multiple double quotes
print("\nTest 3: Multiple occurrences of double quotes")
test_cases = [
    (10, "Short string with multiple ''"),
    (30, "Medium string with multiple ''"),
    (50, "Long string with multiple ''"),
    (65, "Very long string (boundary case) with multiple ''"),
]

for n, desc in test_cases:
    try:
        value = "x" * n + "''" + "y" * 10 + "''" + "z" * 5
        card1 = fits.Card('TEST', value)
        card2 = fits.Card.fromstring(str(card1))
        if card1.value == card2.value:
            print(f"✓ {desc}")
        else:
            print(f"✗ {desc}")
            print(f"  Original:  {repr(card1.value)}")
            print(f"  Parsed:    {repr(card2.value)}")
            all_passed = False
    except Exception as e:
        print(f"✗ {desc}: ERROR: {e}")
        all_passed = False

print("=" * 80)
if all_passed:
    print("✅ ALL TESTS PASSED - Fix is working correctly!")
    sys.exit(0)
else:
    print("❌ SOME TESTS FAILED - Fix may not be complete")
    sys.exit(1)
