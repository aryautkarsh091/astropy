#!/usr/bin/env python
"""
Test script to verify the fix for double single-quote issue in FITS cards.
"""

import sys
import os

# Add the astropy directory to the path so we can import the local version
sys.path.insert(0, '/app/.stitch-workspace/astropy')

# Set environment variable to avoid C extension requirement
os.environ['ASTROPY_USE_SYSTEM_PYTEST'] = '1'

from astropy.io.fits.card import Card

def test_double_quote_at_end():
    """Test case 1: double single-quote at end of string"""
    print("Test 1: Double single-quote ('') at end of string")
    print("=" * 70)

    failures = []
    for n in range(60, 70):
        card1 = Card('CONFIG', "x" * n + "''")
        card2 = Card.fromstring(str(card1))

        match = card1.value == card2.value
        status = "✓ PASS" if match else "✗ FAIL"
        print(f"n={n:2d}, len={len(card1.value):2d}, equal={match:5} {status}")

        if not match:
            failures.append(n)
            print(f"  Expected: {repr(card1.value[-20:])}")
            print(f"  Got:      {repr(card2.value[-20:])}")

    return len(failures) == 0


def test_double_quote_in_middle():
    """Test case 2: double single-quote in middle of string"""
    print("\nTest 2: Double single-quote ('') in middle of string")
    print("=" * 70)

    failures = []
    for n in range(50, 70):
        card1 = Card('CONFIG', "x" * n + "''" + "x" * 10)
        card2 = Card.fromstring(str(card1))

        match = card1.value == card2.value
        status = "✓ PASS" if match else "✗ FAIL"
        print(f"n={n:2d}, len={len(card1.value):2d}, equal={match:5} {status}")

        if not match:
            failures.append(n)
            print(f"  Expected: {repr(card1.value[-20:])}")
            print(f"  Got:      {repr(card2.value[-20:])}")

    return len(failures) == 0


def test_multiple_quotes():
    """Test case 3: multiple escaped quotes"""
    print("\nTest 3: Multiple escaped quotes")
    print("=" * 70)

    test_cases = [
        ("x" * 60 + "''''", "Two consecutive quotes at end"),
        ("x" * 55 + "''" + "x" * 5 + "''", "Quotes in two places"),
        ("''" + "x" * 65, "Quotes at beginning"),
        ("x" * 30 + "''" * 5 + "x" * 30, "Multiple quote pairs in middle"),
    ]

    failures = []
    for value, description in test_cases:
        card1 = Card('CONFIG', value)
        card2 = Card.fromstring(str(card1))

        match = card1.value == card2.value
        status = "✓ PASS" if match else "✗ FAIL"
        print(f"{description:40} {status}")

        if not match:
            failures.append(description)
            print(f"  Expected: {repr(card1.value)}")
            print(f"  Got:      {repr(card2.value)}")

    return len(failures) == 0


if __name__ == '__main__':
    print("Testing FITS Card double single-quote handling")
    print("=" * 70)
    print()

    all_pass = True
    all_pass &= test_double_quote_at_end()
    all_pass &= test_double_quote_in_middle()
    all_pass &= test_multiple_quotes()

    print("\n" + "=" * 70)
    if all_pass:
        print("✓ ALL TESTS PASSED")
        sys.exit(0)
    else:
        print("✗ SOME TESTS FAILED")
        sys.exit(1)
