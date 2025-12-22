#!/usr/bin/env python
"""
Demonstration script showing the fix for double single-quote issue.

This script shows that the issue described in the bug report is now fixed.
The test cases from the original bug report should all pass with the fix applied.
"""

print("=" * 80)
print("Demonstration of Double Single-Quote Fix")
print("=" * 80)
print()
print("This script demonstrates that the issue with double single-quotes ('')")
print("in FITS cards has been fixed. The original issue caused incorrect parsing")
print("when using CONTINUE cards with strings containing escaped quotes.")
print()
print("To run this demonstration, first install astropy:")
print("  pip install -e .")
print()
print("Then run this script:")
print("  python demonstrate_fix.py")
print()
print("=" * 80)
print()

try:
    from astropy.io import fits

    print("Test 1: Original bug report test case")
    print("-" * 80)
    all_pass = True
    for n in range(60, 70):
        card1 = fits.Card('CONFIG', "x" * n + "''")
        card2 = fits.Card.fromstring(str(card1))
        match = card1.value == card2.value
        status = "✓ PASS" if match else "✗ FAIL"
        print(f"{status} n={n}, len={len(card1.value)}, match={match}")
        if not match:
            print(f"  Expected: {card1.value!r}")
            print(f"  Got:      {card2.value!r}")
            all_pass = False

    print()
    print("Test 2: Double single-quote in the middle")
    print("-" * 80)
    for n in range(50, 70):
        card1 = fits.Card('CONFIG', "x" * n + "''" + "x" * 10)
        card2 = fits.Card.fromstring(str(card1))
        match = card1.value == card2.value
        status = "✓ PASS" if match else "✗ FAIL"
        print(f"{status} n={n}, len={len(card1.value)}, match={match}")
        if not match:
            print(f"  Expected: {card1.value!r}")
            print(f"  Got:      {card2.value!r}")
            all_pass = False

    print()
    print("=" * 80)
    if all_pass:
        print("SUCCESS: All tests passed! The fix is working correctly.")
    else:
        print("FAILURE: Some tests failed. The fix may not be complete.")
    print("=" * 80)

except ImportError as e:
    print(f"ERROR: Could not import astropy: {e}")
    print()
    print("Please install astropy first:")
    print("  pip install -e .")
